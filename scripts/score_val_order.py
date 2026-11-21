"""Does the order of review and record in the state matter to a trained decision model? (no retraining)

  python scripts/score_val_order.py --run <run dir name> --step 2344 --order review-first --gpu 0

Training renders the state with sorted keys, so the model has only ever seen {"record": ..., "review": ...}.
For prefix caching in vLLM the review (shared by all records of a review) should come first. This scores the val
requests of the run's request set with a saved checkpoint in either order:
  --order default       the training order; must reproduce the run's saved val_scores (check of this script)
  --order review-first  {"review": ..., "record": ...}; inner keys stay sorted as in training, nothing else changes
Writes runs/<run>/order_test/<order>__step-<step>.jsonl and prints MAP / WSS@95% at both CLEF TAR label levels
(abstract-level and content-level) next to the saved scores. Only val is scored; nothing is trained.
"""
import argparse, json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed" / "training"

ap = argparse.ArgumentParser()
ap.add_argument("--run", required=True)
ap.add_argument("--step", type=int, required=True)
ap.add_argument("--order", choices=["default", "review-first"], required=True)
ap.add_argument("--gpu", default="1", help="physical GPU index")
ap.add_argument("--eval-batch", type=int, default=64)
args = ap.parse_args()

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "src"))
import unsloth  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from transformers import TrainingArguments  # noqa: E402
from unsloth import FastDecisionModel, DecisionTrainer  # noqa: E402
from unsloth.models.decision import _load_clef_checkpoint  # noqa: E402
import unsloth._vendor.clef.joint_schema_model as jsm  # noqa: E402
from screening import metrics  # noqa: E402

if args.order == "review-first":
    _render = jsm.render

    def render(value):   # only the top-level state changes: review before record, everything inside as before
        if isinstance(value, dict) and set(value) == {"review", "record"}:
            return '{"review":' + _render(value["review"]) + ',"record":' + _render(value["record"]) + "}"
        return _render(value)
    jsm.render = render

RUN = ROOT / "runs" / args.run
cfg = json.loads((RUN / "run_config.json").read_text())
OUT = RUN / "order_test" / f"{args.order}__step-{args.step}.jsonl"
assert not OUT.exists(), f"{OUT} exists"
saved = pd.read_json(RUN / "val_scores" / f"step-{args.step:06d}.jsonl", lines=True)
rows = [json.loads(l) for l in open(DATA / "requests" / cfg["requests"] / "val.jsonl")]
meta = [json.loads(l) for l in open(DATA / "requests" / cfg["requests"] / "val.meta.jsonl")]
assert [(m["review_id"], m["record_id"]) for m in meta] == list(zip(saved.review_id, saved.record_id)), "val order differs"

model, tokenizer = FastDecisionModel.from_pretrained(model_name=cfg["model"], revision=cfg["revision"],
                                                     max_seq_length=cfg["max_seq_length"], dtype=torch.bfloat16,
                                                     load_in_4bit=False, random_state=cfg["seed"])
model = FastDecisionModel.get_peft_model(model, r=cfg["lora_r"], lora_alpha=cfg["lora_alpha"], lora_dropout=0.0,
                                         random_state=cfg["seed"])
_load_clef_checkpoint(model, RUN / "checkpoints" / f"checkpoint-{args.step}")
model.eval()
YES = 0 if getattr(model, "is_clef", False) else 1

items, report = FastDecisionModel.build_dataset(
    [{"state": r["state"], "questions": {n: {k: v for k, v in q.items() if k != "label"} for n, q in r["questions"].items()},
      "gold": {n: q["label"] for n, q in r["questions"].items()}} for r in rows], tokenizer, model)
assert report["skipped"] == 0 and report["truncated"] == 0, report
assert [it["row"] for it in items] == list(range(len(rows)))
first = tokenizer.decode(items[0]["input_ids"][:400])
print("state starts:", first[first.find('{"re'):][:60].replace("\n", " "), flush=True)

trainer = DecisionTrainer(model=model, tokenizer=tokenizer,
                          args=TrainingArguments(output_dir=str(RUN / "order_test" / "trainer"),
                                                 per_device_eval_batch_size=args.eval_batch, bf16=True, report_to="none"))
pred = trainer.predict(items).predictions
logits = pred[0] if isinstance(pred, tuple) else pred
p = torch.softmax(torch.tensor(np.asarray(logits)[:, :2], dtype=torch.float32), -1)[:, YES].numpy()
df = saved[["review_id", "record_id", "label_abstract", "label_final"]].assign(p=p)
OUT.parent.mkdir(parents=True, exist_ok=True)
df.to_json(OUT, orient="records", lines=True)


def summary(d):
    out = {}
    for level, name in (("abstract", "abs"), ("final", "content")):
        per = [m for _, g in d.groupby("review_id")
               if (m := metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int)))]
        mean = pd.DataFrame(per).mean() * 100
        out[f"MAP {name}"], out[f"WSS@95 {name}"] = round(mean["MAP"], 2), round(mean["WSS@95%"], 2)
    return out


diff = np.abs(df.p.to_numpy() - saved.p.to_numpy())
print(f"order={args.order}: {summary(df)}")
print(f"saved:          {summary(saved)}")
print(f"|p - saved p|: mean {diff.mean():.4f}, max {diff.max():.4f}; "
      f"Spearman {pd.Series(p).rank().corr(saved.p.rank()):.4f}")
