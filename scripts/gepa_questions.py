"""Optimize the instructions (system prompt) with which Haiku writes criterion questions, using GEPA, on Stage 1 Cochrane
training reviews. Val/test reviews are never used inside the optimization.

  # 1. scoring server (vLLM venv), untrained 0.8B as the judge (user, 2026-12-02):
  CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/python scripts/critq_score_server.py --run base_0.8B_seed0 --port 8765
  # 2. GEPA (.venv):
  .venv/bin/python scripts/gepa_questions.py --name p1seed --max-proposals 40
  .venv/bin/python scripts/gepa_questions.py --name p1seed --val17      # afterwards: best + seed prompt on CLEF val

Candidate = {"instructions": system prompt}. Seed = the first Haiku prompt (p1), taken verbatim from the cached requests
in runs/critq/gen/anthropic_claude-haiku-5.5/ (p1 beat p2 on CLEF val with the 9B: MAP abs 56.0 vs 52.8). The worked
example (CD008893, a training review) and the JSON schema stay fixed (scripts/critq_generate.py).

GEPA example = one review. Rollout: Haiku (anthropic/claude-haiku-5.5, OpenRouter) writes the questions from the
review's full-text criteria; the judge answers every (record, question); record score = prod(p include) *
prod(1 - p exclude) (rule B); example score = average precision of the review's records. Labels: Stage 1 rows
(Cochrane included studies vs PubMed similar articles; final decisions after full text). Reviews: Stage 1 reviews with
>= 8 includes, not in CLEF val/test, shuffled with --seed; first 60 = GEPA train, next 40 = GEPA val.
Caches: Haiku responses runs/gepa-questions/<name>/gen/, reflection responses .../reflection/, GEPA state .../gepa/.
"""
import argparse, hashlib, json, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from critq_generate import EXAMPLE_CRITERIA, EXAMPLE_OUTPUT, SCHEMA  # noqa: E402

URL = "https://openrouter.ai/api/v1/chat/completions"
GEN_MODEL = "anthropic/claude-haiku-5.5"
REFLECTION_LM = "anthropic/claude-sonnet-5.5"
MAX_CHARS = 8000
KEY = next(l.split("=", 1)[1].strip().strip('"') for l in open(ROOT / ".env") if l.startswith("OPENROUTER_API_KEY="))

OBJECTIVE = """Write the instructions (system prompt) for an LLM that turns the selection criteria of a systematic review into yes/no questions, so that a small screening model answering those questions ranks the studies the reviewers included above the studies they excluded."""

BACKGROUND = """Pipeline for one review:
1. The LLM receives your instructions as its system prompt, then one fixed worked example (criteria of a cocoa/blood-pressure review and the questions written for it), then the full-text selection criteria of the review. It must return JSON: a list of questions, each with type ("include": yes = criterion met; "exclude": yes = record must be excluded), section (design, participants, intervention, comparison, detail) and the question text. The JSON format is enforced; your instructions only shape which questions are written and how.
2. A small decision model (not an LLM chat model) answers each question separately for each record. It sees only the record (title and abstract of ONE study) and ONE question, never the review or the other questions, and returns P(yes).
3. Record score = product of P(yes) over include questions times product of (1 - P(yes)) over exclude questions. Records are ranked by this score; the review's score is the average precision of that ranking.

Records and labels: Cochrane reviews; included = studies the review included (decided after full text); excluded = PubMed "similar articles" of the included studies that the review did not include. About half of the records are included. Many abstracts do not report every detail the criteria mention.

What the score rewards: questions on which included studies get high P(yes) (include questions) or low P(yes) (exclude questions) while excluded studies do not. One weak or wrong question can pull down every included study, because scores multiply. Questions that turn permissions into requirements, ask about things abstracts rarely report, split one criterion into overlapping questions, or are vague tend to hurt.

The instructions must work for any review (different topics, study designs and criteria styles). Never mention specific reviews, conditions or studies. Keep them under about 1,200 words."""


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]


