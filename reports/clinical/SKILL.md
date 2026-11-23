---
name: clinical-report
description: Write or update the screening report for our medical colleague (a clinician, not an ML researcher) — sensitivity/specificity-first summary of the decision-model results, as Markdown plus a PDF with embedded figures, in reports/clinical/.
---

# Clinical report for the medical colleague

Use this whenever the report in `reports/clinical/` is regenerated or a new version is written for the medical
colleague. The rules below come from the user's feedback on the first version (Nov 2026). Follow them; do not
re-add things listed under "Leave out".

## Files

| File | Role |
|---|---|
| `scripts/clinical_report.py` | Computes every number and both figures from cached val score files. No API calls, no GPU. Writes CSVs and PNGs here. |
| `reports/clinical/REPORT.md` | The report. Numbers are copied from the CSVs, never typed from memory. |
| `reports/clinical/md2pdf.py` | Builds `REPORT.pdf` (markdown + weasyprint, A4, figures kept with captions). |
| `reports/clinical/REPORT.pdf` | What the colleague gets. Always rebuild after editing `REPORT.md`. |
| `sens_spec_per_level_val.csv` | Main sensitivity/specificity table (per level, per target). |
| `per_review_9b_per_level_val.csv` | Per-review table for the large model. |
| `auc_val.csv`, `ranking_metrics_val.csv`, `sens_spec_p05_val.csv` | Big metrics table and the p ≥ 0.5 example. |
| `sens_spec_loo_val.csv`, `per_review_9b_val.csv` | Old shared-cut-off numbers. Not used by the report any more. |

## Steps

1. Update the score-file paths in `MODELS` in `scripts/clinical_report.py` if the models changed. Only frozen
   models touch test reviews (AGENTS.md); the report so far uses the 17 CLEF TAR 2019 Intervention val reviews.
2. Run `.venv/bin/python scripts/clinical_report.py`.
3. Update `REPORT.md` from the CSVs (structure below). Round half-up.
4. Build the PDF. weasyprint is not in `.venv`; use a separate venv (e.g. in the scratchpad):
   `python -m venv <dir>/pdfenv && <dir>/pdfenv/bin/pip install markdown weasyprint pypdf`, then
   `<dir>/pdfenv/bin/python -I reports/clinical/md2pdf.py reports/clinical/REPORT.md reports/clinical/REPORT.pdf`.
5. Render the PDF pages to images and look at them: figures with their captions, table headings with their
   tables, no table wider than the page, all links clickable.
6. Copy the final PDF to a dated file: `cp REPORT.pdf REPORT_<YYYY-MM-DD>.pdf` (add `_v2` etc. for a second
   version on the same day). Never overwrite an older dated report.
7. Git: `reports/clinical/.gitignore` tracks only `SKILL.md`, `md2pdf.py` and the dated `REPORT_*.pdf` files.
   The working files (`REPORT.md`, `REPORT.pdf`, CSVs, PNGs) stay local and untracked — do not force-add them.
   Commit only if the user asks.

## Audience and language

- A clinician. Lead with **sensitivity and specificity**, plus "records to read" (share of records flagged for a
  human). Everything else is secondary.
- Plain language, short sentences. Explain each term once where it is first used. No glossary/term table.
- Say "open-source language models" or "small language models" — never "open AI models" (we do not use OpenAI).
- Jev is a commercial model; do not claim what it is based on.
- Model names: "Ours, small (0.8B)", "Ours, large (9B)", "Jev (commercial API)", "Keyword ranking (BM25)".

## The two levels — never mix them

- Describe both at the start of the report:
  - **Abstract level**: what human screeners included after reading the title and abstract.
  - **Content level**: the studies finally included in the review after full-text reading.
- Every number belongs to exactly one level. Each level gets its **own cut-off**, set on that level's includes;
  its sensitivity *and* specificity are computed at that level. Never report content-level sensitivity at an
  abstract-level cut-off, and never one specificity for both levels.
