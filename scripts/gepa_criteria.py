"""Optimize the selection criteria of one review with GEPA, scored by a fine-tuned decision model.

  python scripts/gepa_criteria.py --name <run> --check-data                    # data only, no GPU, no API
  python scripts/gepa_criteria.py --name <run> --score-only --gpu 0            # seed criteria on train + val, no API
  python scripts/gepa_criteria.py --name <run> --gpu 0 --max-proposals 100     # full optimization (OpenRouter)

The only artifact is the criteria text: runs/gepa-criteria/<run>/best_criteria.txt.

  python scripts/gepa_criteria.py --name <run> --test --gpu 0                  # u7, once, after the run has finished

Data (external/dspy/, not committed):
  train = pure_dataset_u6.csv, 70%          GEPA draws minibatches and reflects on their errors
  val   = pure_dataset_u6.csv, 30%          GEPA keeps candidates by their val score; best = best on val.
                                            Split stratified by label; records with the same normalized title stay
                                            in one split (u6 has duplicates).
  test  = pure_dataset_splits.csv ("u7")    the next update, cleaned like pure_dataset_u6 (both of its splits);
                                            touched only by --test, once, for the seed and the final criteria.
                                            Records that are the same paper as a u6 record (normalized title of 30+
                                            characters, or DOI, taken from the raw export dataset_u7.csv by title)
                                            are scored separately ("test_with_overlap"), because GEPA has seen them.
                                            Counts in data.json. dataset_u7.csv's own labels (raw, 134 differ on
                                            records not in u6) are not used.

Scoring: a OneJev slot-readout model in its training layout (scripts/slot_format.py): state = {"review":
{"criteria": <candidate>}}, question = INCLUDE + record {"title", "abstract"} as indented JSON; P(include) = softmax
over the two option letters. Records without abstract are scored on the title. No record is dropped.

GEPA unit = one record, judged on its own. Score = probability of the reviewers' decision (P(include) for an include,
1 - P(include) for an exclude). Side information = the record's title and abstract, the predicted probability and the
expected probability (1 or 0); nothing else. GEPA's train and val example sets are class-balanced (every include plus an
equal seeded sample of excludes); the final metrics in final_metrics.json / test_metrics.json use every record.

Caches (all in the run dir): scores.jsonl (one P per criteria hash and record), candidates.jsonl (criteria text by
hash), reflection/ (raw OpenRouter responses, keyed by prompt hash), gepa/ (GEPA state). Re-running resumes from them.
"""
import argparse, hashlib, json, math, os, random, re, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "external" / "OneJev"))
import slot_format as sf  # noqa: E402

DATA = ROOT / "external" / "dspy"
SEED = ROOT / "gepa" / "seed_criteria.txt"
HF = Path.home() / ".cache" / "huggingface" / "hub"
MODELS = {  # base model, LoRA adapter (last checkpoint)
    "0.8b-kd": (HF / "models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891",
                ROOT / "runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__kd-9bdta-w0.5__lora16__seed1/adapter"),
    "4b-kd": (HF / "models--OmniJev--OneJev-4B/snapshots/c5ab4dae8d9e3c12cf060db2c6487c08851fed06",
              ROOT / "runs/OneJev-4B__plus-cochrane-train_neg1__slot-causal__kd-9bdta-w0.5__lora16__seed1/adapter"),
}
REFLECTION_LM = "anthropic/claude-sonnet-5.5"  # OpenRouter id (= anthropic/claude-sonnet-5.5-20260928); each cached
                                              # response records the exact model that answered
MAX_CRITERIA_CHARS = 6000

OBJECTIVE = """Write the selection criteria (eligibility criteria) of a systematic review so that a fixed screening model, applying them to one record at a time, gives a high probability of inclusion to the records the reviewers included and a low probability to the records they excluded at the title/abstract stage."""