# ---------- data ----------

def load_reviews(seed):
    held = set()
    for split in ("val", "test", "test_other"):
        for l in open(ROOT / f"data/release/rows/benchmark/{split}.meta.jsonl"):
            held.add(json.loads(l)["review_id"])
    revs = {}
    for l, m in zip(open(ROOT / "data/release/rows/cochrane/train.jsonl"), open(ROOT / "data/release/rows/cochrane/train.meta.jsonl")):
        r, m = json.loads(l), json.loads(m)
        rv = revs.setdefault(m["review_id"], {"id": m["review_id"], "criteria": r["state"]["review"]["criteria"], "records": []})
        assert rv["criteria"] == r["state"]["review"]["criteria"]
        rec = json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])
        rv["records"].append({"id": m["record_id"], "record": rec, "label": int(r["target"]["yes"] > 0.5)})
    assert not held & set(revs), "a Stage 1 review is a CLEF val/test review"
    ok = sorted(r for r, v in revs.items() if sum(x["label"] for x in v["records"]) >= 8
                and sum(1 - x["label"] for x in v["records"]) >= 1)
    random.Random(seed).shuffle(ok)
    return [revs[r] for r in ok[:60]], [revs[r] for r in ok[60:100]]


# ---------- generation and scoring ----------

def generate(run_dir, instructions, criteria, provider=None):
    """provider: optional OpenRouter provider slug to pin (no fallbacks). None keeps the request body of the GEPA run,
    so its cached responses stay valid."""
    prov = {"require_parameters": True}
    if provider:
        prov.update({"order": [provider], "allow_fallbacks": False})
    body = {"model": GEN_MODEL, "max_tokens": 16000, "provider": prov, "usage": {"include": True},
            "response_format": {"type": "json_schema", "json_schema": {"name": "questions", "strict": True, "schema": SCHEMA}},
            "messages": [{"role": "system", "content": instructions},
                         {"role": "user", "content": f"Selection criteria:\n{EXAMPLE_CRITERIA}"},
                         {"role": "assistant", "content": json.dumps(EXAMPLE_OUTPUT, ensure_ascii=False)},
                         {"role": "user", "content": f"Selection criteria:\n{criteria}"}]}
    f = run_dir / "gen" / f"{h(body)}.json"
    if f.exists():
        resp = json.loads(f.read_text())["response"]
    else:
        for attempt in range(5):
            try:
                r = requests.post(URL, headers={"Authorization": f"Bearer {KEY}"}, json=body, timeout=300)
                resp = r.json()
                if r.ok and resp.get("choices"):
                    json.loads(resp["choices"][0]["message"]["content"])
                    break
            except Exception as e:  # network or invalid JSON: retry
                resp = {"error": str(e)}
            time.sleep(5 * (attempt + 1))
        else:
            return None, 0.0
        f.write_text(json.dumps({"request": body, "response": resp}, ensure_ascii=False))
    qs = json.loads(resp["choices"][0]["message"]["content"])["questions"]
    return [(q["type"], q["section"], q["question"].strip()) for q in qs if q["question"].strip()], \
        float((resp.get("usage") or {}).get("cost") or 0)


def judge(pairs, port):
    r = requests.post(f"http://127.0.0.1:{port}/score", json={"pairs": pairs}, timeout=3600)
    r.raise_for_status()
    return r.json()["p_yes"]


def average_precision(y):
    y = np.asarray(y)
    hits = np.cumsum(y)
    return float((hits / np.arange(1, len(y) + 1) * y).sum() / y.sum())


