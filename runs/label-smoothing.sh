#!/bin/bash
# Label-smoothing control for the distillation runs (FINDINGS entry 15). Log: runs/label-smoothing.log
# Same as runs/distill.sh students, but the "teacher" score is a constant per class: the 4B teacher's mean P(include)
# over train includes (0.8644) and excludes (0.1627). With --soft-weight 0.5 the targets are 0.932 / 0.081 for every
# record: as soft as the distillation targets on average, but without the teacher's per-record information.
cd /home/josh/experiments/decision-model-screener
LOG=runs/label-smoothing.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
SRC=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1
TEACHER=runs/Qwen3.5-4B__${SRC}/train_scores/${SRC}__step-844.jsonl
CONST=runs/label-smoothing.const_scores.jsonl
PY=.venv/bin/python

$PY - "$TEACHER" "$SRC" "$CONST" <<'PYEOF' >> $LOG 2>&1 || { log "FAILED building constant scores"; exit 1; }
import json, sys
teacher, src, out = sys.argv[1:]
t = [json.loads(l) for l in open(teacher)]
rows = [json.loads(l) for l in open(f"data/processed/training/requests/{src}/train.jsonl")]
meta = [json.loads(l) for l in open(f"data/processed/training/requests/{src}/train.meta.jsonl")]
assert [(a["review_id"], a["record_id"]) for a in t] == [(m["review_id"], m["record_id"]) for m in meta]
y = [r["questions"]["include"]["label"] for r in rows]
mean = {c: sum(a["p"] for a, l in zip(t, y) if l == c) / sum(1 for l in y if l == c) for c in (True, False)}
with open(out, "w") as f:
    for m, l in zip(meta, y):
        f.write(json.dumps({"review_id": m["review_id"], "record_id": m["record_id"], "p": mean[l]}) + "\n")
print(f"constant scores: include {mean[True]:.4f}, exclude {mean[False]:.4f} -> {out}")
PYEOF

for seed in 1 2 3; do
  log "seed=$seed: start"
  $PY scripts/train_decision_model.py --requests $SRC --model unsloth/Qwen3.5-0.8B \
    --max-steps 844 --schedule-steps 4220 --warmup-steps 60 --batch 64 \
    --eval-steps 100,200,300,422,633,844 --seed $seed --save-checkpoints \
    --soft-targets $CONST --soft-name const --soft-weight 0.5 \
    > runs/label-smoothing.seed$seed.out 2>&1 || { log "FAILED seed=$seed"; exit 1; }
  log "seed=$seed: done"
done
log "all done"
