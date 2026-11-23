# Brief for a short PowerPoint: AI models for systematic-review screening

Please build a short PowerPoint deck (about 10 slides) from this brief and the CSV files next to it.

**Audience: clinicians / doctors** who know systematic reviews and diagnostic-test language. Present results
mainly as **sensitivity and specificity**, plus **natural frequencies** ("of 10,000 records …"). Ranking metrics
(MAP, WSS) go to one backup slide only. Keep slides sparse: one message per slide, one chart or one small table,
whole-number percentages, 95% CIs where given. Caveats go in speaker notes or a footnote line.

## 1. Context slide

- Task: **title/abstract screening for systematic reviews of interventional studies.** The model reads the review's
  eligibility criteria and one record (title + abstract) and returns a probability that the record should be included.
- Think of it as a **diagnostic test** for "this record should be included":
  - *Sensitivity* = share of truly relevant records the model keeps (missed records = false negatives).
  - *Specificity* = share of irrelevant records the model removes (the reading work saved).
  - A **threshold** on the probability trades one against the other.
- Two reference standards (CLEF TAR 2019 data, Cochrane reviews):
  - **Abstract-level**: records the Cochrane authors kept after title/abstract screening.
  - **Final** (content-level): studies **finally included in the review** after full-text reading. This is what
    matters most clinically: a miss here is a missing study in the meta-analysis.
- Models:
  - **Jev** (`typesafe/jev-1.14`, commercial API), **zero-shot**: no training on any review labels.
  - Our **fine-tuned open models** Qwen3.5-0.8B and Qwen3.5-4B (can run on our own GPU), trained on 92 non-Cochrane
    reviews (SYNERGY+ dataset).
  - Reference: BM25 keyword ranking (classic search-engine relevance); LGAR, a published LLM-based ranking method.

## 2. How the threshold was set (one simple diagram or a text box)

- One threshold per model, the **same for every review**, aiming at **95% sensitivity** (abstract-level).
- The threshold is set on the other reviews and then applied to a new review it has not seen (leave-one-review-out).
  So the numbers show what you get on a **new review with a threshold fixed in advance**, not a best-case cut-off.
- 95% CIs: bootstrap over reviews.

## 3. Headline slide: Jev on the 20 Cochrane test reviews

Data: `sens_spec_loo.csv` (dataset = test, target 95), `natural_frequencies.csv`. 20 reviews, 41,996 records,
937 abstract-level includes, 510 finally included studies.

| | Sensitivity, abstract-level | Sensitivity, finally included studies | Specificity | Records to read |
|---|---|---|---|---|
| **Jev, review abstract as input (best)** | **94%** (89–98) | **98%** (95–99.6); 9 of 510 missed | **82%** (68–90) | **20%** |
| Jev, LGAR criteria as input | 96% (93–100) | 95% (92–100); 25 of 510 missed | 61% (47–70) | 41% |
| BM25 keyword ranking | 93% | 95% | 5% | 95% |

Natural frequencies for the best configuration (per 10,000 retrieved records, test-set prevalence 2.2%):

- 223 records relevant at abstract level → **210 kept, 13 missed**
- 121 finally included studies → **119 kept, 2 missed**
- 9,777 irrelevant → **8,037 removed automatically**, 1,740 still to read
- **About 1,950 of 10,000 records still need human reading (about 1 in 5).**

Suggested visual: an icon array or a stacked bar of 10,000 records (found / missed / removed / still to read).

Messages:
- At a threshold fixed in advance, **98% of the studies that end up in the review are kept** while **82% of
  irrelevant records are removed**.
- **What the model is told matters**: the review's own short abstract (written before screening; results and
  conclusions removed) gives much higher specificity than the structured LGAR criteria (82% vs 61%) at similar
  sensitivity.

Speaker notes: the per-review results are in `sens_spec_per_review.csv`. Sensitivity for finally included studies is
100% in 14 of 18 reviews; most misses are in CD011977 (5 of 37, a criterion about 12-month visual-acuity outcomes
that an abstract often cannot show). Specificity varies a lot between reviews (28% to 98%); it is lowest in
CD012069, which also has the most includes (320).

## 4. Slide: our own models vs Jev (sensitivity / specificity)

Data: `sens_spec_loo.csv` (dataset = val, target 95). Setting: **17 other Cochrane reviews (validation set)**,
27,870 records, 416 abstract-level includes, 269 finally included studies. Same input (review's full-text criteria +
record) for every model. The fine-tuned models have **not yet been run on the 20 test reviews**, so this comparison
uses a different set of reviews than slide 3. Do not put the two in one chart.

| Model | Sensitivity, abstract-level | Sensitivity, finally included | Specificity | Records to read |
|---|---|---|---|---|
| Qwen3.5-0.8B (ours, small) | 94% (91–99) | 96% (94–100) | 72% (66–84) | 29% |
| Qwen3.5-4B (ours) | 94% (88–99) | 96% (92–100) | 68% (54–89) | 33% |
| Jev (zero-shot) | 92% (84–99) | 97% (94–100) | 65% (51–87) | 36% |
| BM25 keyword ranking | 95% (88–99) | 96% (93–99) | 26% (12–53) | 75% |

