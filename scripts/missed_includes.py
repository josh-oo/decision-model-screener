"""Where do the abstract-level val includes end up in the ranking? (FINDINGS entry 19)

  python scripts/missed_includes.py

Reads only saved val scores (runs/<run>/val_scores/step-<step>.jsonl): 4B at step 844, the 1-epoch Cochrane run at
step 2344 and labels only at step 844 (3 seeds each for the 0.8B runs). Splits the abstract-level includes into those
that are also final includes and those excluded after full text, and prints their rank positions, the includes beyond
the 95%-recall cut, and per review the share of records to screen for 95% abstract-level recall. No GPU, no API calls.
"""
import glob, numpy as np, pandas as pd
pd.set_option("display.width", 250)
P = "runs/Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1"
SETS = {"4B (step 844)": ["runs/Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/val_scores/step-000844.jsonl"],
        "Cochrane 1ep (2344)": sorted(glob.glob(P + "__plus-cochrane-train_neg1__steps2344__warmup60__seed*/val_scores/step-002344.jsonl")),
        "Labels only (844)": sorted(glob.glob(P + "__steps844__sched4220__warmup60__seed*/val_scores/step-000844.jsonl"))}

def ranks(d):
    d = d.copy()
    # fraction of the review's records ranked at or above this one (0 = top, 1 = bottom)
    d["pos"] = d.groupby("review_id")["p"].rank(ascending=False, method="average") / d.groupby("review_id")["p"].transform("size")
    return d

out, per_rev, tails = [], [], []
for name, files in SETS.items():
    for i, f in enumerate(files):
        d = ranks(pd.read_json(f, lines=True))
        inc = d[d.label_abstract == 1].copy()
        inc["kind"] = np.where(inc.label_final == 1, "abs+final include", "abs include, final exclude")
        # the 'missed' includes: the lowest-ranked ones beyond the 95%-recall cut, per review
        inc["r"] = inc.groupby("review_id")["pos"].rank(method="first")
        inc["n"] = inc.groupby("review_id")["pos"].transform("size")
        inc["is_tail"] = inc.r > np.ceil(0.95 * inc.n)
        for k, g in inc.groupby("kind"):
            out.append(dict(run=name, seed=i, kind=k, n=len(g), median_pos=g.pos.median() * 100,
                            mean_pos=g.pos.mean() * 100, in_bottom_half=(g.pos > 0.5).mean() * 100))
        t = inc[inc.is_tail]
        tails.append(dict(run=name, seed=i, tail_n=len(t), tail_final_excl=(t.label_final == 0).sum(),
                          tail_pos=t.pos.mean() * 100))
        for r, g in inc.groupby("review_id"):
            cut = g.pos.sort_values().iloc[int(np.ceil(0.95 * len(g))) - 1]   # position needed for 95% recall
            per_rev.append(dict(run=name, seed=i, review=r, n_inc=len(g), n_abs_only=(g.label_final == 0).sum(),
                                cut=cut * 100))
o = pd.DataFrame(out).groupby(["run", "kind"]).agg(n=("n", "mean"), median_pos=("median_pos", "mean"),
                                                   mean_pos=("mean_pos", "mean"), bottom_half=("in_bottom_half", "mean")).round(1)
print("Position of abstract-level includes in the ranking (% of the review's records above it; mean over seeds)")
print(o)
print("\nIncludes beyond the 95%-recall cut (the ones that set WSS@95 abs), summed over reviews, mean over seeds")
print(pd.DataFrame(tails).groupby("run")[["tail_n", "tail_final_excl", "tail_pos"]].mean().round(1))
pr = pd.DataFrame(per_rev).groupby(["run", "review"]).agg(n_inc=("n_inc", "first"), n_abs_only=("n_abs_only", "first"), cut=("cut", "mean")).reset_index()
w = pr.pivot(index=["review", "n_inc", "n_abs_only"], columns="run", values="cut").round(1)
w["Coch - 4B"] = (w["Cochrane 1ep (2344)"] - w["4B (step 844)"]).round(1)
print("\nPer review: share of records to screen to reach 95% abstract-level recall (lower is better)")
print(w.sort_values("Coch - 4B", ascending=False).to_string())

print("\nMedian P(include) per group (all seeds pooled)")
for name, files in SETS.items():
    d = pd.concat(pd.read_json(f, lines=True) for f in files)
    a, b, c = d[(d.label_abstract == 1) & (d.label_final == 0)], d[d.label_final == 1], d[d.label_abstract == 0]
    print(f"{name}: abs include, final exclude {a.p.median():.2f} | final include {b.p.median():.2f} | "
          f"exclude {c.p.median():.3f} | abs include, final exclude with P < 0.1: {(a.p < 0.1).mean() * 100:.0f}%")