BACKGROUND = """How the criteria are used: a small fine-tuned decision model reads the criteria together with the title and abstract of ONE record and outputs the probability that the record should be included ("it meets all inclusion criteria and none of the exclusion criteria"). Each record is judged on its own. The model was trained on Cochrane reviews, so it reads criteria best in Cochrane style.

Each test case is one record. Its score is the probability the model gives to the reviewers' decision: the predicted probability if the expected probability is 1 (included), one minus it if the expected probability is 0 (excluded). Test cases are half included, half excluded records.

The review: a review of intervention studies in schizophrenia and other psychotic disorders that has no fixed selection criteria yet. The records come from its literature search updates; the labels are the reviewers' include/exclude decisions.

Format rules for the criteria:
- Plain text, one line per section, each line starting with its heading: "Types of studies:", "Types of participants:", "Types of interventions:"; a line "Types of outcome measures:" is optional (outcome criteria usually hurt at title/abstract stage).
- Write inclusion and exclusion statements inside the sections, in full sentences, as a Cochrane review would ("We included ...", "We excluded ...").
- General criteria only: never name or quote specific records, titles, authors or trials. The criteria must work for future search results of the same review.
- At most about 800 words."""


# ---------- data ----------

def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t or "").lower()).strip()


def norm_doi(d):
    d = clean(d).lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