Messages:
- **Our own open models are as good as the commercial model** at the same target sensitivity: overlapping CIs,
  about 2 in 3 irrelevant records removed, 96–97% of finally included studies kept.
- All three are far better than keyword ranking (specificity 65–70% vs 26%).
- Specificity is lower than on slide 3 mainly because this input uses the long full-text criteria (slide 3 shows
  that the short review abstract works better) and because one very large review (CD008170, 12,320 records)
  dominates. Retraining our models with the review-abstract input is the obvious next step.

Speaker notes: every row is one single model. 0.8B = the distilled model, training run seed 1, last checkpoint
(step 844), fixed in advance. Training runs of the 0.8B differ by about ±4 MAP, and this run is one of the better ones
(MAP 54 vs 49 averaged over 3 runs and checkpoints). 4B = one run, checkpoint chosen on these validation reviews
(slightly optimistic). In-sample thresholds (`sens_spec_in_sample.csv`) give very
similar numbers.

## 5. Slide: the sensitivity–specificity trade-off

Data: `sens_spec_loo.csv` (targets 90 / 95 / 97 / 99), `threshold_sweep_val.csv` (fixed thresholds).

Test reviews, Jev with the review abstract, threshold fixed in advance:

| Target sensitivity | Sensitivity abs | Sensitivity final | Specificity | Records to read |
|---|---|---|---|---|
| 90% | 91% | 98% | 89% | 13% |
| 95% | 94% | 98% | 82% | 20% |
| 97% | 98% | 98% | 74% | 27% |
| 99% | 99% | 99.8% | 65% | 36% |

Message: **even at 99% sensitivity, about two thirds of irrelevant records are removed.** The user chooses the
operating point. Higher sensitivity always costs specificity, but less steeply than one might expect.

Suggested chart: line chart, x = target sensitivity, y = specificity, one line per model (val: 0.8B, 4B, Jev;
test: Jev best input). Rows for val models are in the same CSV.

## 6. Slide: what this means in practice: re-ranking a literature search

- Typical use: run the usual Boolean database search, then let the model **pre-screen**. Humans read only the
  flagged records (20–35% of them), or read in model order and stop early.
- Per 10,000 retrieved records (test set, best configuration): about 1,950 to read instead of 10,000, about 2
  finally included studies missed. If useful, compare with published miss rates of single human screeners
  (add a literature source; not part of these results).
- Cost: the whole 20-review benchmark (42k records) costs about **$2** with Jev; our own models run free on our own
  GPU.

## 7. Slide: could it replace the search entirely? Screening all of PubMed

Data: `pubmed_time_cost.csv`, `offtopic_fpr_4b.csv`, `pubmed_flagged.csv`. PubMed on 2026-11-20: 41.5M records
(29.8M with abstract, 11.7M title only). One pass = one review.

| Model | Time per PubMed pass | Cost per pass |
|---|---|---|
| Jev (API) | ~8.5 days | ~$2,000 |
| Qwen3.5-0.8B (1 GPU) | ~3.3 days | ~$170 cloud GPU (range $90–360), ~€14 electricity on own GPU |
| Qwen3.5-4B (1 GPU) | ~17 days | ~$840 cloud GPU (range $440–1,800), ~€72 electricity |

Specificity on **off-topic** records (most of PubMed): the 4B model scored all validation records against an
unrelated review's criteria. At its 95%-sensitivity threshold it flags **0.4%** of them (**specificity 99.6%**).

Message: 99.6% sounds high, but 0.4% of 41.5M ≈ **170,000 records per review** to read. To replace the search,
specificity on off-topic records would need to be about 99.99%. **For now: use the model on top of a search, not
instead of it**, or use a PubMed pass with a high threshold as a safety net for studies the search missed.

Speaker-note assumptions: 1× NVIDIA RTX PRO 6000 Blackwell (96 GB), vLLM; cloud price $2.10/GPU-hour (median
on-demand, Nov 2026, range about $1.10–4.50); electricity 600 W × €0.30/kWh (not measured). Jev: cost from the API's
usage reports ($54 per 1M records with abstract); speed observed with 16 parallel requests, API rate limits not
tested. The off-topic estimate exists only for the 4B model; the "other review" records are still medical records
from Cochrane searches, so real PubMed is probably easier. 2 GPUs halve the time.

## 8. Summary slide

1. As a pre-screening "test" on a Cochrane search, zero-shot Jev keeps **98% of finally included studies** and
   removes **82% of irrelevant records** (threshold fixed in advance; 20 test reviews). Only 1 in 5 records needs
   human reading.
