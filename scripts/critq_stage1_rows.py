"""Criterion-question training rows for Stage 1 (user, 2026-12-02): Haiku writes yes/no questions from each Stage 1
Cochrane review's full-text criteria with the cleaned GEPA instructions; every INCLUDED record of the review gets one
row per question, target yes for include questions and no for exclude questions. Excluded records get no rows here.

  .venv/bin/python scripts/critq_stage1_rows.py --pilot 20      # 20 reviews (seeded), out: data/release/rows/cochrane_critq_pilot/
  .venv/bin/python scripts/critq_stage1_rows.py                 # all Stage 1 reviews, out: data/release/rows/cochrane_critq/

Instructions: runs/gepa-questions/p1seed/cleaned_instructions.txt (GEPA-optimized on Stage 1 reviews with the untrained
0.8B as judge, 6 hand edits that remove details of single training reviews; FINDINGS / NOTES 2026-12-02). Generator:
anthropic/claude-haiku-5.5 via OpenRouter, fixed worked example and JSON schema (scripts/critq_generate.py). Raw
responses cached in runs/critq-stage1/gen/ (one per request hash; reruns cost nothing). Records exactly as in the
Stage 1 rows (title, abstract only when present). Row format = release rows: state {"record": ...}, noul question.
"""
import argparse, json, random, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gepa_questions as gq  # noqa: E402  (generate(), OpenRouter key, fixed example and schema)

INSTRUCTIONS = ROOT / "runs/gepa-questions/p1seed/cleaned_instructions.txt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", type=int, default=0, help="only this many reviews (seeded sample)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--provider", default="azure", help="OpenRouter provider pinned, no fallbacks (pilot: all Azure)")
    args = ap.parse_args()
    instr = INSTRUCTIONS.read_text()
    cache_dir = ROOT / "runs/critq-stage1"
    (cache_dir / "gen").mkdir(parents=True, exist_ok=True)

    revs = {}
    for l, m in zip(open(ROOT / "data/release/rows/cochrane/train.jsonl"), open(ROOT / "data/release/rows/cochrane/train.meta.jsonl")):
        r, m = json.loads(l), json.loads(m)
        rv = revs.setdefault(m["review_id"], {"criteria": r["state"]["review"]["criteria"], "included": []})
        if r["target"]["yes"] > 0.5:
            rv["included"].append((m["record_id"], json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])))
    ids = sorted(r for r in revs if revs[r]["included"])
    if args.pilot:
        ids = sorted(random.Random(args.seed).sample(ids, args.pilot))
    out_dir = ROOT / "data/release/rows" / ("cochrane_critq_pilot" if args.pilot else "cochrane_critq")
    out_dir.mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(args.workers) as ex:
        gens = dict(zip(ids, ex.map(lambda r: gq.generate(cache_dir, instr, revs[r]["criteria"], args.provider), ids)))
    failed = [r for r, (qs, _) in gens.items() if not qs]
    questions = {r: [list(q) for q in gens[r][0]] for r in ids if gens[r][0]}
    (out_dir / "questions.json").write_text(json.dumps(questions, indent=1, ensure_ascii=False))

    n = Counter()
    with open(out_dir / "train.jsonl", "w") as fr, open(out_dir / "train.meta.jsonl", "w") as fm:
        for rid, qs in questions.items():
            for rec_id, rec in revs[rid]["included"]:
                for j, (t, s, q) in enumerate(qs):
                    y = 1.0 if t == "include" else 0.0
                    fr.write(json.dumps({"id": f"{rid}|{rec_id}|q{j}", "source": "cochrane_critq", "task": "screening",
                                         "state": {"record": rec}, "question": {"type": "noul", "instructions": q},
                                         "target": {"yes": y, "no": 1.0 - y}}, ensure_ascii=False) + "\n")
                    fm.write(json.dumps({"review_id": rid, "record_id": rec_id, "q": j, "type": t, "section": s,
                                         "label_source": "cochrane_included"}) + "\n")
                    n[t] += 1
    cost = sum(c for _, c in gens.values())
    summary = {"reviews": len(ids), "failed_generation": failed, "questions": sum(map(len, questions.values())),
               "included_records": sum(len(revs[r]["included"]) for r in questions), "rows": dict(n),
               "api_cost_usd_new_calls": round(cost, 4), "instructions": str(INSTRUCTIONS.relative_to(ROOT)),
               "generator": gq.GEN_MODEL}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