- Tables with both levels: separate column groups or separate tables per level ("Abstract level (17 reviews)",
  "Content level (16 reviews)" — one val review has no final includes).

## How the cut-off is set (explain it in the report)

- Leave-one-review-out: for each review, take the other 16, find the highest probability cut-off that still
  keeps the target share (95%) of their includes, and apply it to the held-out review. Give the range of
  cut-offs per model and level.
- Say plainly why the result lands at 92–94% rather than 95%: a cut-off learned on other reviews does not
  transfer perfectly, and misses concentrate in single reviews.
- Also show a threshold-free view (Figure 1: sensitivity vs specificity over all cut-offs, one panel per level,
  AUC in the legend).

## Report structure

1. **In short** — headline sensitivity / specificity / records to read per level for the best model, the
   comparison with Jev and BM25, and one line that it does not yet replace a human screener.
2. **Two reference standards** — the level definitions above.
3. **How the threshold was set.**
4. **Data and models** — with links to the data repos and papers (CLEF TAR 2019 repo + overview paper, CLEF TAR
   2018 repo + overview paper, SYNERGY, Cochrane Library, Jev docs). Links as Markdown links.
5. **1. Main result** — Figure 1, a compact table (model × level: sensitivity / specificity / to read), and the
   number of missed includes per level.
6. **2. All metrics** — one big table per level: AUC, MAP, R@1/5/10/20/50%, WSS@95%, WSS@100%, TNR@95%,
   Sensitivity, Specificity. Define each metric briefly above the tables. "More data doesn't hurt."
7. **3. Choosing a different target sensitivity** — one table per level (targets 90/95/97/99%), plus the fixed
   p ≥ 0.5 example (the same cut-off at both levels, so it is fine there).
8. **4. Results vary between reviews** — Figure 2 and a per-review table: review title, DOI link, records,
   includes, **sensitivity and specificity per level**. Bullets on where the misses are.
9. **5. Interpretation: abstract level vs content level** — *after* the results. Include the user's own
   explanations for the better content-level results:
   1. Human title/abstract decisions are inconsistent; final decisions are more standardized and easier to learn.
   2. The models may have been pretrained on Cochrane reviews; unknown, since Qwen's (and Jev's) training data
      are not public.
   (3. Our training labels are final decisions — but Jev shows the same gap.)
10. **6. Time and cost** — comparable units only: the same two cases for every model (10,000 records; all of
    PubMed, 41.5M records), each with time *and* cost in dollars. Never mix units like "$2 vs 250 records/s".
    State the GPU price assumption and that 9B speed is an upper bound if not measured with vLLM serving.
11. **Caveats** — val only, one seed per model, 9B start checkpoint chosen on val (slightly optimistic), which
    labels each number uses.

## Figures

- matplotlib PNGs, dpi 160, `bbox_inches="tight"`; check visually for overlapping titles, legends and labels.
- Fixed colours: 9B blue `#2a78d6`, 0.8B aqua `#1baf7a`, Jev orange `#eb6834`, BM25 gray `#8a8984`.
- Per-review figures label reviews by DOI (`doi.org/10.1002/14651858.CDxxxxxx (n=…)`), not by review name.
- Each figure has an italic caption starting with "*Figure N.*" directly below the image (md2pdf keeps them
  together).

## Tables in the PDF

- Links inside tables must be short (e.g. `[CD012345](https://doi.org/...)`); long wrapped link text is not
  clickable in some PDF viewers.
- Use `####` headings as table labels (they stay with the table), not bold paragraphs.
- Keep tables within page width: short headers ("Sens.", "Spec."), split wide tables per level.

## Leave out (the user removed these)

- A "Questions for you" section.
- A term/definition table.
- Tables with confidence intervals and missed counts side by side (hard to read).
- A separate abstract-vs-content comparison table (the big tables already hold the data).
- The Jev input comparison ("What the model is told matters as much as the model").
- "What this means per 10,000 records" / natural-frequency figures.
- "Other findings" about the models reading the criteria and about screening all of PubMed.
