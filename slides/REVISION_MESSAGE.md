Please revise the deck. Some numbers in the earlier brief were wrong or no longer apply. The updated brief
(SUMMARY_FOR_SLIDES.md) and CSV files replace the old ones; re-read them and use only them. Fix every slide, chart,
table and speaker note affected by the points below, then list what you changed.

1. **Only single-model scores.** Remove the "Qwen3.5-0.8B 3-seed / 3-model ensemble" everywhere: the MAP rows
   (55 / 50), the PubMed row (~10 days, ~$500) and any mention that averaging several models helps.

2. **The 0.8B numbers have changed.** They were averages over 3 training runs and checkpoints; now they come from
   one single model (distilled 0.8B, training run seed 1, last checkpoint). New values, validation reviews:

   | Qwen3.5-0.8B | Old | New |
   |---|---|---|
   | MAP abstract-level, distilled | 49 (40–59) | **54 (44–64)** |
   | MAP finally included, distilled | 45 (35–55) | **50 (38–62)** |
   | MAP abstract-level / final, fine-tuned without distillation | 47 / 43 | **53 / 50** |
   | WSS@95% abstract-level / final, distilled | 72 / 77 | **72 / 78** |
   | Sensitivity abs / final at 95% target (threshold fixed in advance) | 94% / 96% | **94% / 96%** (unchanged) |
   | Specificity at 95% target | 70% (64–83) | **72% (66–84)** |
   | Records to read at 95% target | 31% | **29%** |
   | Per 10,000 records: irrelevant removed / still to read / total to read | 6,905 / 2,945 / 3,086 | **7,132 / 2,719 / 2,859** |
   | Per 10,000 records: finally included studies missed | 3.6 | **4.0** |

3. **Statements that are now wrong. Remove or replace them:**
   - "0.8B is about 6–14 MAP behind Jev" → the single 0.8B model is **1 MAP behind Jev at abstract level (CI −10 to
     +9) and 10 MAP behind for finally included studies (CI −20 to +2)**.
   - "Distillation and averaging 3 models close part of the gap" → drop it. With single models the distilled and the
     non-distilled 0.8B are about equal (54 vs 53 MAP).
   - "Own model on own GPU is ~10–100× cheaper than the API" → "the 0.8B model is ~12× cheaper than the Jev API on
     a cloud GPU, >100× on an own GPU (electricity only)".
   - In-sample operating point (old table): 0.8B distilled threshold 0.37 → **0.28**, specificity pooled 70% →
     **71%**, records flagged 31% → **30%**.

4. **New: 95% confidence intervals for all MAP values** (file `map_ci.csv`; percentile bootstrap over reviews,
   5,000 resamples). Put the CI next to every MAP number shown, e.g. "60 (50–71)":

   Validation reviews (17 abstract-level / 16 final), all single models:

   | Model | MAP abstract-level | MAP finally included |
   |---|---|---|
   | Random order | 7 (4–10) | 5 (2–8) |
   | BM25 | 16 (9–24) | 17 (8–28) |
   | Laya fine-tuned | 24 (16–33) | 25 (16–35) |
   | Qwen3.5-0.8B fine-tuned | 53 (42–64) | 50 (39–62) |
   | Qwen3.5-0.8B distilled | 54 (44–64) | 50 (38–62) |
   | Qwen3.5-4B fine-tuned | 60 (50–71) | 60 (47–72) |
   | Jev zero-shot | 55 (44–66) | 60 (46–72) |

   Test reviews (20 abstract-level / 18 final):

   | Model | MAP abstract-level | MAP finally included |
   |---|---|---|
   | BM25 | 22 (14–32) | 17 (9–27) |
   | Fine-tuned BioBERT (LGAR paper) | 46 (no CI) | – |
   | LGAR (LGAR paper) | 57 (no CI) | – |
   | Jev, LGAR input | 58 (48–67) | 61 (49–71) |
   | Jev, review abstract input | 61 (51–71) | 71 (58–82) |

   Paired differences (use these for "better / worse" claims):

   | Comparison | ΔMAP abstract-level | ΔMAP finally included |
   |---|---|---|
   | 4B − Jev (val) | +5 (+0.1 to +11), better on 11 of 17 reviews | 0 (−8 to +9) |
   | 0.8B distilled − Jev (val) | −1 (−10 to +9) | −10 (−20 to +2) |
   | Jev review abstract − Jev LGAR input (test) | +3 (−1 to +8) | +10 (+5 to +16), better on 15 of 18 |

   The sensitivity / specificity CIs in the brief (slides 3 and 4) are unchanged except the 0.8B specificity (point 2). Speaker note: CIs are wide (±10) because reviews differ in difficulty; models are compared with
   the paired differences (e.g. 4B vs Jev +5 MAP abstract-level, CI +0.1 to +10.7), not by whether CIs overlap. LGAR
   and BioBERT have no CI (no per-review values published).

5. **Speaker note for the 0.8B model:** "One single trained model (run seed 1, last checkpoint, fixed in advance).
   Training runs of the 0.8B differ by about ±4 MAP; this run is one of the better ones (54 vs 49 averaged over
   3 runs)."

Unchanged: all Jev numbers (validation and test), the 4B model, BM25, LGAR, the PubMed times and costs for 0.8B /
4B / Jev, and the off-topic specificity of the 4B model (99.6%, ~170,000 records per PubMed pass).