def clean(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    return str(x).strip()


def record_of(title, abstract):
    """The record exactly as in training: title, and abstract only when there is one."""
    rec = {"title": clean(title)}
    if clean(abstract) and clean(abstract).lower() != "nan":
        rec["abstract"] = clean(abstract)
    return rec


def stats(items):
    return {"records": len(items), "includes": sum(x["label"] for x in items),
            "title_only": sum("abstract" not in x["record"] for x in items)}


def load_data(seed: int, val_frac: float):
    """u6 -> train/val (stratified by label; records with the same normalized title stay in one split);
    u7 -> test, without the records that are the same paper as a u6 record (test_overlap, reported separately)."""
    u6 = pd.read_csv(DATA / "pure_dataset_u6.csv")
    u7 = pd.read_csv(DATA / "pure_dataset_splits.csv")
    raw7 = pd.read_csv(DATA / "dataset_u7.csv")  # only for DOIs
    groups = {}
    for i, r in enumerate(u6.itertuples()):
        item = {"id": f"u6:{i}", "record": record_of(r.title, r.abstract), "label": int(bool(r.label))}
        key = norm_title(r.title) if len(norm_title(r.title)) >= 30 else item["id"]
        groups.setdefault(key, []).append(item)
    rng = random.Random(seed)
    train, val = [], []
    for want in (1, 0):  # stratify: groups with an include, then the rest
        gs = sorted((g for g in groups.values() if (max(x["label"] for x in g) == 1) == (want == 1)),
                    key=lambda g: g[0]["id"])
        rng.shuffle(gs)
        n_val = round(len(gs) * val_frac)
        for j, g in enumerate(gs):
            (val if j < n_val else train).extend(g)
    seen = {norm_title(t) for t in u6.title if len(norm_title(t)) >= 30}
    seen_doi = {norm_doi(d) for d in u6.doi if norm_doi(d)}
    test, overlap = [], []
    doi_of = {}
    for t, d in zip(raw7.title, raw7.doi):
        if len(norm_title(t)) >= 30 and norm_doi(d):
            doi_of.setdefault(norm_title(t), set()).add(norm_doi(d))
    for r in u7.itertuples():
        item = {"id": f"u7:{r.paper_id}", "record": record_of(r.title, r.abstract), "label": int(bool(r.label))}
        same = norm_title(r.title) in seen or bool(doi_of.get(norm_title(r.title), set()) & seen_doi)
        (overlap if same else test).append(item)
    summary = {"train": {"file": "pure_dataset_u6.csv", **stats(train)},
               "val": {"file": f"pure_dataset_u6.csv ({val_frac:.0%} of title groups, seed {seed})", **stats(val)},
               "test": {"file": "pure_dataset_splits.csv (both splits), without records also in u6", **stats(test)},
               "test_overlap_same_paper_as_u6": stats(overlap)}
    assert all(x["record"]["title"] or "abstract" in x["record"] for x in train + val + test + overlap)
    return train, val, test, overlap, summary


def balanced(items, seed):
    """Every include plus as many excludes (seeded sample), shuffled: the GEPA example set. Without this, a
    minibatch of a few records would rarely contain an include (about 8% of records). The full, unbalanced sets
    are still scored for the final metrics."""
    rng = random.Random(seed)
    pos = [x for x in items if x["label"]]
    neg = sorted((x for x in items if not x["label"]), key=lambda x: x["id"])
    out = pos + rng.sample(neg, min(len(pos), len(neg)))
    rng.shuffle(out)
    return out


# ---------- scoring ----------

def chash(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Scorer:
    """P(include) per (criteria, record), cached on disk; the model is loaded on first use."""

    def __init__(self, run_dir: Path, model: str, gpu: str, batch_tokens: int):
        self.run_dir, self.model_name, self.gpu, self.batch_tokens = run_dir, model, gpu, batch_tokens
        self.bundle = None
        self.cache = {}
        self.f_scores = run_dir / "scores.jsonl"
        self.f_cands = run_dir / "candidates.jsonl"
        if self.f_scores.exists():
            for line in open(self.f_scores):
                r = json.loads(line)
                self.cache[r["criteria"], r["id"]] = r["p"]
        self.known = {json.loads(l)["criteria"] for l in open(self.f_cands)} if self.f_cands.exists() else set()

    def _load(self):
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = self.gpu
        from train import common  # OneJev
        from peft import PeftModel
        base, adapter = MODELS[self.model_name]
        self.bundle = common.load_bundle(str(base), device="cuda:0", dtype="bfloat16")
        self.bundle.model = PeftModel.from_pretrained(self.bundle.model, str(adapter)).merge_and_unload()
        self.bundle.model.eval()

    def score(self, criteria: str, items: list) -> np.ndarray:
        h = chash(criteria)
        if h not in self.known:
            with open(self.f_cands, "a") as f:
                f.write(json.dumps({"criteria": h, "text": criteria, "time": time.strftime("%F %T")}) + "\n")
            self.known.add(h)
        todo = [x for x in items if (h, x["id"]) not in self.cache]
        if todo:
            import torch
            from train import common  # OneJev
            if self.bundle is None:
                self._load()
            rows = [{"id": x["id"], "source": "gepa", "task": "screening",
                     "state": sf.state({"criteria": criteria}),
                     "question": {"type": "noul", "instructions": sf.question(x["record"])},
                     "target": {"yes": float(x["label"]), "no": 1.0 - x["label"]}} for x in todo]
            with torch.autocast("cuda", dtype=torch.bfloat16):
                scored = common.collect_slot_logits(self.bundle, rows, max_len=10**6, batch_tokens=self.batch_tokens,
                                                    max_rows=64, device="cuda:0", quiet=True)
            assert sorted(s.idx for s in scored) == list(range(len(rows))), "records were skipped"
            with open(self.f_scores, "a") as f:
                for s in scored:
                    assert s.labels == ["yes", "no"]
                    p = torch.softmax(torch.tensor(s.logits, dtype=torch.float32), -1)[0].item()
                    self.cache[h, todo[s.idx]["id"]] = p
                    f.write(json.dumps({"criteria": h, "id": todo[s.idx]["id"], "p": p}) + "\n")
        return np.array([self.cache[h, x["id"]] for x in items])


def evaluate_record(x, p):
    """Score = probability the model gives to the reviewers' decision. Side info = only what the model saw, what it
    predicted and what was expected."""
    side = {"title": x["record"]["title"], "abstract": x["record"].get("abstract", "(no abstract)"),
            "predicted_probability": round(float(p), 3), "expected_probability": float(x["label"])}
    return (float(p) if x["label"] else 1.0 - float(p)), side


def full_metrics(scorer, criteria, items):
    """Per-record: mean probability of the right decision (all records, and class-balanced), sensitivity and
    specificity at P >= 0.5. Ranking metrics over all records (MAP, WSS@95%, ...) as used elsewhere in the repo."""
    from screening import metrics
    p = scorer.score(criteria, items)
    y = np.array([x["label"] for x in items])
    correct = np.where(y == 1, p, 1 - p)
    out = {"mean_p_correct": round(100 * float(correct.mean()), 2),
           "mean_p_correct_balanced": round(50 * float(correct[y == 1].mean() + correct[y == 0].mean()), 2),
           "sensitivity@0.5": round(100 * float((p[y == 1] >= 0.5).mean()), 2),
           "specificity@0.5": round(100 * float((p[y == 0] < 0.5).mean()), 2)}
    order = sorted(range(len(items)), key=lambda i: (-p[i], items[i]["id"]))  # ties broken by record id
    out.update({k: round(100 * v, 2) for k, v in metrics(y[order]).items()})
    return out


# ---------- reflection LM (OpenRouter, raw responses cached) ----------

def make_reflection_lm(run_dir: Path, model: str):
    import requests
    for line in open(ROOT / ".env"):
        if line.startswith("OPENROUTER_API_KEY="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
    cache = run_dir / "reflection"
    cache.mkdir(exist_ok=True)

    def lm(prompt):
        messages = prompt if isinstance(prompt, list) else [{"role": "user", "content": prompt}]
        body = {"model": model, "messages": messages, "max_tokens": 16000}
        f = cache / f"{hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]}.json"
        if f.exists():
            resp = json.loads(f.read_text())["response"]
        else:
            for attempt in range(4):
                r = requests.post("https://openrouter.ai/api/v1/chat/completions", timeout=600,
                                  headers={"Authorization": f"Bearer {key}"}, json=body)
                if r.status_code == 200 and r.json().get("choices"):
                    break
                print(f"reflection call failed ({r.status_code}): {r.text[:300]}", flush=True)
                time.sleep(20 * (attempt + 1))
            r.raise_for_status()
            resp = r.json()
            f.write_text(json.dumps({"request": body, "response": resp}, ensure_ascii=False))
        assert resp.get("model", "").startswith(model), f"unexpected model {resp.get('model')} for {model}"
        return resp["choices"][0]["message"]["content"]

    return lm


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="run directory under runs/gepa-criteria/")
    ap.add_argument("--model", default="0.8b-kd", choices=sorted(MODELS))
    ap.add_argument("--gpu", default="0", help="physical GPU index")
    ap.add_argument("--batch-tokens", type=int, default=32768)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--minibatch", type=int, default=8, help="train records per GEPA reflection step")
    ap.add_argument("--max-proposals", type=int, default=100,
                    help="GEPA budget: number of reflection calls (new candidates)")
    ap.add_argument("--reflection-lm", default=REFLECTION_LM)
    ap.add_argument("--check-data", action="store_true", help="print the data summary and stop")
    ap.add_argument("--val-frac", type=float, default=0.3, help="share of u6 used as val")
    ap.add_argument("--score-only", action="store_true", help="score the seed criteria on train and val and stop")
    ap.add_argument("--test", action="store_true",
                    help="score seed and best_criteria.txt on u7 ONCE (refuses if test_metrics.json exists)")
    args = ap.parse_args()

    run_dir = ROOT / "runs" / "gepa-criteria" / args.name
    run_dir.mkdir(parents=True, exist_ok=True)
    train, val, test, overlap, summary = load_data(args.seed, args.val_frac)
    gepa_train, gepa_val = balanced(train, args.seed), balanced(val, args.seed + 1)
    summary["gepa_examples"] = {"train": len(gepa_train), "val": len(gepa_val), "balanced": True}
    print(json.dumps(summary, indent=2))
    (run_dir / "data.json").write_text(json.dumps(summary, indent=2))
    if args.check_data:
        return

    config = {k: v for k, v in vars(args).items()}
    config["model_paths"] = [str(p) for p in MODELS[args.model]]
    cfg_file = run_dir / "config.json"
    if cfg_file.exists():  # resuming: same model and data split, or the score cache would mix runs
        old = json.loads(cfg_file.read_text())
        for k in ("model", "seed", "val_frac"):
            assert old[k] == config[k], f"run dir was made with {k}={old[k]}"
    if not args.test:
        cfg_file.write_text(json.dumps(config, indent=2))

    seed_text = SEED.read_text().strip()
    scorer = Scorer(run_dir, args.model, args.gpu, args.batch_tokens)

    if args.test:  # frozen criteria only: the seed and the finished run's best_criteria.txt, scored once
        out_file = run_dir / "test_metrics.json"
        assert not out_file.exists(), f"{out_file} exists: the test set is scored once per frozen configuration"
        assert (run_dir / "final_metrics.json").exists(), "the optimization has not finished"
        best = (run_dir / "best_criteria.txt").read_text().strip()
        out = {"labels": "cleaned include/exclude decisions in pure_dataset_splits.csv (u7)",
               "seed_criteria": chash(seed_text), "best_criteria": chash(best),
               "seed": {"test": full_metrics(scorer, seed_text, test),
                        "test_with_overlap": full_metrics(scorer, seed_text, test + overlap)},
               "best": {"test": full_metrics(scorer, best, test),
                        "test_with_overlap": full_metrics(scorer, best, test + overlap)}}
        out_file.write_text(json.dumps(out, indent=2))
        print(json.dumps(out, indent=2))
        return

    if args.score_only:
        out = {"criteria": chash(seed_text), "train": full_metrics(scorer, seed_text, train),
               "val": full_metrics(scorer, seed_text, val)}
        print(json.dumps(out, indent=2))
        (run_dir / "seed_metrics.json").write_text(json.dumps(out, indent=2))
        return

    from gepa.optimize_anything import optimize_anything, GEPAConfig, EngineConfig, ReflectionConfig

    def batch_evaluator(pairs):
        results = [None] * len(pairs)
        by_cand = {}
        for i, (criteria, x) in enumerate(pairs):
            if len(criteria) > MAX_CRITERIA_CHARS:
                results[i] = (0.0, {"error": f"criteria have {len(criteria)} characters; the limit is "
                                             f"{MAX_CRITERIA_CHARS}. Shorten them."})
            else:
                by_cand.setdefault(criteria, []).append(i)
        for criteria, idx in by_cand.items():   # one model pass per candidate
            p = scorer.score(criteria, [pairs[i][1] for i in idx])
            for i, pi in zip(idx, p):
                results[i] = evaluate_record(pairs[i][1], pi)
        return results

    result = optimize_anything(
        seed_candidate={"selection_criteria": seed_text},
        batch_evaluator=lambda pairs: batch_evaluator([(c["selection_criteria"], e) for c, e in pairs]),
        dataset=gepa_train, valset=gepa_val,
        objective=OBJECTIVE, background=BACKGROUND,
        config=GEPAConfig(
            engine=EngineConfig(run_dir=str(run_dir / "gepa"), seed=args.seed, max_candidate_proposals=args.max_proposals,
                                parallel=False, max_workers=1, cache_evaluation=True),
            reflection=ReflectionConfig(reflection_lm=make_reflection_lm(run_dir, args.reflection_lm),
                                        reflection_minibatch_size=args.minibatch)))

    best = result.best_candidate["selection_criteria"]
    (run_dir / "best_criteria.txt").write_text(best + "\n")
    final = {"best_criteria": chash(best), "seed_criteria": chash(seed_text),
             "seed": {"train": full_metrics(scorer, seed_text, train), "val": full_metrics(scorer, seed_text, val)},
             "best": {"train": full_metrics(scorer, best, train), "val": full_metrics(scorer, best, val)},
             "candidates": len(result.candidates),
             "val_mean_p_correct_balanced": [round(float(s), 4) for s in result.val_aggregate_scores]}
    (run_dir / "final_metrics.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2))


if __name__ == "__main__":
    main()
