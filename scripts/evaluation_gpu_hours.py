"""Sum evaluation GPU hours over the scoring runs whose results are in the paper (user, 2026-12-22: "only report
training and evaluation runs in the paper"; training: scripts/training_gpu_hours.py).

Sources (all single-GPU):
- vLLM scoring: seconds in <run>/<task>/speed.jsonl, kept by the rules in keep() below.
- Per-criterion QA of app:qa (PicoJev and base models on the questions of Akinseloyin et al.):
  "all done in <s>s" in runs/critq/logs/eval_akin_*.log.
- Fixed entries without a timing file: MedCPT embedding of PubMed for the dense search, 1.5 h on 2 GPUs
  (INFERENCE.md); monoT5-3B for LGAR, 65.5 + 38.4 min (NOTES 2026-12-11).
Not counted: runs not in the paper (HyDE dense and register scoring, GEPA criteria, abbreviation and abstract-criteria
variants, TREC CT, PubMedQA, prompted Qwen, base models on SYNERGY+ and in tab:screen3, pilots, archived runs) and API
systems (Jev, LGAR's LLM).

  .venv/bin/python scripts/evaluation_gpu_hours.py results/compute/evaluation_gpu_hours.csv
"""
import csv, glob, json, re, sys

FIXED = {"medcpt_pubmed_embedding": 3.0, "lgar_monot5": (65.5 + 38.4) / 60}
FINAL_TASKS = {"vllm", "vllm_timing", "vllm_nocrit", "vllm_swap", "vllm_dense_title", "vllm_register_title"}


def keep(top, task, run):
    if top == "baselines":  # Qwen3-Reranker zero-shot and fine-tuned with our recipe (app:reranker)
        return re.fullmatch(r"qwen3-reranker-(0\.6b|4b|8b)(-ft-cont_seed\d)?", run) is not None
    if top == "final":
        return task in FINAL_TASKS or (task == "vllm_synergy" and not run.startswith("base_"))
    if top == "screen3":  # tab:screen3 without the base models (dropped 2026-12-21)
        return not run.startswith("base_") and "pilot" not in run
    return top == "title"  # app:title, every variant in tab:title and the timing runs


rows = []
for f in sorted(glob.glob("runs/**/speed.jsonl", recursive=True)):
    p = f.split("/")
    top, task = p[1], p[-2]
    run = p[2] if top in ("baselines", "screen3") else "/".join(p[2:-2])
    if not keep(top, task, run):
        continue
    s = 0.0
    for line in open(f):
        try:
            s += json.loads(line).get("seconds") or 0
        except json.JSONDecodeError:
            continue
    rows.append({"part": f"{top}/{task}", "source": f, "gpu_hours": s / 3600})
for f in sorted(glob.glob("runs/critq/logs/eval_akin_*.log")):
    s = sum(int(x) for x in re.findall(r"all done in (\d+)s", open(f).read()))
    rows.append({"part": "critq/akinseloyin", "source": f, "gpu_hours": s / 3600})
for k, v in FIXED.items():
    rows.append({"part": k, "source": "fixed", "gpu_hours": v})

with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
by = {}
for r in rows:
    by[r["part"].split("/")[0]] = by.get(r["part"].split("/")[0], 0) + r["gpu_hours"]
print({k: round(v, 2) for k, v in by.items()})
print(f"total evaluation GPU h: {sum(r['gpu_hours'] for r in rows):.1f}")
