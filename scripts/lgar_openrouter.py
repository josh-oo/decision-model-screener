"""LGAR re-run, LLM stage, with Llama-3.3-70B-Instruct through OpenRouter instead of a local vLLM.

LGAR (Jaumann et al., Findings of ACL 2025; code github.com/XITASO/lgar, cloned to external/lgar at commit
49e94170dd0ff9388d0dfefecf8eec4692e8f05d) asks the LLM for a relevance score from 0 to 19 per record and breaks ties
with monoT5-3B (`scripts/lgar_rerank.py`). The main configuration (paper Table 2, "LGAR (T+R, monoT5)") is reproduced
here by importing LGAR's own prompt code:

- system message `system_message_rq` (review title + research questions), user prompt `zero_shot_prompt_template`
  with scale 0-19, review information from LGAR's `data/tar2019/intervention/info.json` (their annotations);
- temperature 0, top_p 1, max_tokens 1024; decision parsed with LGAR's `extract_threshold_value`;
- a response without a valid decision is re-sent up to 3 more times at temperature 0.5 (LGAR: num_of_max_requests 4);
  if all fail, LGAR gives the record the review's mean score (their rule, kept; counted as `parse_failed`).

Deviations from LGAR, all forced or deliberate:
- Llama-3.3-70B served by OpenRouter, provider pinned (default CoreWeave, fp16, no fallbacks) instead of local vLLM
  0.6.5 (which does not run on our Blackwell GPUs). Greedy decoding on another engine can change a few outputs.
- Records: our 41,996 CLEF TAR 2019 test pairs with PubMed title/abstract (`screening.load_records`), the same records
  as every other system here, instead of LGAR's own CSV export.
- An API call that still fails after retries gets the lowest score (-1, below 0) and is counted (`api_failed`),
  per AGENTS.md.

Every raw response (all attempts) is cached in results/lgar/<run>/<review>.jsonl, one line per record, appended and
flushed as soon as the record is done (a crash loses at most the line being written; an unreadable last line is
skipped on reading). The last line of a PMID wins. scores.csv is rebuilt from the cache.

    .venv/bin/python scripts/lgar_openrouter.py --reviews CD011571          # pilot
    .venv/bin/python scripts/lgar_openrouter.py                              # all 20 test reviews
    .venv/bin/python scripts/lgar_openrouter.py --split test_other           # the other 11 test reviews
"""
import argparse, hashlib, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
LGAR_DIR = ROOT / "external" / "lgar"
LGAR_COMMIT = "49e94170dd0ff9388d0dfefecf8eec4692e8f05d"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(LGAR_DIR))
import screening  # noqa: E402  (loads .env)
from implementation.src.prompts.prompt_builder import PromptBuilder  # noqa: E402
from implementation.src.prompts.prompt_templates import zero_shot_prompt_template  # noqa: E402
from implementation.src.prompts.system_message_templates import system_message_rq  # noqa: E402

MODEL = "meta-llama/llama-3.3-70b-instruct"
URL = "https://openrouter.ai/api/v1/chat/completions"
LOW, HIGH = "0", "19"
MAX_REQUESTS = 4          # LGAR num_of_max_requests
INFO = LGAR_DIR / "implementation" / "data" / "tar2019" / "intervention" / "info.json"
OTHER_TYPES = ("dta", "qualitative", "prognosis")   # LGAR's info.json for the other 11 CLEF TAR 2019 test reviews


def load(split="test"):
    """Records (review, pmid, title, abstract, label_abs, label_content) and LGAR's review info for a split.
    test = the 20 Intervention reviews (screening.load_records); test_other = the other 11 test reviews (DTA 8,
    qualitative 2, prognosis 1), the same 40,425 pairs as release benchmark/test_other, with LGAR's info.json of
    each type (same prompt as for Intervention; LGAR runs every type with the same configuration)."""
    if split == "test":
        records, _ = screening.load_records()
        return records, json.loads(INFO.read_text())
    sys.path.insert(0, str(ROOT / "release"))
    from screener import data
    recs = [r for r in data.clef2019("test")[1] if r["review_id"] not in data.TEST["Intervention"]]
    records = pd.DataFrame(recs).rename(columns={"review_id": "review", "label_abstract": "label_abs",
                                                 "label_final": "label_content"})
    records["title"], records["abstract"] = records.title.fillna(""), records.abstract.fillna("")
    records["label_content"] = records.label_content.fillna(0).astype(int)
    info = {}
    for t in OTHER_TYPES:
        info.update(json.loads((INFO.parent.parent / t / "info.json").read_text()))
    assert set(records.review) == set(info), set(records.review) ^ set(info)
    return records, info


def builder():
    cfg = SimpleNamespace(file_path_slr_infos=str(INFO), relevance_lower_value=LOW, relevance_upper_value=HIGH,
                          llm_client_config=SimpleNamespace(is_few_shot=False, prompting_technique="zero_shot",
                                                            few_shot_example_seed=42))
    return PromptBuilder(cfg)


def post(body, retries=6):
    """One chat completion; returns the JSON response or {'error': ...} after retries."""
    headers = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}
    last = None
    for i in range(retries):
        try:
            r = requests.post(URL, headers=headers, json=body, timeout=180)
            data = r.json()
            if r.status_code == 200 and data.get("choices"):
                return data
            last = {"status": r.status_code, "body": data}
            if r.status_code == 402:   # out of credits: retrying does not help
                break
        except Exception as e:  # network error, bad JSON
            last = {"exception": repr(e)}
        time.sleep(min(60, 2 ** i))
    return {"error": last}