2. Giving the model the review's own short abstract works better than structured criteria (specificity 82% vs 61%).
3. Our own open models (Qwen3.5 0.8B / 4B, run locally) reach **the same sensitivity and specificity as Jev** on 17
   validation reviews.
4. Screening all of PubMed takes 3–17 days per review on one GPU and still flags about 170,000 records: not yet a
   replacement for the search.

## 9. Next steps (optional)

- Run our 4B / 0.8B models on the 20 test reviews (direct comparison with slide 3).
- Retrain them with the review-abstract input (the best input for Jev).
- Faster inference (criteria computed once per review, ≥2×); measure specificity on a random PubMed sample.

## Backup slide: ranking metrics (for method-oriented questions)

Data: `map_ci.csv` (MAP and WSS@95% with 95% CIs), `delta_vs_jev_val.csv` (paired differences to Jev),
`model_comparison_val.csv`, `jev_vs_lgar_test.csv`.

MAP = mean average precision (100 = all includes ranked first), macro-averaged over reviews; 95% CI = percentile
bootstrap over reviews (5,000 resamples).

Validation reviews (17 abstract-level / 16 final):

| Model | MAP abstract-level | MAP finally included |
|---|---|---|
| Random order | 7 (4–10) | 5 (2–8) |
| BM25 | 16 (9–24) | 17 (8–28) |
| Laya fine-tuned | 24 (16–33) | 25 (16–35) |
| Qwen3.5-0.8B fine-tuned | 53 (42–64) | 50 (39–62) |
| Qwen3.5-0.8B distilled | 54 (44–64) | 50 (38–62) |
| **Qwen3.5-4B fine-tuned** | **60 (50–71)** | **60 (47–72)** |
| **Jev zero-shot** | **55 (44–66)** | **60 (46–72)** |

Test reviews (20 abstract-level / 18 final):

| Model | MAP abstract-level | MAP finally included |
|---|---|---|
| BM25 | 22 (14–32) | 17 (9–27) |
| Fine-tuned BioBERT (LGAR paper) | 46 (no CI) | – |
| LGAR (LGAR paper) | 57 (no CI) | – |
| Jev, LGAR input | 58 (48–67) | 61 (49–71) |
| **Jev, review abstract input** | **61 (51–71)** | **71 (58–82)** |

Messages / speaker notes:
- Every row is a single model; 0.8B rows = training run seed 1, last checkpoint (step 844).
- The CIs are wide (about ±10 MAP) because reviews differ a lot in difficulty; with 17–20 reviews that is expected.
- **Overlapping CIs do not mean "no difference"**: every model is scored on the same reviews, so compare with the
  paired differences (`delta_vs_jev_val.csv`, FINDINGS.md): 4B vs Jev +5 MAP abstract-level (CI +0.1 to +10.7, better on
  11 of 17 reviews), ±0 final (CI −8 to +9); Jev review abstract vs LGAR input on test +10 MAP final (CI +5 to +16).
- No CI for LGAR and BioBERT: the paper gives no per-review values.

## Files

All values in percent unless the column says otherwise. "abs" = abstract-level labels, "content" = finally included
studies (content-level labels).

| File | Content |
|---|---|
| `sens_spec_loo.csv` | **Main sens/spec table.** Per dataset (val / test), model and target sensitivity (90/95/97/99): sensitivity abs and final, specificity, % records flagged, includes and missed counts; 95% CIs for target 95. Threshold set leave-one-review-out |
| `sens_spec_in_sample.csv` | Same, threshold chosen on all reviews at once (optimistic), with the threshold value |
| `sens_spec_per_review.csv` | Per review at the 95% target: records, includes, threshold, TP/FN, sensitivity, specificity |
| `natural_frequencies.csv` | Per 10,000 records: includes found / missed, irrelevant removed / still to read, finally included found / missed |
| `threshold_sweep_val.csv` | Val: sensitivity / specificity (pooled and mean per review) and % flagged at fixed thresholds 0.01–0.9 |
| `operating_point_val.csv` | Val: in-sample threshold for 95% sensitivity, more models (incl. Laya, both 0.8B models) |
| `offtopic_fpr_4b.csv` | 4B: % flagged / specificity on off-topic records per threshold |
| `pubmed_time_cost.csv` | One PubMed pass per model: throughput, hours/days, cost, assumptions |
| `pubmed_flagged.csv` | Records flagged per review on a PubMed pass |
| `map_ci.csv` | MAP and WSS@95% with 95% bootstrap CIs over reviews, val models and test (BM25, Jev with two inputs) |
| `model_comparison_val.csv` | Ranking metrics per model (MAP, recall@k, WSS, TNR@95%), val reviews |
| `delta_vs_jev_val.csv` | Per-review difference to Jev with bootstrap CIs (MAP, WSS@95%) |
| `jev_vs_lgar_test.csv` | Test reviews: BM25, BioBERT, LGAR, Jev with two inputs (ranking metrics) |