def evaluate_many(run_dir, port, jobs):
    """jobs: list of (instructions, review). Returns (score, side_info) per job."""
    with ThreadPoolExecutor(16) as ex:
        gens = list(ex.map(lambda j: generate(run_dir, j[0], j[1]["criteria"]), jobs))
    pairs, spans = [], []
    for (instr, rv), (qs, _) in zip(jobs, gens):
        start = len(pairs)
        for x in rv["records"]:
            for _, _, q in qs or []:
                pairs.append({"record": x["record"], "question": q})
        spans.append((start, len(pairs)))
    p_all = judge(pairs, port) if pairs else []
    out = []
    for (instr, rv), (qs, _), (a, b) in zip(jobs, gens, spans):
        if not qs:
            out.append((0.0, {"error": "the question writer returned no valid questions for these criteria"}))
            continue
        P = np.array(p_all[a:b]).reshape(len(rv["records"]), len(qs))
        inc = np.array([t == "include" for t, _, _ in qs])
        good = np.where(inc, P, 1 - P)
        score = good.prod(axis=1)
        y = np.array([x["label"] for x in rv["records"]])
        order = sorted(range(len(y)), key=lambda i: (-score[i], rv["records"][i]["id"]))
        ap = average_precision(y[order])
        per_q = [{"type": t, "section": s, "question": q,
                  "median_P_yes_included": round(float(np.median(P[y == 1, j])), 2),
                  "median_P_yes_excluded": round(float(np.median(P[y == 0, j])), 2)} for j, (t, s, q) in enumerate(qs)]
        ranks = {i: r + 1 for r, i in enumerate(order)}
        worst_inc = sorted(np.where(y == 1)[0], key=lambda i: -ranks[i])[:3]
        best_exc = sorted(np.where(y == 0)[0], key=lambda i: ranks[i])[:2]
        show = lambda i: {"title": rv["records"][i]["record"].get("title", ""), "rank": ranks[i], "of": len(y),  # noqa: E731
                          "P_yes_per_question": [round(float(v), 2) for v in P[i]]}
        side = {"selection_criteria": rv["criteria"][:4000], "average_precision": round(ap, 3),
                "records": f"{int(y.sum())} included, {int((1 - y).sum())} excluded",
                "questions": per_q, "lowest_ranked_included": [show(i) for i in worst_inc],
                "highest_ranked_excluded": [show(i) for i in best_exc]}
        out.append((ap, side))
    return out


def make_reflection_lm(run_dir):
    cache = run_dir / "reflection"
    cache.mkdir(exist_ok=True)

    def lm(prompt):
        messages = prompt if isinstance(prompt, list) else [{"role": "user", "content": prompt}]
        body = {"model": REFLECTION_LM, "messages": messages, "max_tokens": 16000, "usage": {"include": True}}
        f = cache / f"{h(body)}.json"
        if f.exists():
            resp = json.loads(f.read_text())["response"]
        else:
            for attempt in range(4):
                r = requests.post(URL, timeout=900, headers={"Authorization": f"Bearer {KEY}"}, json=body)
                if r.status_code == 200 and r.json().get("choices"):
                    break
                print(f"reflection call failed ({r.status_code}): {r.text[:300]}", flush=True)
                time.sleep(20 * (attempt + 1))
            r.raise_for_status()
            resp = r.json()
            f.write_text(json.dumps({"request": body, "response": resp}, ensure_ascii=False))
        assert resp.get("model", "").startswith(REFLECTION_LM), resp.get("model")
        return resp["choices"][0]["message"]["content"]

    return lm


def seed_instructions():
    f = sorted((ROOT / "runs/critq/gen/anthropic_claude-haiku-5.5").glob("CD*.json"))
    s = {json.loads(x.read_text())["request"]["messages"][0]["content"] for x in f}
    assert len(s) == 1
    return s.pop()


