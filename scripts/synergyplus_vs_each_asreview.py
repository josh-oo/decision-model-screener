"""PicoJev vs each of the three published ASReview configurations on the 23 SYNERGY+ test reviews, MAP and WSS@95%.

User, 2026-12-21: drop the per-review "best of three" of Table tab:synergy (an oracle of ours, not reported by
van der Kuil et al. 2026, whose Table 5 gives each configuration separately) and compare with all three
configurations (ELAS-u4 TF-IDF, ELAS-h3 mxbai, ELAS-l2 e5). Only the comparison changes; values, records and test
procedure are those of FINDINGS 58, 78 and 80: paired bootstrap 95% CI over the reviews, randomization p, Holm over
the 18 tests of each variant (3 sizes x 3 configurations x 2 metrics).

Input: results/leakage_search_synergy/title/synergy_per_review.csv (scripts/leakage_search_synergy.py; variant "all"
= every record, "clean" = without the training records of the final models).

  .venv/bin/python scripts/synergyplus_vs_each_asreview.py   -> results/synergy_test/asreview_each_tests.csv
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import holm, randomization_p  # noqa: E402

sp = pd.read_csv(ROOT / "results/leakage_search_synergy/title/synergy_per_review.csv")


def frame(system, variant, metric):
    f = sp[(sp.system == system) & (sp.variant == variant)]
    return pd.DataFrame({"level": "final", "metric": metric, "review_id": f.review, "value": f[metric]})


rows = []
for v in ("all", "clean"):
    for metric in ("MAP", "WSS"):
        for theirs in ("ASReview TF-IDF", "ASReview mxbai", "ASReview e5"):
            b = frame(theirs, v, metric)
            for ours in ("PicoJev-0.8B", "PicoJev-4B", "PicoJev-9B"):
                a = frame(ours, v, metric)
                d = a.set_index("review_id").value - b.set_index("review_id").value
                p = paired(a, b).reset_index().iloc[0]
                rows.append(dict(variant=v, metric=metric, theirs=theirs, ours=ours, A=p.A, B=p.B, diff=p["A-B"],
                                 ci_low=p["CI low"], ci_high=p["CI high"], better=p["A>B"],
                                 p=randomization_p(d.values)))
t = pd.DataFrame(rows)
t["p_holm"] = t.groupby("variant").p.transform(lambda p: holm(p)).round(4)
out = ROOT / "results/synergy_test/asreview_each_tests.csv"
t.to_csv(out, index=False)
print(t.to_string(index=False))
