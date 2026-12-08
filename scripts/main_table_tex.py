r"""LaTeX rows of the paper's main table (tab:main): all 31 test reviews and per review type, abstract and content level,
MAP / WSS@95% / TNR@95%, records per second. Bold = best value of the column within its level (ties all bold).
Markers, fine-tuned rows, every column (results/test_all/markers.csv: paired randomization test over the reviews of
the column group, Holm over the 90 comparisons of the fine-tuned models with the five baselines in that group; until
2026-12-08 Jev and LGAR only, 36 comparisons, same markers): \sigup = significantly better than every baseline,
\sigdown = significantly worse than at least one of them (p Holm < 0.05). The macros are defined in acl_latex.tex.
From results/test_all/{summary.csv,by_type.csv,markers.csv} and the speeds printed by scripts/test_all_report.py (run it first).

  .venv/bin/python scripts/main_table_tex.py   -> results/test_all/main_table_rows.tex (paste into paper/latex/sections/results.tex)
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "results/test_all"
summ = pd.read_csv(D / "summary.csv", header=[0, 1], index_col=0)
by = pd.read_csv(D / "by_type.csv", header=[0, 1, 2], index_col=0)
mk = pd.read_csv(D / "markers.csv")
ALPHA = 0.05
N_REV = {"test": 20, "test_other": 11}
sp = json.loads((ROOT / "results/base/speed.json").read_text())
speed = {k: round(sum(sp[s][k] * n for s, n in N_REV.items()) / 31) for k in sp["test"]}   # review-weighted, as Figure 1

GROUPS = [("PicoJev (fine-tuned)", [("0.8B", "fine-tuned 0.8B"), ("4B", "fine-tuned 4B"), ("9B", "fine-tuned 9B")]),
          ("OneJev (untrained)", [("0.8B", "untrained 0.8B"), ("4B", "untrained 4B"), ("9B", "untrained 9B")]),
          ("Baselines", [("Jev", "Jev (API)"), ("LGAR", "LGAR (API)"), ("monoT5-3B", "monoT5-3B"), ("MedCPT", "MedCPT bi-encoder"), ("BM25", "BM25")])]
TYPES = ["Intervention", "DTA", "qualitative", "prognosis"]
METRICS = ["MAP", "WSS@95%", "TNR@95%"]
SPEED_KEY = {"fine-tuned 0.8B": "fine-tuned 0.8B", "fine-tuned 0.8B + review title": "fine-tuned 0.8B + review title", "fine-tuned 4B": "fine-tuned 4B", "fine-tuned 9B": "fine-tuned 9B",
             "untrained 0.8B": "base 0.8B", "untrained 4B": "base 4B", "untrained 9B": "base 9B"}


def marker(level, system, metric, group):
    """\\sigup / \\sigdown / '' for a fine-tuned system's cell against the five baselines."""
    if system not in ("fine-tuned 0.8B", "fine-tuned 4B", "fine-tuned 9B"):   # the 90 tests per group; the title row
        return ""                                                             # (input ablation, 2026-12-03) has none
    r = mk[(mk.group == group) & (mk.level == level) & (mk.metric == metric) & (mk.system == system)]
    assert len(r) == 5, (group, level, system, metric)
    sig = r["p Holm"] < ALPHA
    if (sig & (r["A-B"] < 0)).any():
        return "\\sigdown"
    if (sig & (r["A-B"] > 0)).all():
        return "\\sigup"
    return ""


def values(level, system):
    v = [summ.loc[system, (level, m)] for m in METRICS]
    for t in TYPES:
        v += [by.loc[system, (level, m, t)] for m in METRICS]
    return [round(float(x), 1) for x in v]


out = []
for level, title in (("abstract", "Abstract level"), ("content", "Content level")):
    rows = {sysname: values(level, sysname) for _, members in GROUPS for _, sysname in members}
    best = [max(r[i] for r in rows.values()) for i in range(15)]
    if out:
        out.append("    \\midrule\\midrule")
    out += [f"    \\multicolumn{{17}}{{c}}{{\\emph{{{title}}}}} \\\\", "    \\midrule"]
    for gi, (group, members) in enumerate(GROUPS):
        if gi:
            out.append("    \\midrule")
        out.append(f"    \\multicolumn{{17}}{{l}}{{\\emph{{{group}}}}} \\\\")
        for label, sysname in members:
            cells = [f"\\textbf{{{x:.1f}}}" if x == best[i] else f"{x:.1f}" for i, x in enumerate(rows[sysname])]
            cells = [c + marker(level, sysname, METRICS[i % 3], (["All"] + TYPES)[i // 3]) for i, c in enumerate(cells)]
            rps = str(speed[SPEED_KEY[sysname]]) if sysname in SPEED_KEY else "--"
            out.append(f"    {label} & " + " & ".join(cells) + f" & {rps} \\\\")
(D / "main_table_rows.tex").write_text("\n".join(out) + "\n")
print("\n".join(out))