def cost_so_far(run_dir):
    c = 0.0
    for sub in ("gen", "reflection"):
        for f in (run_dir / sub).glob("*.json"):
            c += float((json.loads(f.read_text())["response"].get("usage") or {}).get("cost") or 0)
    return round(c, 4)


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--minibatch", type=int, default=4)
    ap.add_argument("--max-proposals", type=int, default=40)
    ap.add_argument("--val17", action="store_true", help="best and seed instructions on the 17 CLEF val reviews")
    ap.add_argument("--instructions", default="best_instructions.txt", help="--val17: file in the run dir")
    ap.add_argument("--tag", default="", help="--val17: output results/critq/questions_<tag>.json (default gepa_<name>)")
    args = ap.parse_args()
    run_dir = ROOT / "runs/gepa-questions" / args.name
    (run_dir / "gen").mkdir(parents=True, exist_ok=True)
    seed = seed_instructions()
    (run_dir / "seed_instructions.txt").write_text(seed)

    if args.val17:  # writes questions files in the critq format; scoring with critq_score.py / critq_proxy.py
        crit = json.loads((ROOT / "runs/critq/criteria_val.json").read_text())
        best = (run_dir / args.instructions).read_text()
        for tag, instr in ((args.tag or "gepa_" + args.name, best),):
            with ThreadPoolExecutor(8) as ex:
                res = dict(zip(sorted(crit), ex.map(lambda r: generate(run_dir, instr, crit[r]), sorted(crit))))
            out = {"_about": f"Haiku 5.5 with the instructions runs/gepa-questions/{args.name}/{args.instructions}, "
                             f"from the criteria only"}
            out.update({r: [list(q) for q in res[r][0]] for r in sorted(res)})
            (ROOT / f"results/critq/questions_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
            print(tag, sum(len(v) for k, v in out.items() if not k.startswith("_")), "questions; API cost so far",
                  cost_so_far(run_dir))
        return

    train, val = load_reviews(args.seed)
    info = {"train": [r["id"] for r in train], "val": [r["id"] for r in val],
            "records": {"train": sum(len(r["records"]) for r in train), "val": sum(len(r["records"]) for r in val)},
            "gen_model": GEN_MODEL, "reflection_lm": REFLECTION_LM, "judge": "base_0.8B_seed0 (critq_score_server.py)",
            "args": vars(args)}
    (run_dir / "data.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in info.items() if k not in ("train", "val")}), flush=True)

    from gepa.optimize_anything import optimize_anything, GEPAConfig, EngineConfig, ReflectionConfig

    def batch_evaluator(pairs):
        res = [None] * len(pairs)
        jobs, idx = [], []
        for i, (cand, rv) in enumerate(pairs):
            if len(cand["instructions"]) > MAX_CHARS:
                res[i] = (0.0, {"error": f"instructions have {len(cand['instructions'])} characters; limit {MAX_CHARS}"})
            else:
                jobs.append((cand["instructions"], rv))
                idx.append(i)
        for i, r in zip(idx, evaluate_many(run_dir, args.port, jobs)):
            res[i] = r
        print(time.strftime("%H:%M:%S"), f"evaluated {len(pairs)} (candidate, review) pairs; mean AP "
              f"{np.mean([r[0] for r in res]):.3f}; API cost so far ${cost_so_far(run_dir)}", flush=True)
        return res

    result = optimize_anything(
        seed_candidate={"instructions": seed},
        batch_evaluator=batch_evaluator, dataset=train, valset=val, objective=OBJECTIVE, background=BACKGROUND,
        config=GEPAConfig(
            engine=EngineConfig(run_dir=str(run_dir / "gepa"), seed=args.seed, max_candidate_proposals=args.max_proposals,
                                parallel=False, max_workers=1, cache_evaluation=True),
            reflection=ReflectionConfig(reflection_lm=make_reflection_lm(run_dir), reflection_minibatch_size=args.minibatch)))
    best = result.best_candidate["instructions"]
    (run_dir / "best_instructions.txt").write_text(best)
    final = {"candidates": len(result.candidates),
             "val_mean_AP": [round(float(s), 4) for s in result.val_aggregate_scores],
             "seed_val_mean_AP": round(float(result.val_aggregate_scores[0]), 4),
             "best_val_mean_AP": round(float(max(result.val_aggregate_scores)), 4),
             "api_cost_usd": cost_so_far(run_dir)}
    (run_dir / "final.json").write_text(json.dumps(final, indent=1))
    print(json.dumps(final, indent=1))


if __name__ == "__main__":
    main()
