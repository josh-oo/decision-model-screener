"""Data and figures for the register check report, from the outputs of scripts/gepa_pubmed_search.py
(results/gepa_pubmed/summary.json, possible_misses.csv) and the PubMed embedding files (publication years).

  .venv/bin/python reports/register_check/make_figures.py
Writes possible_misses.json / .csv, fig_funnel.png and fig_recall.png next to this script.
"""
import csv, glob, json, shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
s = json.loads((ROOT / "results/gepa_pubmed/summary.json").read_text())
scr, dq = s["screened"], s["dense_query"]["study_recall_at_k"]
mo = scr["model_order_study_recall_at_k"]

# possible misses with publication year, sorted by P
miss = list(csv.DictReader(open(ROOT / "results/gepa_pubmed/possible_misses.csv")))
want = np.array([int(r["pmid"]) for r in miss])
year = {}
for f in sorted(glob.glob(str(ROOT / "data/processed/pubmed_medcpt/pubmed26n*.npz"))):
    z = np.load(f)
    m = np.isin(z["pmid"], want)
    year.update({int(p): int(y) for p, y in zip(z["pmid"][m], z["pubyear"][m])})
rows = sorted(({"pmid": r["pmid"], "p": float(r["p"]), "year": year.get(int(r["pmid"])), "trial": r["trial_words"] == "1",
                "title": r["title"]} for r in miss), key=lambda r: -r["p"])
with open(HERE / "possible_misses.json", "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n")
# closest Meerkat report per record (same publication year +-1, shared content words of the title), so a checker
# can confirm or reject each candidate without searching Meerkat; nothing is dropped on this basis
import collections, re, sqlite3
STOP = set("with from that this were have been their among versus compared before after during between into using "
           "than which study trial trials patients patient effect effects treatment randomized randomised controlled "
           "clinical".split())


def words(t):
    t = re.sub(r"[^a-z0-9]+", " ", str(t or "").lower())
    t = re.sub(r"is(e|ed|ing|ation)\b", r"iz\1", t)                  # British -> American spelling
    return {w for w in t.split() if len(w) > 3 and w not in STOP}


db = sqlite3.connect(f"file:{ROOT / 'external/dspy/meerkat.db'}?mode=ro", uri=True)
study_of = {}
for sid, rid in db.execute("select CRGStudyID, CRGReportID from tblStudyReport"):
    study_of.setdefault(rid, []).append(str(sid))
reg = []
for rid, t, ot, y in db.execute("select CRGReportID, Title, OriginalTitle, Year from tblReport"):
    yy = int(str(y)[:4]) if str(y or "")[:4].isdigit() else None
    for tt in (t, ot):
        if tt:
            reg.append((rid, yy, words(tt), " ".join(tt.split())))
inv = collections.defaultdict(list)
for i, (_, _, w, _) in enumerate(reg):
    for x in w:
        inv[x].append(i)


def closest(r):
    w, cand = words(r["title"]), collections.Counter()
    for x in w:
        if len(inv[x]) < 3000:
            for i in inv[x]:
                cand[i] += 1
    best = (0.0, None)
    for i, _ in cand.most_common(50):
        _, yy, rw, _ = reg[i]
        if yy and r["year"] and abs(yy - r["year"]) > 1:
            continue
        sc = len(w & rw) / max(1, min(len(w), len(rw)))
        if min(len(w), len(rw)) >= 4 and sc > best[0]:
            best = (sc, i)
    return best


with open(HERE / "possible_misses.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pmid", "pubmed_link", "year", "p_include", "mentions_trial", "title",
                "closest_meerkat_similarity", "closest_meerkat_study_id", "closest_meerkat_report_title"])
    for r in rows:
        sc, i = closest(r)
        r["meerkat_similarity"] = round(sc, 2)
        w.writerow([r["pmid"], f"https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/", r["year"], round(r["p"], 3),
                    int(r["trial"]), r["title"], round(sc, 2),
                    ";".join(study_of.get(reg[i][0], [])) if i is not None else "",
                    reg[i][3] if i is not None else ""])
with open(HERE / "possible_misses.json", "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n")

BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#1d2733", "#5b6675", "#e3e8ee"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK})
ABBR = {1e3: "1k", 1e4: "10k", 1e5: "100k", 1e6: "1M", 1e7: "10M", 1e8: "100M", 1e9: "1B"}

# Figure 1: PRISMA-style flow of records, with the Meerkat studies covered at each step
from matplotlib.patches import FancyBboxPatch

LIGHT, TEAL, TEAL_BG = "#e8f1fb", "#14805c", "#e6f4ee"
kept, n = scr["kept_p>=0.5"], scr["n"]
n_miss = len(rows)
fig, ax = plt.subplots(figsize=(7.4, 5.3))
ax.set_xlim(-2, 100)
ax.set_ylim(0, 100)
ax.axis("off")


def box(x, y, w, h, text, edge=BLUE, face=LIGHT, bold_first=True, size=8.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=face, ec=edge, lw=1.1))
    lines = text.split("\n")
    ax.text(x + w / 2, y + h / 2, "\n".join(lines), ha="center", va="center", fontsize=size, color=INK,
            linespacing=1.35, fontweight="normal")


def arrow(x0, y0, x1, y1, color=MUTED):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.1, shrinkA=0, shrinkB=0))


# main column (records): boxes narrow from step to step (not to scale), each with its share of the step before
total = s["dense_query"]["n_valid"]
ax.text(3, 98, "PubMed records", fontsize=9.5, fontweight="bold", color=INK, va="top")
ax.text(66, 98, "Meerkat studies covered", fontsize=9.5, fontweight="bold", color=TEAL, va="top")
box(3, 81, 50, 12, f"All PubMed records entered\nup to 13 January 2025\n{total:,}")
arrow(28, 81, 28, 68)
ax.text(29.5, 74.5, "Step 1 – retrieval: ranked by similarity\nto the query sentence; the most similar\nrecords go to screening",
        fontsize=7.4, color=MUTED, va="center")
box(13, 56, 30, 12, f"Records screened\n{n:,}\n({100 * n / total:.1f}% of PubMed)")
arrow(28, 56, 28, 43)
ax.text(29.5, 49.5, "Step 2 – screening by the AI model:\nkept if P(include) ≥ 0.5", fontsize=7.4,
        color=MUTED, va="center")
box(18, 31, 20, 12, f"Records kept\n{kept:,}\n({100 * kept / n:.0f}% of screened)")
arrow(13, 62, 10.5, 62)
box(-1.5, 57.5, 11.5, 9, f"Not kept\n{n - kept:,}", size=7.2, face="#f3f4f6", edge=MUTED)
# split of the kept records
arrow(23, 31, 16, 22)
arrow(33, 31, 40, 22)
box(4, 6, 24, 16, f"Already in\nMeerkat\n{kept - n_miss:,}", face=TEAL_BG, edge=TEAL)
box(30, 6, 24, 16, f"Not linked\nto Meerkat\n(possible misses)\n{n_miss:,}", face="#fdf0e9", edge=ORANGE)
ax.text(3, 1, "Box sizes are not to scale.", fontsize=7, color=MUTED)

# Meerkat column
fs, tot = s["findable_studies"], s["studies"]
box(66, 81, 31, 12, f"{fs:,} of {tot:,} Meerkat\nstudies have a report\nin PubMed (= 100%)", face=TEAL_BG, edge=TEAL, size=7.8)
box(66, 56, 31, 12, f"{scr['studies_in_candidates']:,} studies\n({scr['study_recall_in_candidates']:.0f}%)",
    face=TEAL_BG, edge=TEAL)
box(66, 31, 31, 12, f"{scr['studies_kept']:,} studies\n({scr['study_recall_kept']:.0f}%)", face=TEAL_BG, edge=TEAL)
for x0, y in ((53, 87), (43, 62), (38, 37)):
    ax.plot([x0, 66], [y, y], color=TEAL, lw=0.8, ls=(0, (2, 2)))
fig.savefig(HERE / "fig_flow.png", dpi=160, bbox_inches="tight")
plt.close(fig)

for old in ("fig_funnel.png", "fig_recall.png", "fig_reading.png"):
    (HERE / old).unlink(missing_ok=True)
print(f"{len(rows)} possible misses; figures written to {HERE}")