class Cache:
    """One JSONL file per review: {"pmid": ..., "messages_sha1": ..., "attempts": [...], "earlier_failures": [...]}."""

    def __init__(self, out_dir):
        self.dir, self.lock, self.data = out_dir, threading.Lock(), {}
        out_dir.mkdir(parents=True, exist_ok=True)
        for path in out_dir.glob("CD*.jsonl"):
            for line in path.open():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:   # incomplete last line after a crash
                    continue
                self.data[(path.stem, row["pmid"])] = row

    def get(self, review, pmid):
        return self.data.get((review, pmid))

    def put(self, review, pmid, row):
        row = {"pmid": pmid, **row}
        with self.lock:
            with open(self.dir / f"{review}.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self.data[(review, pmid)] = row


def score_record(pb, messages, provider, cache, review, pmid):
    """All attempts for one record, cached. A cached API failure (e.g. HTTP 402, no credits) is retried on a
    rerun; its failed attempts are kept under `earlier_failures`."""
    earlier = []
    cached = cache.get(review, pmid)
    if cached:
        if "error" not in cached["attempts"][-1]["response"]:
            return cached
        earlier = cached.get("earlier_failures", []) + cached["attempts"]
    attempts = []
    for j in range(MAX_REQUESTS):
        body = {"model": MODEL, "messages": messages, "max_tokens": 1024, "top_p": 1,
                "temperature": 0 if j == 0 else 0.5,
                "provider": provider, "usage": {"include": True}}
        resp = post(body)
        attempts.append({"temperature": body["temperature"], "response": resp})
        if "error" in resp:
            break
        value = pb.extract_threshold_value(resp["choices"][0]["message"]["content"] or "")
        if value != -1:
            break
    out = {"messages_sha1": hashlib.sha1(json.dumps(messages).encode()).hexdigest(), "attempts": attempts}
    if earlier:
        out["earlier_failures"] = earlier
    cache.put(review, pmid, out)
    return out


def summarize(pb, cached):
    last = cached["attempts"][-1]["response"]
    usage = [a["response"].get("usage", {}) for a in cached["attempts"] if "error" not in a["response"]]
    row = {"attempts": len(cached["attempts"]),
           "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
           "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
           "cost": sum(u.get("cost", 0) or 0 for u in usage),
           "provider": last.get("provider"), "served_model": last.get("model")}
    if "error" in last:
        return {**row, "status": "api_failed", "decision": None}
    value = pb.extract_threshold_value(last["choices"][0]["message"]["content"] or "")
    return {**row, "status": "ok" if value != -1 else "parse_failed", "decision": None if value == -1 else value}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["test", "test_other"])
    ap.add_argument("--reviews", nargs="*", help="default: every review of the split")
    ap.add_argument("--provider", default="coreweave/fp16", help="OpenRouter endpoint tag, pinned, no fallbacks")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    commit = os.popen(f"git -C {LGAR_DIR} rev-parse HEAD").read().strip()
    assert commit == LGAR_COMMIT, f"external/lgar is at {commit}, expected {LGAR_COMMIT}"

    run = f"llama-3.3-70b__{args.provider.replace('/', '-')}__scale0-19__rq"
    out_dir = screening.RESULTS / "lgar" / run
    provider = {"order": [args.provider], "allow_fallbacks": False}

    records, info = load(args.split)
    reviews = args.reviews or sorted(records.review.unique())
    records = records[records.review.isin(reviews)].copy()
    pb = builder()
    cache = Cache(out_dir)

    jobs = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for review, df in records.groupby("review"):
            system = pb.create_system_message_prompt(system_message_rq, info[review])
            for _, rec in df.iterrows():
                messages = pb.build_prompt_and_message_list(
                    row={"title": rec.title, "abstract": rec.abstract}, prompt_template=zero_shot_prompt_template,
                    slr_context=info[review], system_message=system, few_shot_examples=None)
                jobs[ex.submit(score_record, pb, messages, provider, cache, review, rec.pmid)] = (review, rec.pmid)
        rows, done = [], 0
        for fut in as_completed(jobs):
            review, pmid = jobs[fut]
            rows.append({"review": review, "pmid": pmid, **summarize(pb, fut.result())})
            done += 1
            if done % 200 == 0:
                print(f"{done}/{len(jobs)}", flush=True)

    scores = pd.DataFrame(rows).merge(records[["review", "pmid", "label_abs", "label_content"]], on=["review", "pmid"])
    # LGAR: unparsable after all retries -> mean decision of the review; API failure -> lowest score (ours)
    mean = scores.groupby("review").decision.transform("mean")
    scores["llm_score"] = scores.decision.astype(float)
    scores.loc[scores.status == "parse_failed", "llm_score"] = mean
    scores.loc[scores.status == "api_failed", "llm_score"] = -1.0
    stem = "scores" if args.split == "test" else f"scores_{args.split}"
    path = out_dir / (f"{stem}.csv" if not args.reviews else f"{stem}__{'_'.join(sorted(reviews))}.csv")
    scores.sort_values(["review", "pmid"]).to_csv(path, index=False)

    print(scores.status.value_counts().to_string())
    print("providers:", scores.provider.value_counts().to_dict(), "| models:", scores.served_model.value_counts().to_dict())
    print(f"tokens in/out: {scores.prompt_tokens.sum():,} / {scores.completion_tokens.sum():,}  cost: ${scores.cost.sum():.3f}")
    print("decision histogram:", scores.decision.value_counts().sort_index().to_dict())
    print("wrote", path)


if __name__ == "__main__":
    main()
