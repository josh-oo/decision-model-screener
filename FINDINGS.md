# Findings

Running record of the experiments: what was run, on which data, what came out, and what it means.
Newest entry at the bottom. Numbers are computed from the response caches in `results/`.

## Summary so far (2026-11-23)

MAP, macro over reviews. "All 20" = full benchmark; "subset" = the 10 reviews with under 1,000
records (3,637 records), used for cheap first tests. Abstract-level / content-level labels.

| Entry | Review information / how it is asked | All 20 | Subset | Full-run cost |
|---|---|---|---|---|
| 1 | LGAR: title, research questions, inclusion + exclusion criteria (baseline) | 57.9 / 60.7 | 70.7 / 77.2 | $1.80 |
| 2 | Title + full review abstract | 61.5 / 71.3 | 73.8 / 84.4 | $3.61 |
| 3 | **Title + review abstract without Main results / Conclusions** | **61.2 / 70.6** | **74.4 / 85.4** | **$2.06** |
| 5 | Title + research questions + full-text criteria | – | 72.0 / 82.1 | ($4.7 est.) |
| 5 | Full-text criteria only | – | 68.2 / 77.0 | ($4.5 est.) |
| 6 | Full-text criteria only, in the question instead of the state | – | 70.0 / 72.7 | ($4.5 est.) |
| 7 | Full-text criteria only + general task description | – | 64.8 / 77.6 | ($4.8 est.) |
| 8 | Full-text criteria, one question per section, product without outcomes | 57.0 / 65.1 | 69.9 / 77.1 | $3.47 |

Main points:

1. **Best input so far: review title + review abstract without results (entry 3).** Content-level
   +9.9 MAP over the LGAR input (95% CI +4.7 to +16.2, 15 of 18 reviews better), abstract-level +3.3
   (CI includes 0). It uses only text available before screening and costs about the same as the
   baseline.
2. **Coarse criteria work better than detailed ones** at the title/abstract stage. The review's own
   full-text criteria beat LGAR's condensed ones, but lose to the short abstract (entries 4–5).
3. **Outcome criteria hurt.** The outcomes question is the lowest-scoring section for most true
   includes; leaving it out helps, confirmed on 10 reviews not used to find this (entry 8).
4. **How the criteria are asked matters less than what the review information contains.**
   Placement (state vs question), a general task description, and splitting into questions did not
   beat one question with a short review description (entries 6–8).
5. **Weights per section cannot be tuned reliably on 10 reviews**; only "outcomes low or zero" is
   stable (entry 8).
6. **A fine-tuned small decision model is far behind zero-shot Jev.** On the validation reviews, Laya
   after 3 epochs on balanced SYNERGY+ data reaches MAP 24.2 vs Jev 55.1 (abstract level; entry 9). Jev scores
   about the same on val as on test, so val is not harder for it.
7. **Fine-tuned Qwen3.5 decision models come close to Jev, but more train reviews do not help (entry 11).** 0.8B on
   all 92 SYNERGY+ train reviews reaches MAP 54.4 abstract-level (Jev 55.1, 4B 60.4) and 49.4 content-level (Jev 59.5);
   46 reviews give about the same. Training can collapse at the start (an earlier 0.8B run reached only 21.4), so
   single runs are unreliable.
8. **The fine-tuned 4B model reads the criteria (entry 12).** With another review's criteria or none, its MAP falls
   from 60 to about 10 (random order 6.5), on every val review.
9. **Single 0.8B checkpoints are noisy; compare means over seeds and steps (entry 13).** With warmup no run collapses,
   but checkpoints still differ by about 4 MAP; averaging the scores of 3 seeds lifts MAP abs from 48 to 55.
10. **Keep the train reviews that have only final labels (entry 14).** Without them every metric is worse.
11. **Distillation from 4B helps the 0.8B model (entry 15):** +2.6 MAP at both label levels, +1 WSS@95%, and more
    stable runs. The recipe for later runs is fixed in "Recipe for later decision-model runs".
12. **The distillation gain is the 4B's knowledge, not softer targets (entry 16).** Constant soft targets of the same
    average softness are no better than hard labels (MAP abs 44.9 vs 46.6).
13. **Cochrane training data is the biggest gain so far (entry 17).** Adding 3,436 Cochrane reviews (included studies
    vs PubMed similar articles) lifts the 0.8B model by +7.1 MAP abs, +12.2 MAP content and +5.1 WSS@95 content over
    labels only; at step 844 it is within 2–3.5 MAP of the 4B model and level on content-level WSS@95%. Only
    abstract-level WSS@95% gets worse (−3.3), likely because Cochrane labels are decisions after full text.
14. **With Cochrane, 1 epoch and a decaying learning rate, the 0.8B model reaches the 4B model (entry 18)** on MAP
    (last checkpoint: 58.6 abs, 61.4 content; 4B 58.8 / 57.5) and beats it on content-level WSS@95% (84.6 vs 82.7).
    Abstract-level WSS@95% stays about 10 points behind (67.3 vs 76.8).
15. **That remaining gap is the Cochrane labels (entry 19):** the model learns final decisions and pushes records that
    were included at the abstract stage but excluded after full text far down (median P 0.51 vs 0.80 for 4B); real
    includes are unaffected. Four of 17 val reviews cause the gap.
16. **The order of review and record in the state (entry 20):** a trained model must be served in its training order
    (review-first scoring of a record-first model halves MAP), but trained review-first it is about as good (final
    MAP 55.3 / 58.8 vs 56.6 / 59.2, within noise). vLLM 0.34 gives no prefix-caching speedup for these hybrid pooling
    models, so there is no throughput reason to change the order now.
17. **Switching to a slot-readout model halves the PubMed time and screens as well (entry 21).** OneJev-0.8B trained
    like entry 20c (review as state, article as question, answer read from the A/B letter logits, causal) reaches
    MAP 58.4 / 59.2 (Clef, same order: 55.3 / 58.8); abstract-level WSS@95% 2.8 lower. In vLLM 0.34 with the prefix
    cache it scores 256 records/s with abstract and 690 title only (Clef: 133 / 191): one review over all of PubMed in
    about 37 h on one GPU instead of 79 h, with vLLM reproducing the training-time scores (Spearman 0.9993). One seed;
    the current best candidate for production.
18. **Without a Boolean query, LitSense seeds plus one hop of PubMed similar articles reach 68% of the abstract-level
    includes (entry 24, no model).** LitSense alone finds 16% (about 130 date-valid seeds per review); the top 50
    similar articles of each seed bring about 3,400 unscreened candidates per review (2× the Boolean set). A second
    hop reaches **87%** (9 of 17 reviews at 100%) with about 44k candidates per review (27× the Boolean set; about
    3 min of 0.8B screening); a third hop reaches **96%** (13 of 17 at 100%) with about 448k per review (about 29 min
    of 0.8B screening, against about 37 h for all of PubMed). CD012521 stays at 1 of 2. A ceiling, not system recall.
19. **OneJev-9B is the strongest model on val, but drifts like the 0.8B (entry 22).** Last checkpoint MAP 63.7 / 68.1,
    WSS@95% content 86.6 (0.8B: 58.4 / 59.2, 81.4); abstract-level WSS@95% falls from 74.9 (step 423) to 59.0 as it
    learns Cochrane's final decisions, faster than the 0.8B. Step 423 is the best 9B checkpoint (65.1 / 66.1, WSS@95%
    74.9 / 87.5). bf16 logits leave only about 300 distinct scores, so ties move MAP by up to 3.4 (fp32 readout needed).
20. **A short stage 2 on abstract-level CLEF labels undoes the abstract-level drop (entries 23, 25).** 32–120 steps lift
    the 0.8B by about +9 WSS@95% abs and +3 content (64 → 73.5; 81 → 84–85), robust over seeds; MAP does not rise
    reliably. Three-level targets (borderline = 0.5) add nothing.
21. **Stage 2 does not need the val reviews (entry 25):** 36 Cochrane DTA reviews from CLEF TAR 2018 (training topics)
    work as well as cross-fitting on val for the 0.8B (59.6 / 57.4, WSS@95% 73.5 / 85.2 vs 59.9 / 57.1, 73.6 / 84.3)
    and **clearly better for the 9B**: step 423 + DTA stage 2 reaches **MAP 68.7 / 70.2, WSS@95% 80.2 / 88.1, TNR@95
    89.2 / 95.9**, the best model so far (val cross-fit: 66.9 / 67.0, 76.7 / 87.6; start checkpoint chosen on val).
    DTA is now stage 2 and val stays clean (paper/NOTES.md). This 9B is the teacher for the queued 0.8B and 4B
    students (open question 32).

## Common setup

Applies to every entry unless the entry says otherwise.

- **Benchmark:** CLEF TAR 2019 Task 2, Intervention test split: 20 Cochrane reviews, 41,996
  (review, record) pairs, 41,183 unique PMIDs. Record title and abstract come from PubMed. 2,183 pairs have
  no abstract and are scored on the title alone. 0 PMIDs are missing from PubMed.
- **Labels:** CLEF TAR abstract-level (`label_abs`, 20 reviews) and content-level (`label_content`,
  18 reviews; CD011140 and CD012342 have no content-level includes and are skipped).
- **Model:** `typesafe/jev-1.14`; every response reports `typesafe/jev-1.14-20261014`.
- **Question:** one `noul` question: *"The record should be included in the systematic review: it
  meets all inclusion criteria and none of the exclusion criteria."* The probability is the ranking
  score. Entries 1–5 use exactly this; entries 6–8 change how the question is asked and say so.
- **Subset runs:** new configurations are first run on the 10 reviews with under 1,000 records
  (CD000996, CD001261, CD004414, CD007867, CD010239, CD011140, CD011571, CD011977, CD012164,
  CD012551; 3,637 records; 9 with content-level includes). Comparisons on the subset always use
  the same records for every configuration. The subset has only small reviews and does not include
  CD012069 or CD006468.
- **Ranking:** score descending; ties broken by BM25 (query = review title), then PMID.
- **Metrics:** as in LGAR, macro-averaged over reviews: MAP, recall@k%, WSS@95/100%, TNR@95%. Also
  sensitivity/specificity at a fixed threshold of 0.05.
- **Zero-shot:** no labels are used to build any input.
- **Code:** [src/screening.py](src/screening.py); one notebook per configuration.

## Where the LGAR criteria and research questions come from

From the LGAR paper ([arXiv 2505.24757](https://arxiv.org/abs/2505.24757), Section 3.1):

- **Manual extraction from the full text** of each review, by the authors. No LLM was used.
- **Research questions:** only the primary ones. If a review has no explicit question, it was
  *inferred from the objectives* or taken from the protocol (protocols were available for TAR2019).
  This explains why `research_questions` and `objectives` are often almost the same (e.g. CD000996).
- **Criteria were edited:** separated from the explanations around them, *reformulated as key
  points*, several study-type or participant criteria merged into one, references to figures and
  tables removed. Criteria on metadata (e.g. publication dates) were left out because LGAR handles
  them at retrieval.
- **Agreement check:** a second author extracted 15 of the 57 reviews independently. All 23 research
  questions and 97 of 99 criteria matched.
- **Not reported:** which review version was used (the `link` points to a PMC version), and how the
  Guo et al. criteria were made. For all 20 TAR reviews, the PMC version is the same Cochrane
  version (`.pubN`) we use for the review abstracts and full texts. For CD006468 its search date
  (14 May 2018) equals the date limit of the CLEF TAR query, so there the version matches the labels;
  the other reviews were not checked this way.
- **LGAR prompt:** system message = review title + research questions + definition of relevant (all
  inclusion criteria met and no exclusion criterion met). User message = task, 0–19 scale, record
  title + abstract, inclusion criteria, exclusion criteria. We put everything in `state` instead.

**Related comparison in the paper:** the QA baseline of Akinseloyin et al. (2024) was run with two
sets of criteria on TAR2019: the *Selection criteria* section of the review's structured abstract
("theirs", no research questions) and LGAR's full-text criteria ("ours"). On the Intervention split,
full-text criteria were somewhat better: MAP 47.1 → 50.4, TNR@95% 67.1 → 68.4 (Table 7). This tests
the QA method, not LGAR or Jev, and only the criteria section, not the whole abstract. Its direction
is opposite to our entry 2. Entry 3 shows that *Main results* / *Conclusions* are not the reason; the
pattern analysis and entry 4 suggest the coarser criteria in the abstract fit title/abstract screening
better than detailed ones.

The paper also reports that research questions help LGAR (TAR2019 MAP 48.4 → 50.6; SYNERGY 36.8 →
40.7). It removes no criteria and does not remove the title.

## 1. Baseline: LGAR input (2026-11)

Notebook: [notebooks/baseline_experiments/01_lgar_baseline.ipynb](notebooks/baseline_experiments/01_lgar_baseline.ipynb). Cache: `results/baseline/`.

`state.review` = title, research questions, inclusion criteria, exclusion criteria (from LGAR
`info.json`). `state.record` = title, abstract.

0 failed calls. Cost $1.80 (42.9M input tokens).

| | Labels | MAP | R@5% | R@10% | R@20% | WSS@95% | TNR@95% | WSS@100% |
|---|---|---|---|---|---|---|---|---|
| BM25 | abs | 22.3 | 34.4 | 46.2 | 60.7 | 33.3 | 39.5 | 28.7 |
| BM25 | content | 17.0 | 30.2 | 47.0 | 65.2 | 43.6 | 49.5 | 44.6 |
| Jev, LGAR input | abs | 57.9 | 65.0 | 77.8 | 86.8 | 66.3 | 74.7 | 62.1 |
| Jev, LGAR input | content | 60.7 | 84.2 | 90.9 | 94.9 | 81.0 | 88.3 | 81.4 |

LGAR paper, same 20 reviews: LGAR MAP 56.8, fine-tuned BioBERT MAP 45.9. On all 31 TAR2019 test reviews:
LGAR MAP 50.6, TNR@95% 76.5. LGAR's own record files and labels may differ slightly from ours.

**Takeaway:** zero-shot Jev with the LGAR input matches LGAR's MAP (57.9 vs 56.8) and costs about $2
for the whole benchmark.

## 2. Review information: title + review abstract instead of research questions and criteria (2026-11)

Notebook: [notebooks/baseline_experiments/02_review_title_abstract.ipynb](notebooks/baseline_experiments/02_review_title_abstract.ipynb). Cache:
`results/review_title_abstract/`.

**One factor changed:** `state.review` = review title + the Cochrane review's own PubMed abstract
(found via the PMC link in the LGAR file, PMC ID → PMID). Records, record input, question and model
are the same as entry 1.

0 failed calls. Cost $3.61 (85.8M input tokens), twice the baseline: review abstracts are 4–6k
characters.

### Ranking (macro over reviews)

| | Labels | MAP | R@1% | R@5% | R@10% | R@20% | WSS@95% | TNR@95% | WSS@100% |
|---|---|---|---|---|---|---|---|---|---|
| LGAR input (entry 1) | abs | 57.9 | 31.5 | 65.0 | 77.8 | 86.8 | 66.3 | 74.7 | 62.1 |
| Title + abstract | abs | 61.5 | 32.7 | 65.4 | 78.9 | 88.8 | 70.1 | 78.8 | 66.3 |
| **Difference** | abs | **+3.6** | +1.2 | +0.4 | +1.1 | +2.0 | +3.8 | +4.1 | +4.2 |
| LGAR input (entry 1) | content | 60.7 | 45.3 | 84.2 | 90.9 | 94.9 | 81.0 | 88.3 | 81.4 |
| Title + abstract | content | 71.3 | 48.9 | 84.9 | 92.8 | 96.2 | 83.5 | 91.1 | 85.2 |
| **Difference** | content | **+10.6** | +3.6 | +0.7 | +1.9 | +1.3 | +2.5 | +2.8 | +3.8 |

Per-review change in MAP:

| Labels | Better / worse | Sign test (two-sided) | Mean ΔMAP, 95% bootstrap CI over reviews |
|---|---|---|---|
| abs | 16 / 4 | p = 0.012 | +3.5 [−1.9, +8.1] |
| content | 15 / 2 (1 tie) | p = 0.002 | +10.6 [+3.9, +17.5] |

Largest changes in MAP (abs / content):

- Gains: CD006468 +12.3 / +48.0, CD012455 +13.1 / +34.0, CD001261 +22.9 / +10.1, CD011977
  +18.5 / +18.9, CD010558 +0.9 / +20.8.
- Losses: CD011140 −36.2 / – (4 abstract-level includes), CD012342 −8.8 / – (6), CD004414 +1.7 / −21.2,
  CD010038 −1.5 / −4.3.

The reviews that got worse mostly have very few includes, where a single record moving changes MAP
a lot.

### At the fixed threshold 0.05

| | Labels | Sensitivity (mean / pooled) | Specificity (mean / pooled) | Flagged (mean / pooled) |
|---|---|---|---|---|
| LGAR input | abs | 92.3 / 89.9 | 75.6 / 77.7 | 27.8 / 23.8 |
| Title + abstract | abs | 97.0 / 98.8 | 63.3 / 69.0 | 39.6 / 32.5 |
| LGAR input | content | 98.0 / 91.8 | 74.0 / 77.1 | 27.8 / 23.8 |
| Title + abstract | content | 100.0 / 99.8 | 61.9 / 68.3 | 39.6 / 32.5 |

Scores are higher overall with the abstract (median 0.03 vs 0.02; mean of abstract-level includes 0.42
vs 0.37). At the same cut-off it therefore flags more records: higher sensitivity, lower
specificity. A fixed threshold does not carry over between input configurations; compare ranking
metrics, or pick the threshold per configuration.

### Caveats

- **The criteria are not really removed.** A Cochrane abstract has a *Selection criteria* section,
  plus *Objectives*, which is nearly the LGAR research question. This entry compares "LGAR criteria +
  research questions" with "the review's own summary, which includes a short version of the
  criteria". It does not compare "with criteria" with "without criteria".
- **Information from after screening.** *Main results* and *Authors' conclusions* report what the
  review found in its included studies (number of trials, participants, effects). No individual
  study is named and no labels are used, so the run is still zero-shot. But a screener would not
  have this text at screening time. *Resolved by entry 3: removing these sections does not lose the
  gain.*
- **Review version.** The PMC link points to the review version LGAR used. See "Where the LGAR
  criteria come from" for what was checked.
- **Longer input.** The abstract adds context and length together; this run cannot separate the two.
- **Small sample.** 20 reviews (18 with content-level labels). On abstract-level labels the bootstrap CI of
  ΔMAP includes 0.

### Conclusion

Jev ranks better with the review's own abstract than with the structured LGAR criteria and research
questions. The gain is clear on content-level labels (+10.6 MAP, 15 of 17 reviews better) and smaller
on abstract-level labels (+3.6 MAP, 16 of 20 better, CI includes 0). So Jev does not need criteria
written out as a structured list: free-text context about the review works at least as well.

This does not show that Jev can screen without criteria, because the abstract contains them.

Cost: twice the baseline ($3.61 vs $1.80).

## 3. Review abstract without Main results and Authors' conclusions (2026-11)

Notebook: [notebooks/baseline_experiments/03_review_title_abstract_no_results.ipynb](notebooks/baseline_experiments/03_review_title_abstract_no_results.ipynb).
Cache: `results/review_title_abstract_no_results/`.

**One factor changed relative to entry 2:** the review abstract keeps only Background, Objectives,
Search methods, Selection criteria, and Data collection and analysis. It drops *MAIN RESULTS* and
*AUTHORS' CONCLUSIONS*, the text a screener would not have. The section labels are the same in all
20 abstracts (CD007867 has no Search methods). The kept text is 1.3–2.9k characters, about 35% of
the full abstract.

**Full run (all 20 reviews):** 0 failed calls, $2.06 in total (subset first, then the other 10).

| | Labels | MAP | R@1% | R@5% | R@10% | R@20% | WSS@95% | TNR@95% | WSS@100% |
|---|---|---|---|---|---|---|---|---|---|
| LGAR input (entry 1) | abs | 57.9 | 31.5 | 65.0 | 77.8 | 86.8 | 66.3 | 74.7 | 62.1 |
| Full abstract (entry 2) | abs | 61.5 | 32.7 | 65.4 | 78.9 | 88.8 | 70.1 | 78.8 | 66.3 |
| Abstract w/o results | abs | 61.2 | 34.2 | 64.8 | 78.3 | 88.1 | 68.1 | 76.8 | 64.8 |
| LGAR input (entry 1) | content | 60.7 | 45.3 | 84.2 | 90.9 | 94.9 | 81.0 | 88.3 | 81.4 |
| Full abstract (entry 2) | content | 71.3 | 48.9 | 84.9 | 92.8 | 96.2 | 83.5 | 91.1 | 85.2 |
| Abstract w/o results | content | 70.6 | 50.9 | 85.9 | 92.3 | 95.7 | 82.9 | 90.4 | 83.5 |

Per-review change in MAP (bootstrap CI over reviews, two-sided sign test):

| Comparison | Labels | Mean ΔMAP [95% CI] | Better / worse | p |
|---|---|---|---|---|
| w/o results vs LGAR input | abs | +3.3 [−1.1, +7.5] | 13 / 7 | 0.26 |
| w/o results vs LGAR input | content | +9.9 [+4.7, +16.2] | 15 / 3 | 0.008 |
| w/o results vs full abstract | abs | −0.3 [−2.2, +1.8] | 9 / 11 | 1.0 |
| w/o results vs full abstract | content | −0.7 [−3.4, +2.0] | 9 / 8 | 1.0 |

On the 10 reviews outside the subset alone (run only after the subset result): +2.8 (abs, 7 of 10
better) and +11.6 (content, 7 of 9 better) against the LGAR input.

At threshold 0.05: sensitivity 97.7% / 100% (abs / content, mean over reviews), specificity 58.9% /
57.6%, 43.9% of records flagged.

**Conclusion:** dropping *Main results* and *Authors' conclusions* costs nothing measurable
(differences to the full abstract are within ±1 MAP, CIs around 0) and saves 43% of the cost. The
gain over the LGAR input therefore does not come from text a screener would not have. This is the
best configuration so far.

**Subset** (first run, for reference; the other subset entries are compared against these numbers):

| | Labels | MAP | R@10% | WSS@95% | TNR@95% |
|---|---|---|---|---|---|
| LGAR input | abs | 70.7 | 73.7 | 60.5 | 71.1 |
| Full abstract (entry 2) | abs | 73.8 | 76.9 | 64.0 | 75.0 |
| Abstract w/o results | abs | 74.4 | 75.8 | 63.8 | 74.8 |
| LGAR input | content | 77.2 | 88.6 | 79.1 | 88.0 |
| Full abstract (entry 2) | content | 84.4 | 92.0 | 83.3 | 92.5 |
| Abstract w/o results | content | 85.4 | 91.8 | 83.0 | 92.0 |

Abstract without results vs the LGAR input, MAP per review: better in 6 of 10 (abs) and 8 of 9 (content).

## Pattern analysis: why the review abstract beats the LGAR input (entries 1–2, all 20 reviews)

No new API calls. PubMed publication types fetched for all records (`data/raw/pubmed_meta.jsonl`).

- **The LGAR criteria are sometimes incomplete.** CD012069 (methylphenidate, adverse events in
  non-randomised studies, 320 abstract-level includes): LGAR lists only non-randomised designs, but
  the review also included the methylphenidate arms of RCTs (stated in both the abstract and the full
  text). With the LGAR input the 84 RCT includes had a median score of 0.05 (around the 60th
  percentile of the ranking); with the review abstract about 0.45 (top 13%).
- **Some LGAR criteria are full-text-level detail that the title/abstract screeners did not apply.**
  CD001261 excludes "trials that reported only on immunogenicity" (this is in the review itself);
  the screeners passed many such trials at abstract level and Jev scored them 0.04 with the LGAR
  input. CD011977 requires a specific outcome (visual acuity change at 12 months) that most abstracts
  cannot show. The abstract's *Selection criteria* omit such details.
- **The longer and more detailed the LGAR text, the smaller the gain from the abstract** (rank
  correlation −0.59 abs, −0.46 content, n = 20, descriptive).
- **The reviews that got worse are mostly noise.** The two largest losses (CD011140, CD012342) have
  no content-level includes; their 4 and 6 abstract-level includes are ranked in the top 3% in both
  configurations.
- **CD006468** (+48 MAP content): with the LGAR input the top 5 records were earlier versions of the
  same Cochrane review and other systematic reviews; with the abstract they dropped below the trials.
  Across all reviews this effect is not general: same-topic reviews are top-ranked false positives in
  both configurations.
- **Records without an abstract** rank lower with the review abstract (51 abstract-level includes,
  median rank from the top 13% to the top 33%; 37 of them in CD012069).

## 4. Full-text criteria: how they were obtained (2026-11)

Notebook: [notebooks/baseline_experiments/04_fulltext_criteria_extraction.ipynb](notebooks/baseline_experiments/04_fulltext_criteria_extraction.ipynb). Code:
[scripts/fulltext_criteria.py](scripts/fulltext_criteria.py). Output:
`data/processed/tar2019_intervention_fulltext_criteria.json` (not committed).

- Section *Criteria for considering studies for this review*, taken as written from the Cochrane full
  text of each review.
- PMC's API gives full text for only 2 of the 20 reviews (CD001261, CD010038). The Cochrane Library
  blocks scripted requests (Cloudflare; its robots.txt also disallows automated agents), so the 20
  pages were saved by hand from the browser into `data/raw/fulltext/cochrane/`.
- Each page is matched to its review by its `citation_doi` tag; all 20 are the version in the DOI
  (same as the PMC link in the LGAR file). CD001261 matches the PMC full text apart from whitespace.
- All 20 have the same four subsections: *Types of studies / participants / interventions / outcome
  measures*. Length 1.5–6.4k characters, CD010038 12.2k; the LGAR criteria are 0.4–1.6k.
- Exclusions are written as sentences inside the subsections ("We excluded …"). All 19 LGAR
  exclusion points are contained in the full text; the full text has some more (e.g. CD010038
  excludes studies at high risk of bias on random sequence generation).
- A few sections contain notes written after screening (references to *Differences between protocol
  and review* in CD012069 and CD012164, to summary-of-findings tables in 4 reviews). These are about
  reporting outcomes, not about which studies were included.

## 5. Review information: full-text criteria (2026-11, subset)

Notebook: [notebooks/baseline_experiments/05_fulltext_criteria.ipynb](notebooks/baseline_experiments/05_fulltext_criteria.ipynb).
Caches: `results/review_fulltext_criteria/` (with research questions),
`results/review_fulltext_criteria_only/` (criteria only).

| `state.review` | MAP abs | MAP content | WSS@95% content | TNR@95% content | Cost (subset) |
|---|---|---|---|---|---|
| LGAR: title, research questions, criteria (entry 1) | 70.7 | 77.2 | 79.1 | 88.0 | $0.14 |
| Title + LGAR research questions + full-text criteria | 72.0 | 82.1 | 81.9 | 91.2 | $0.23 |
| Full-text criteria only | 68.2 | 77.0 | 83.0 | 92.2 | $0.22 |
| Title + abstract w/o results (entry 3) | 74.4 | 85.4 | 83.0 | 92.0 | $0.16 |

0 failed calls in both runs.

- The review's own criteria are better than LGAR's condensed version (+1.3 / +4.9 MAP with title and
  research questions), but worse than the short review abstract.
- **CD001261 shows why:** with the full-text criteria (which keep the "immunogenicity only"
  exclusion) abstract-level MAP is 51.6, below the LGAR input (56.1); with the abstract, which leaves
  this exclusion out, 82.4.
- Title + research questions add about 4–5 MAP on top of the criteria (72.0 vs 68.2; 82.1 vs 77.0).
  Both were removed together, so which of the two matters is open.
- CD012069, where LGAR's omission matters most, is not in the subset.

Discarded: `results/review_title_fulltext_criteria_partial/` holds 1,926 records of a mistaken
configuration (title + criteria, interrupted); not used anywhere.

## 6. How it is asked: full-text criteria in the question instead of the state (2026-11, subset)

Notebook: [notebooks/baseline_experiments/06_criteria_in_question.ipynb](notebooks/baseline_experiments/06_criteria_in_question.ipynb).
Cache: `results/fulltext_criteria_in_question/`.

**One factor changed relative to "full-text criteria only" (entry 5):** the criteria move word for word
from `state.review` into the `instructions` of the question; `state` holds only the record.

| | MAP abs | MAP content | WSS@95% abs / content | TNR@95% abs / content |
|---|---|---|---|---|
| Criteria in state | 68.2 | 77.0 | 61.2 / 83.0 | 72.1 / 92.2 |
| Criteria in question | 70.0 | 72.7 | 66.2 / 81.9 | 77.7 / 91.1 |

Better in 6 of 10 reviews (abs) and 3 of 9 (content). Single reviews swing strongly in both
directions (CD011140 51.0 → 81.7, CD012164 56.0 → 36.2 abs). Same cost (1,412 vs 1,424 tokens per
call). **No consistent effect of placement.**

Discarded: `results/lgar_criteria_in_question_with_title_rq_partial/` (3,062 records, a mistaken
configuration with title + research questions in the state; interrupted, not used).

## 7. How it is asked: general title/abstract task description (2026-11, subset)

Notebook: [notebooks/baseline_experiments/07_task_description.ipynb](notebooks/baseline_experiments/07_task_description.ipynb).
Cache: `results/fulltext_criteria_task_description/`.

**One factor changed relative to "full-text criteria only" (entry 5):** after the fixed question
sentence, the instructions add a review-independent task description: title/abstract screening, keep
when in doubt, criteria the abstract cannot show (outcomes, follow-up, risk of bias) do not count
against a record, exclude when a criterion is clearly failed.

| | MAP abs | MAP content | WSS@95% abs / content | TNR@95% abs / content |
|---|---|---|---|---|
| Criteria only | 68.2 | 77.0 | 61.2 / 83.0 | 72.1 / 92.2 |
| + task description | 64.8 | 77.6 | 60.6 / 80.8 | 71.0 / 89.7 |

Better in 3 of 10 (abs) and 4 of 9 (content). Jev follows the instruction (median score of includes
0.31 → 0.53, of the rest 0.03 → 0.05; share ≥ 0.05 from 42% to 55%), but the order barely changes
(rank correlation 0.92). **More lenient, not better at ranking.** +7% tokens.

## 8. How it is asked: one question per criteria section (2026-11)

Notebook: [notebooks/baseline_experiments/08a_split_questions.ipynb](notebooks/baseline_experiments/08a_split_questions.ipynb).
Cache: `results/fulltext_criteria_split_questions/`. Follow-ups in the same entry:
[08b](notebooks/baseline_experiments/08b_split_questions_with_title.ipynb) (+ review title),
[08c](notebooks/baseline_experiments/08c_split_questions_protocol_criteria.ipynb) (protocol criteria),
[08d](notebooks/baseline_experiments/08d_split_questions_protocol_context.ipynb) (full protocol as context).

**One factor changed relative to entry 6** (all criteria in one question, `state` = record only): four
`noul` questions in one call, one per section (`studies`, `participants`, `interventions`,
`outcomes`), each with its section word for word. Combinations of the four probabilities were fixed
before looking at results: product (main), minimum.

### Subset

| | MAP abs | MAP content | WSS@95% content | TNR@95% content |
|---|---|---|---|---|
| One question (entry 6) | 70.0 | 72.7 | 81.9 | 91.1 |
| Split, product of all 4 | 68.5 | 71.4 | 82.5 | 91.8 |
| Split, minimum | 57.6 | 56.6 | 74.0 | 82.6 |
| Ablation: product without outcomes | 69.9 | 77.1 | 82.5 | 91.6 |
| Ablation: interventions only | 60.7 | 63.8 | 75.7 | 84.6 |
| Ablation: outcomes only | 29.6 | 19.3 | 40.6 | 47.5 |

- Interventions carries most of the signal; without it MAP drops to 49.2 / 45.1. Study type matters at
  content level (without it 59.5). Participants adds little.
- **Outcomes hurts:** it is the lowest-scoring section for 98 of 129 content-level includes (median
  0.37 vs 0.63–0.85 for the other sections).
- **Weights per section, leave-one-review-out** (weighted product, grid {0, 0.25, 0.5, 1, 1.5, 2} per
  section, chosen on the other 9 reviews by mean MAP): 68.8 abs, 77.7 content, i.e. no better than
  equal weights (abs) or simply dropping outcomes (content). In-sample upper bound 71.7 / 80.7. The
  only stable choice in all 19 folds: outcomes weight 0 or 0.25. Other weights contradict each other
  between label levels (interventions high for abs, low for content). Note: weights fitted on other
  reviews' labels are cross-review tuning, not strictly zero-shot.
- Cost: 1,501 vs 1,412 tokens per call (+6%); 72 output tokens per call, currently free.

### All 20 reviews and held-out test

Before the other 10 reviews were run, the rule "product without outcomes" was fixed in the notebook.
0 failed calls, 0 missing answers, $3.47 in total (1,968 tokens per call).

| | Reviews | MAP abs | MAP content | WSS@95% abs / content | TNR@95% abs / content |
|---|---|---|---|---|---|
| LGAR input (entry 1) | all 20 | 57.9 | 60.7 | 66.3 / 81.0 | 74.7 / 88.3 |
| Split, product of all 4 | all 20 | 55.7 | 59.6 | 68.9 / 84.4 | 77.6 / 92.1 |
| Split, without outcomes | all 20 | 57.0 | 65.1 | 68.3 / 84.5 | 76.8 / 92.0 |
| Title + abstract w/o results (entry 3) | all 20 | 61.2 | 70.6 | 68.1 / 82.9 | 76.8 / 90.4 |
| LGAR input | held-out 10 | 45.2 | 44.2 | 72.2 / 82.9 | 78.4 / 88.6 |
| Split, product of all 4 | held-out 10 | 42.9 | 47.8 | 76.8 / 86.3 | 83.2 / 92.3 |
| Split, without outcomes | held-out 10 | 44.2 | 53.1 | 74.7 / 86.5 | 81.1 / 92.3 |
| Title + abstract w/o results | held-out 10 | 48.0 | 55.8 | 72.4 / 82.9 | 78.8 / 88.7 |

- **The outcomes rule holds on the held-out reviews at content level:** +5.3 MAP vs all 4 sections (6
  of 9 better), +9.0 vs the LGAR input (8 of 9 better, sign test p = 0.039). At abstract level only
  +1.4 vs all 4 (5 of 10 better). Outcomes is again the lowest section for 212 of 381 content-level
  includes.
- **The split approach stays behind entry 3 on MAP** (−4.2 abs, −5.5 content over all 20; entry 3
  better in 16 of 20 and 10 of 15 reviews) but is about 1.5 points better on WSS@95% / TNR@95%
  (content), i.e. at the end of the ranking. It costs 70% more.

### Why the review abstract beats the split questions (qualitative, 4 reviews in detail)

- **Both separate includes from excludes equally well overall:** mean AUC per review 97.8 (entry 3)
  vs 98.0 (split without outcomes); 341 of 510 content-level includes get almost the same rank. The
  MAP gap comes from the first 10–20 places of a few reviews (CD004414 +35, CD001261 +19, CD012455,
  CD010038, CD012164 +13–14 content).
- **One weak section decides the product.** CD004414: the interventions question gets 0.09–0.20 for
  every record, includes too (the section is a list of examples Jev cannot match to one record). The
  ranking then follows noise in that value; a narrative review comes 3rd. The single question with
  the review title and abstract scores the actual trials 0.66–0.77.
- **Vague sections add uncertainty to clear cases.** CD001261: participants = "Adults and
  children." gets only 0.47–0.61 for clear field trials, pushing them down (e.g. 0.89 → 0.33 for a
  Ty21a field trial). Two copies of the review itself rank 5th and 9th: the study-type question gives
  them 0.92 because the criterion is about RCTs and the record is a review of RCTs.
- **The single question judges the record as a whole** ("a typhoid field trial", "a melatonin RCT in
  the ICU"); the split questions judge each aspect without that context.
- **Where detail helps (CD010753, split +19.5 content):** the full-text interventions section names
  every antidepressant; with it the split recognises includes such as mianserin or trimipramine
  trials that the abstract approach ranks lower, while the abstract approach puts a review and a
  mechanism paper into its top 10.
- Limits: patterns from 4 reviews; review-type false positives at the top are not more common for
  the split approach overall (19 vs 23 across all top places).

## 9. Validation reviews: zero-shot Jev vs a fine-tuned decision model (2026-11)

Notebook: [notebooks/training/jev_val_baseline.ipynb](notebooks/training/jev_val_baseline.ipynb); calls via
[scripts/jev_on_requests.py](scripts/jev_on_requests.py). Cache:
`results/requests__review-criteria__record-title+abstract__label-abstract_else_final__val/`. Training runs:
[notebooks/training/train_decision_model.ipynb](notebooks/training/train_decision_model.ipynb), outputs in `runs/`
(not committed).

**Differs from the common setup:** the 17 CLEF TAR 2019 Intervention **training** reviews used as validation for
training (27,870 records; without CD011571 and CD012164, which are test reviews, and CD008201, which has no
criteria). Labels: abstract-level (17 reviews) and content-level (16 reviews). Every row uses the same records
and the same request: `state.review` = the review's full-text selection criteria only (one string, outcomes
included), `state.record` = title + abstract, the usual `include` question. Jev gets this request with the label
removed; zero-shot. Jev ties broken by BM25, then record id; trained models by record id.

0 failed calls. Cost $1.45 (34.5M input tokens).

| | Labels | MAP | R@10% | WSS@95% | TNR@95% |
|---|---|---|---|---|---|
| Random order (mean of 50 shuffles) | abs | 6.5 | 9.8 | 8.0 | 13.5 |
| BM25 (query = review title) | abs | 16.4 | 36.0 | 41.3 | 47.6 |
| Laya, untrained (step 0) | abs | 7.5 | 19.0 | 13.0 | 18.5 |
| Laya, 300 steps, all train data (pilot) | abs | 11.1 | 30.6 | 25.1 | 31.3 |
| Laya, 3 epochs, balanced train data | abs | 24.2 | 50.2 | 47.0 | 54.3 |
| **Jev zero-shot** | abs | **55.1** | **81.5** | **75.2** | **83.9** |
| Random order | content | 4.7 | 10.2 | 12.0 | 17.4 |
| BM25 | content | 16.8 | 44.0 | 50.1 | 56.4 |
| Laya, untrained (step 0) | content | 5.8 | 22.7 | 19.9 | 25.2 |
| Laya, 300 steps, all train data (pilot) | content | 9.0 | 36.1 | 32.9 | 38.7 |
| Laya, 3 epochs, balanced train data | content | 25.0 | 58.1 | 55.2 | 61.6 |
| **Jev zero-shot** | content | **59.5** | **95.4** | **85.1** | **92.8** |

Laya = `convaiinnovations/laya-multilingual`, LoRA adapters only (r 16), pretrained decision head frozen, lr 2e-4
cosine, trained on the SYNERGY+ train split (criteria + record title/abstract, label abstract-level where
available, else final). Pilot: effective batch 32, 300 steps (9,600 requests, 4% of an epoch). Balanced: one
random exclude per include per review (27,004 requests), effective batch 64, 3 epochs = 1,266 steps; the reported
step is the best on val by abstract-level MAP (also the last), so slightly optimistic.

Per-review difference to Jev (balanced Laya − Jev), 95% bootstrap CI over reviews:

| Labels | ΔMAP | Better / worse | ΔWSS@95% | Better / worse |
|---|---|---|---|---|
| abs | −30.9 [−42.6, −18.4] | 2 / 15 | −28.1 [−38.2, −18.4] | 1 / 16 |
| content | −34.5 [−49.3, −18.1] | 3 / 13 | −29.9 [−39.7, −19.8] | 1 / 15 |

Balanced Laya vs BM25: +7.8 MAP abs (CI −1.7 to +16.7, 12 of 17 better), WSS@95% +5.8 (9 better / 8 worse).

- **Val is not harder than test for Jev.** Jev reaches MAP 55.1 / 59.5 here and 57.9 / 60.7 on the test reviews
  (entry 1, LGAR input; full-text criteria only were close to that on the test subset, entry 5). BM25 is lower on
  val (16.4 vs 22.3) because the review titles are weaker queries there, and val has fewer includes (1.5% vs
  2.2% pooled; 4 reviews with 1–5 includes), which lowers MAP for every ranker. Val numbers should therefore only
  be compared within val.
- **Untrained Laya cannot screen with this input** (step 0 ≈ random order); all of its ranking ability comes from
  fine-tuning.
- **The fine-tuned model is far behind zero-shot Jev** (−31 MAP, worse on 15 of 17 reviews) and only on par with
  BM25 at the end of the ranking. Training loss falls at each epoch boundary and val loss rises from step 1000 to
  1266, so more epochs on the balanced data are unlikely to close the gap.
- **Reviews hard for both:** CD008170 (Jev 17.6), CD005139 (16.7), CD012930 (35.1); large reviews with many
  includes. Candidates for label noise or criteria that cannot be judged from an abstract.
- **Not separated yet:** balancing vs training length (the pilot and the balanced run differ in both and in batch
  size).

## 10. Fine-tuning Qwen3.5-4B as a decision model (2026-11, in progress)

Notebook: [notebooks/training/train_qwen35_4b.ipynb](notebooks/training/train_qwen35_4b.ipynb). Outputs:
`runs/Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/` (not committed).
Same val records, requests and metrics as entry 9.

`unsloth/Qwen3.5-4B` (revision `3764fa35…`) with a **new decision head**, trained together with LoRA adapters
(r 16; backbone weights frozen). Balanced train requests as in entry 9 (27,004; 1 truncated at 8,192 tokens, 0 val
inputs truncated), effective batch 64 (16 × 4 accumulation), lr 2e-4 cosine (head 1e-4), 10 epochs of 422 steps,
validation at step 0 and after every epoch.

### Step 0 (untrained head)

| | Labels | MAP | R@10% | WSS@95% | TNR@95% |
|---|---|---|---|---|---|
| Random order (entry 9) | abs | 6.5 | 9.8 | 8.0 | 13.5 |
| Qwen3.5-4B, step 0 | abs | 7.1 | 18.9 | 19.4 | 25.0 |
| Random order (entry 9) | content | 4.7 | 10.2 | 12.0 | 17.4 |
| Qwen3.5-4B, step 0 | content | 5.1 | 20.9 | 22.3 | 27.7 |

- **Random level, as expected for a new head.** All scores lie between 0.486 and 0.501 (mean 0.494, SD 0.002);
  mean score of includes 0.4943 vs excludes 0.4937. The small lead over random order on WSS/TNR is what a random
  projection of the Qwen features happens to give; it carries no information, and it cannot show whether the
  yes/no columns are the right way round (check after epoch 1: MAP clearly below random means swapped).
- **Unlike Laya (entry 9), step 0 is no baseline here**: Laya's head was pretrained, Qwen's is not.
- **One validation pass takes about 32 minutes** (27,870 records, eval batch 32, about 46 GB GPU memory), about
  8.5× Laya's 225 s. This run used the PyTorch fallback for Qwen3.5's linear-attention layers
  (`flash-linear-attention` and `causal-conv1d` not installed); 10 more evaluations would take about 5.3 hours
  without training. The run is restarted with both packages installed; compare its evaluation time with these
  32 minutes.

## 11. Qwen3.5-0.8B: more training reviews, and an unstable start (2026-11-19)

Notebook: [notebooks/training/review_count_curve_qwen35_0.8b.ipynb](notebooks/training/review_count_curve_qwen35_0.8b.ipynb);
runs via [scripts/train_decision_model.py](scripts/train_decision_model.py), subsets via
[scripts/subset_train.py](scripts/subset_train.py). Outputs: `runs/Qwen3.5-0.8B__…__k<k>-s<seed>__steps1266__sched4220/`
(not committed). Same val records, requests and metrics as entries 9–10.

**Question:** does the 0.8B decision model get better with more training reviews? The train set has only 92
distinct criteria texts. **Only the number of train reviews changes**: 46 (a random subset, stratified by domain and
review size; all requests of a chosen review kept) vs all 92. Everything else as in the earlier 0.8B notebook run:
`unsloth/Qwen3.5-0.8B` (revision `23c69c53…`), new decision head + LoRA r 16, lr 2e-4 (head 1e-4), batch 64 × 1,
seed 3407, balanced train requests, cosine schedule over 4,220 steps without warmup, stopped at step 1,266 (= 3
epochs of the 92 reviews; 5.7 epochs of the 46). Val after steps 50, 100, 200, 422, 844, 1266; reported is the best
step by abstract-level MAP (slightly optimistic, same rule for every run). About 2 h per run on one GPU.

| | Labels | Best step (epoch) | MAP | R@10% | WSS@95% | TNR@95% |
|---|---|---|---|---|---|---|
| 0.8B, 46 reviews | abs | 422 (1.9) | 52.9 | 78.3 | 72.3 | 80.6 |
| 0.8B, 92 reviews | abs | 422 (1.0) | 54.4 | 77.0 | 75.3 | 84.0 |
| 0.8B, 92 reviews, earlier notebook run (failed start, see below) | abs | 1266 (3.0) | 21.4 | 49.2 | 55.7 | 63.1 |
| Qwen3.5-4B (entry 10) | abs | 844 (2.0) | 60.4 | 84.9 | 76.8 | 85.8 |
| Jev zero-shot (entry 9) | abs | – | 55.1 | 81.5 | 75.2 | 83.9 |
| 0.8B, 46 reviews | content | 422 (1.9) | 54.2 | 85.1 | 78.5 | 86.0 |
| 0.8B, 92 reviews | content | 422 (1.0) | 49.4 | 81.3 | 76.7 | 84.1 |
| 0.8B, 92 reviews, earlier notebook run | content | 1266 (3.0) | 15.9 | 53.0 | 61.0 | 67.6 |
| Qwen3.5-4B (entry 10) | content | 844 (2.0) | 59.5 | 91.1 | 82.1 | 89.8 |
| Jev zero-shot (entry 9) | content | – | 59.5 | 95.4 | 85.1 | 92.8 |

Abstract-level MAP at each evaluation (the score falls after the best step as the train set is memorised; train
loss reaches about 0.04 for 46 reviews and 0.12 for 92 by step 1,266):

| Step | 50 | 100 | 200 | 422 | 844 | 1266 |
|---|---|---|---|---|---|---|
| 46 reviews | 40.4 | 37.6 | 50.8 | **52.9** | 39.2 | 32.8 |
| 92 reviews | 32.2 | 41.9 | 42.0 | **54.4** | 49.7 | 46.0 |

Per-review differences at the best step, 95% bootstrap CI over val reviews, reviews better / worse:

| Comparison | Labels | ΔMAP | ΔWSS@95% |
|---|---|---|---|
| 92 − 46 reviews | abs | +1.5 [−1.9, +5.3], 10 / 6 | +3.0 [−1.3, +8.4], 9 / 7 |
| 92 − 46 reviews | content | −4.8 [−11.0, +1.0], 5 / 10 | −1.8 [−6.2, +1.7], 7 / 7 |
| 92 reviews − Jev | abs | −0.7 [−10.0, +8.9], 7 / 9 | +0.1 [−4.2, +5.4], 8 / 8 |
| 92 reviews − Jev | content | −10.1 [−21.7, +1.2], 6 / 9 | −8.4 [−16.9, −0.9], 4 / 11 |

- **Doubling the train reviews from 46 to 92 gives no clear gain.** +1.5 MAP at abstract level (below the 3 MAP set
  in advance as worth acting on; CI includes 0), −4.8 at content level. More reviews of this kind are not what limits
  the 0.8B model. With 92 reviews the score falls more slowly after the peak (46.0 vs 32.8 at step 1,266), so more
  data makes the result less dependent on when training stops, but the peak is no higher.
- **Memorisation is not the main limit.** Both runs peak after 1–2 epochs and get worse afterwards; picking the best
  step handles that. The peak itself is the limit: it ties zero-shot Jev at abstract level and is below it at content
  level. A possible reason (not tested): with only 92 different criteria texts the model learns what includes
  typically look like rather than how to apply the given criteria. Entry 12 rules this out for the 4B model; for
  0.8B it is untested.
- **The 0.8B model is about 6 MAP behind 4B, not 40.** The earlier result "0.8B peaks at 21.4" came from a failed
  start.
- **Caveats:** one subset and one training seed per number of reviews; the start can vary a lot between runs (below),
  so a 1.5 MAP difference is within what a second seed could change. The best step lies somewhere between 200 and
  844, but only 422 is evaluated there. The two label levels disagree in direction.

### Why the earlier 0.8B run reached only 21 MAP: it collapsed at the start

The earlier notebook run ([notebooks/training/train_qwen35_0.8b.ipynb](notebooks/training/train_qwen35_0.8b.ipynb),
`runs/Qwen3.5-0.8B__…__train-neg1/`) and the fresh 92-review run have the same settings, data, package versions and
seed; their losses are identical up to step 20. Then they part:

| Step | 10 | 20 | 30 | 40 | 50 | 100 | 200 |
|---|---|---|---|---|---|---|---|
| Earlier run: train loss (grad norm) | 0.695 (0.03) | 0.692 (0.13) | 0.676 (0.51) | 0.676 (0.41) | **0.697 (0.09)** | 0.694 (0.04) | 0.692 (0.08) |
| Fresh run: train loss (grad norm) | 0.695 (0.02) | 0.692 (0.22) | 0.665 (0.25) | 0.634 (1.52) | **0.540 (7.29)** | 0.444 (3.24) | 0.373 (1.56) |

- Both start to learn at steps 30–40; the earlier run then falls back to loss 0.69, which on balanced data is the loss
  of answering 50/50 for every record, with very small gradients. It stays there for about 300 steps (0.615 at step
  410) and reaches only MAP 21.4 by step 1,266, although its train loss then falls (0.36 at step 1,210).
- **Cause, as far as the logs show:** training is on a knife-edge at steps 30–50, and the small numerical
  differences between two GPU runs in bf16 (not bit-for-bit reproducible) decide whether the model keeps learning or
  collapses. Something left over in the long-lived notebook kernel cannot be fully ruled out. A likely trigger is the
  full learning rate (2e-4) from step 1 with no warmup on a new head; not tested.
- **Consequence:** one run of this setup can land anywhere between about 21 and 54 MAP. Reported 0.8B (and
  probably 4B) numbers need either a warmup that prevents the collapse or several training seeds. Check the train
  loss over the first 100 steps of every run: if it is back at 0.69, the run has collapsed.

## 12. Does the trained decision model read the criteria? Qwen3.5-4B with changed criteria (2026-11-19)

Notebook: [notebooks/training/criteria_test.ipynb](notebooks/training/criteria_test.ipynb); scores via
[scripts/criteria_test.py](scripts/criteria_test.py), in `runs/Qwen3.5-4B__…__train-neg1/criteria_test/step-844/`
(not committed). Same val records, requests and metrics as entries 9–11.

The Qwen3.5-4B decision model at its best step (844; entry 10) scores the val records again with **only
`state.review.criteria` changed**: *other review* = the criteria of another val review (random derangement, seed 0,
no review keeps its own; `swap.json`), *no criteria* = empty string. Record, question and labels unchanged; metrics
against each record's true labels for its own review. The reloaded checkpoint reproduces the scores saved during
training (258 records of the 3 smallest reviews: Spearman 0.9999, max |Δp| 0.006). About 30 min per variant on one GPU.

| | Labels | MAP | R@10% | WSS@95% | TNR@95% |
|---|---|---|---|---|---|
| Own criteria | abs | 60.4 | 84.9 | 76.8 | 85.8 |
| Other review's criteria | abs | 9.8 | 16.0 | 26.3 | 32.6 |
| No criteria | abs | 11.0 | 22.5 | 26.1 | 32.3 |
| Random order (entry 9) | abs | 6.5 | 9.8 | 8.0 | 13.5 |
| Own criteria | content | 59.5 | 91.1 | 82.1 | 89.8 |
| Other review's criteria | content | 6.3 | 23.0 | 35.8 | 41.6 |
| No criteria | content | 9.9 | 28.1 | 29.0 | 34.8 |
| Random order (entry 9) | content | 4.7 | 10.2 | 12.0 | 17.4 |

Per review, variant − own criteria (95% bootstrap CI, reviews better / worse): other review ΔMAP −50.6 [−60.8, −40.4]
abs (0 / 17), −53.2 [−65.4, −40.2] content (0 / 16); no criteria −49.4 [−58.9, −38.7] abs (0 / 17), −49.6
[−62.2, −36.2] content (1 / 15). Rank correlation (Spearman) of the scores with own vs changed criteria within a
review: mean 0.24 for both variants (range −0.30 to 0.69).

- **The 4B model reads the criteria.** Without fitting criteria, MAP falls from 60 to about 10, close to random order,
  on every review, and the order of the records within a review changes almost completely. About 50 of its 60 MAP
  depend on the criteria; what remains (WSS@95% about 26 vs 8 for random order) is a small generic signal that pushes
  some obvious non-studies to the end.
- **The scores behave sensibly.** Mean P(include) is 0.20 with own criteria, 0.01 with another review's criteria
  (almost everything excluded) and 0.68 with no criteria (nothing to exclude on).
- **The hypothesis of entry 11 does not hold for 4B:** the trained model does not just learn what includes look
  like. Fine-tuning on the 92 SYNERGY+ reviews can teach criteria-reading.
- **Not shown:** whether it applies the finer criteria within a topic (study design, comparator). The swapped criteria
  are from unrelated topics, so the test shows at least that the criteria tell the model what the review is about.
  A variant that changes one criterion and keeps the topic (e.g. remove the study-design sentence) would test that.
  Also not shown: whether the 0.8B model reads them (its runs in entry 11 saved no weights).

## 13. Qwen3.5-0.8B with warmup: three seeds, and where the noise comes from (2026-11-19)

Runs via [scripts/train_decision_model.py](scripts/train_decision_model.py) and `runs/seeds-warmup.sh`; outputs
`runs/Qwen3.5-0.8B__…__train-neg1__steps844__sched4220__warmup60__seed<1-3>/` (not committed, checkpoints saved).
Same val records, requests and metrics as entries 9–12.

Setup as the 92-review run of entry 11, with **a linear warmup over the first 60 steps** (against the collapse) and
**three training seeds**, stopped at step 844 (2 epochs; cosine schedule still over 4,220 steps). Val after steps 100,
200, 300, 422, 633, 844. From here on, runs are compared by the **mean over all eval steps and seeds**, not by the best
step, because the best step is chosen on val and is noisy.

| Run set (mean over 6 steps × 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 0.8B, 92 reviews, warmup 60 | 46.6 | 42.7 | 71.2 | 75.6 |

- **No collapse in any seed.** Train loss leaves 0.69 within the first 100 steps in all three.
- **Single checkpoints are very noisy.** The best step differs per seed (MAP abs 52.7 at 844, 53.6 at 422, 51.5 at
  300); the same seed moves by about 4 MAP between neighbouring eval steps, and seeds differ by about as much. Most of
  the noise comes from val reviews with 1–5 includes (per-review SD about 14 MAP); seed and step contribute about
  equally. A difference of under about 3 MAP between two single runs means nothing.
- **Averaging the scores of several checkpoints helps a lot** (computed from the saved val scores, no new training):

| Scores (P(include)) averaged over | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| nothing: single checkpoint (mean of 3 seeds × steps 422/633/844) | 48.2 | 44.2 | 70.9 | 75.8 |
| steps 422/633/844 of one seed (mean over seeds) | 51.0 | 47.0 | 71.9 | 76.3 |
| 3 seeds at step 844 | 55.1 | 52.8 | 72.2 | 77.1 |
| 3 seeds × 3 steps | 54.4 | 52.8 | 72.1 | 76.0 |
| Qwen3.5-4B, step 844 (entry 10) | 60.4 | 59.5 | 76.8 | 82.1 |

  Averaging closes about half of the MAP gap to 4B, so much of the 0.8B's weakness is instability. WSS@95% hardly
  moves: the hardest includes at the end of the ranking are not fixed by averaging.

## 14. Do labels from full-text screening add noise? Train only on reviews with title/abstract labels (2026-11-20)

Runs via `runs/labels-abstract.sh`; request set `…__train-neg1__labels-abstract` built with
`scripts/subset_train.py --label-source abstract`; outputs `runs/Qwen3.5-0.8B__…__labels-abstract__steps844__…__seed<1-3>/`.

50 of the 92 SYNERGY+ train reviews have only final (post-full-text) labels. For the title/abstract task these are
partly wrong: about 5% of their final excludes were includes at the abstract stage (median per review 6.4%, max
40.5%); about 1–2% of all train requests. **Only change: train on the 42 reviews with title/abstract labels**
(17,198 requests), same steps (844) and recipe as entry 13, 3 seeds.

| Run set (mean over 6 steps × 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 92 reviews, all labels (entry 13) | **46.6** | **42.7** | **71.2** | **75.6** |
| 42 reviews, title/abstract labels only | 45.7 | 40.0 | 69.2 | 72.2 |

- **Leaving out the final-label reviews hurts on every metric**, most for content-level WSS@95% (−3.4). The seeds
  vary much more (MAP abs per seed 40.3–50.6 vs 43.9–48.9), and the runs get worse after about 2 epochs (WSS@95 abs
  65–66 at step 844).
- **Keep all 92 reviews.** The variety of the 50 extra reviews is worth more than the noise of their labels.
- **Caveats:** same steps means more epochs on the smaller set (3.1 vs 2.0 at step 844), and the domain mix differs
  (42: Health 15, Social 19, Physical 6, Life 2; 92: Health 42, Social 23, Physical 16, Life 11).

## 15. Distillation: Qwen3.5-4B teaches Qwen3.5-0.8B (2026-11-20)

Runs via `runs/distill.sh`; teacher scores via [scripts/score_train.py](scripts/score_train.py) in
`runs/Qwen3.5-4B__…__train-neg1/train_scores/` ; students `runs/Qwen3.5-0.8B__…__warmup60__kd-4b-w0.5__seed<1-3>/`.

The 4B model of entry 10 (checkpoint 844, trained on all 92 train reviews) scores every train request once
(about 25 min). The 0.8B student then trains on the soft target **0.5 × label + 0.5 × 4B P(include)**
(`--soft-targets … --soft-weight 0.5`; with cross-entropy this is the same as 0.5 × label loss + 0.5 × teacher loss).
**Only the target changes**; everything else as in entry 13 (warmup 60, 844 steps, 3 seeds). Only train reviews are
scored, so val and test labels play no part.

The teacher scored its own training records, so its scores could have been close to the labels. They were not:
mean 4B P(include) 0.86 for includes, 0.16 for excludes, so the targets are genuinely soft (lowest possible train loss
0.21; the students reach about 0.30).

| Run set (mean over 6 steps × 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| **0.8B distilled from 4B** | **49.2** | **45.2** | **72.0** | **76.6** |
| 0.8B, labels only (entry 13) | 46.6 | 42.7 | 71.2 | 75.6 |
| 0.8B, 42 reviews (entry 14) | 45.7 | 40.0 | 69.2 | 72.2 |
| Qwen3.5-4B teacher (step 844, one run) | 60.4 | 59.5 | 76.8 | 82.1 |

Seed means of MAP abs: distilled 51.4 / 49.3 / 47.1 vs labels only 48.9 / 43.9 / 47.0.

- **Distillation helps on every metric:** +2.6 MAP at both label levels, about +1 WSS@95%.
- **It is more stable.** The weakest distilled seed is above the mean of the labels-only runs; from step 300 on no
  distilled checkpoint falls below 46 MAP abs (labels only: down to 39).
- **Still far from 4B:** about 11–14 MAP and 5 WSS@95%.
- **Not yet separated:** how much comes from the 4B's knowledge and how much from softer targets alone (label
  smoothing also stabilises training). Control: uniform targets of the same average softness, no teacher.
  Answered in entry 16: the 4B's knowledge.

### Why the scores move late in training

Distilled students, mean of the 3 seeds per eval step:

| Step (epoch) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 100 (0.24) | 45.0 | 41.6 | 71.3 | 76.8 |
| 200 (0.47) | 47.6 | 43.8 | 73.8 | 77.3 |
| 300 (0.71) | 51.0 | 46.5 | 73.0 | 76.8 |
| 422 (1.00) | 51.8 | 46.7 | 71.9 | 77.8 |
| 633 (1.50) | 48.4 | 45.5 | 71.0 | 74.7 |
| 844 (2.00) | 51.6 | 47.3 | 71.0 | 76.3 |

MAP rises until about 1 epoch and then stays level with a dip at step 633 (all three seeds); WSS@95% abs peaks at
step 200 and loses about 3 points. Three causes:

1. **From the second epoch the model fits the train records themselves.** Train loss drops right at the epoch
   boundary (about 0.35 before step 422, 0.30 after). That helps the top of the ranking little and costs the hardest
   includes, which WSS@95% depends on. Entry 14 shows the same more strongly (3 epochs → WSS@95 abs 65).
2. **The learning rate never decays.** The cosine schedule runs over 4,220 steps but training stops at 844, where the
   learning rate is still 1.83e-4 (92% of the peak). Every checkpoint is a snapshot of weights that are still moving a
   lot; hence the up-and-down from step to step instead of a settled end.
3. **Val noise:** 17 reviews, several with 1–5 includes; about 4 MAP per step (entry 13).

## 16. Label-smoothing control: soft targets without a teacher (2026-11-20)

Runs via `runs/label-smoothing.sh`; outputs `runs/Qwen3.5-0.8B__…__warmup60__kd-const-w0.5__seed<1-3>/`.

Tests whether the distillation gain of entry 15 comes from the 4B's per-record scores or only from softer targets.
The "teacher" score of every record is replaced by the mean 4B score of its class (includes 0.864, excludes 0.163;
`runs/label-smoothing.const_scores.jsonl`), mixed in with the same weight 0.5, so the targets are constant per class:
**0.932 for includes, 0.081 for excludes**, the same average softness as in entry 15. This is class-wise label
smoothing; Unsloth's own `label_smoothing` (off by default) is the symmetric uniform version and was not used.
**Only the target changes**; everything else as in entries 13 and 15 (warmup 60, 844 steps, 3 seeds).

| Run set (mean over 6 steps × 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 0.8B distilled from 4B (entry 15) | **49.2** | **45.2** | **72.0** | **76.6** |
| 0.8B, labels only (entry 13) | 46.6 | 42.7 | 71.2 | 75.6 |
| 0.8B, label smoothing (constant targets) | 44.9 | 41.7 | 71.2 | 75.6 |

Seed means of MAP abs: label smoothing 47.1 / 41.8 / 45.7 vs labels only 48.9 / 43.9 / 47.0.

- **Softer targets alone do not help;** label smoothing is level with or below hard labels on every metric. The
  distillation gain comes from the 4B's per-record information.
- **Label smoothing is not more stable either:** its start is slower (MAP abs 33.8 at step 100 vs 42.6) and its
  worst checkpoint is lower (21.6 vs 34.9).
- **So better teachers are worth trying** (open question 13).

## 17. Cochrane training data: 3,436 more reviews (2026-11-21)

Request set built with [scripts/add_cochrane_requests.py](scripts/add_cochrane_requests.py) from
`data/processed/cochrane/train_neg1/` (not committed); runs via `runs/cochrane.sh`; outputs
`runs/Qwen3.5-0.8B__…__train-neg1__plus-cochrane-train_neg1__steps844__sched4220__warmup60__seed<1-3>/`.

**Training data:** the 92 SYNERGY+ train reviews (27,004 requests) plus **3,436 Cochrane reviews with 122,994
requests**: 61,748 included studies of the review (label 1) and 61,246 PubMed similar articles of them (label 0,
about one per include). Together 149,998 requests, 82% from Cochrane. Review information = the Cochrane criteria (4
sections: studies, participants, interventions, outcomes), rendered like the SYNERGY+ criteria; record = title +
abstract (all Cochrane records have an abstract). The Cochrane build removes all CLEF TAR reviews and every paper of
a val/test record; the training script checks the paper overlap with val again (0 reviews, 0 titles, 0 papers).

Differences in the data, worth keeping in mind:
- **Cochrane labels are final decisions** (included study after full text), not title/abstract decisions.
- **The negatives are not screened records** but PubMed similar articles: related, but a different distribution
  from the excludes of a real search.
- **Longer inputs:** median criteria 2,825 characters (SYNERGY+ 913, CLEF val 2,404), abstracts about 1,700 (SYNERGY+
  about 1,500). Hence micro-batch 16 × 4 accumulation; the effective batch stays 64.

**Only the training data changes**; everything else as in entry 13 (warmup 60, 844 steps, cosine over 4,220 steps,
3 seeds). 844 steps are 0.36 epochs of the combined set, so most Cochrane records are never seen. One seed takes
about 1.5 h.

| Run set (mean over 6 steps × 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| **0.8B, SYNERGY+ and Cochrane** | **53.7** | **54.9** | 67.9 | **80.7** |
| 0.8B distilled from 4B (entry 15) | 49.2 | 45.2 | **72.0** | 76.6 |
| 0.8B, labels only (entry 13) | 46.6 | 42.7 | 71.2 | 75.6 |
| Qwen3.5-4B (step 844, one run; entry 10) | 60.4 | 59.5 | 76.8 | 82.1 |

Seed means of MAP abs: Cochrane 53.6 / 54.3 / 53.2 vs labels only 48.9 / 43.9 / 47.0. Every Cochrane seed beats
every labels-only seed on MAP (both label levels) and on content-level WSS@95%.

Mean of the 3 seeds per eval step:

| Step (epoch) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 100 (0.04) | 46.9 | 47.5 | 68.1 | 78.8 |
| 200 (0.09) | 50.3 | 52.4 | 68.9 | 79.4 |
| 300 (0.13) | 53.6 | 55.1 | 58.1 | 78.0 |
| 422 (0.18) | 56.0 | 57.5 | 66.9 | 81.3 |
| 633 (0.27) | 58.5 | 59.3 | 74.9 | 84.5 |
| 844 (0.36) | 57.0 | 57.5 | 70.5 | 82.5 |

- **Large gain on MAP, most at the content level:** +7.1 MAP abs, +12.2 MAP content, +5.1 WSS@95 content over
  labels only. The seeds agree closely (MAP abs 53.2–54.3), so the 0.8B model is also more stable.
- **Close to 4B at the end:** at steps 633–844, MAP 57.0–59.3 (4B: 60.4 / 59.5) and content-level WSS@95% 82.5–84.5
  (4B: 82.1). MAP is still rising or level at step 844; the run has seen a third of the data once.
- **Abstract-level WSS@95% is worse** (−3.3) and jumps between steps (single checkpoints down to 48.1 and 57.6; step
  300 mean 58.1). Likely cause: Cochrane labels are final decisions, so the model learns to rank records that pass
  abstract screening but fail on full text low; at the abstract level these count as includes and become the
  hardest ones at the end of the ranking. Confirmed in entry 19.
- **Caveats:** 0.36 epochs with a learning rate still at about 92% of the peak (the old schedule); content-level labels
  match Cochrane's final-decision labels better, which may favour the content level.

## 18. Cochrane for 1 epoch with the learning rate decaying to 0 (2026-11-21)

Runs via `runs/cochrane-1ep.sh`; outputs
`runs/Qwen3.5-0.8B__…__train-neg1__plus-cochrane-train_neg1__steps2344__warmup60__seed<1-3>/`.

**Only the schedule and length change** against entry 17: 2,344 steps (1 epoch of the 149,998 requests at batch 64)
instead of 844, and the cosine schedule runs over exactly these steps (`--schedule-steps 2344`), so the learning rate
reaches 0 at the end (recipe point 4). Same data, warmup 60, micro-batch 16 × 4, seeds 1–3. Val after steps 200, 422,
844, 1266, 1758, 2344. One seed takes about 2 h 45 min.

The eval steps differ from entry 17, so the mean over all steps is not comparable between the two. Compared below:
the last checkpoint of the new run (the one to report under the recipe, no step chosen on val) against the late steps
of the old one.

| Run set (0.8B unless noted; mean over 3 seeds) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| **Cochrane, 1 epoch, decay to 0: last step (2344)** | **58.6** | **61.4** | 67.3 | **84.6** |
| Cochrane, 1 epoch, decay to 0: all 6 steps | 55.4 | 58.0 | 67.2 | 82.4 |
| Cochrane, old schedule: steps 633/844 (entry 17) | 57.7 | 58.4 | 72.7 | 83.5 |
| Labels only: all 6 steps (entry 13) | 46.6 | 42.7 | 71.2 | 75.6 |
| Qwen3.5-4B: steps 422/844/1266 (one run; entry 10) | 58.8 | 57.5 | **76.8** | 82.7 |

Mean of the 3 seeds per eval step:

| Step (epoch) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 200 (0.09) | 49.9 | 51.5 | 65.0 | 79.7 |
| 422 (0.18) | 55.1 | 56.8 | 69.9 | 80.5 |
| 844 (0.36) | 54.2 | 56.8 | 69.3 | 82.6 |
| 1266 (0.54) | 57.2 | 61.5 | 64.3 | 82.6 |
| 1758 (0.75) | 57.4 | 60.1 | 67.5 | 84.3 |
| 2344 (1.00) | 58.6 | 61.4 | 67.3 | 84.6 |

Specificity at 95% recall (`tnr95`), last step: 75.3 abs, 92.2 content (4B, steps 422/844/1266: 85.8 / 90.4).

- **MAP at the 4B level:** the last checkpoint reaches 58.6 abs (4B 58.8) and 61.4 content (4B 57.5, zero-shot Jev
  59.5). The seeds agree (MAP abs at step 2344: 56.6 / 59.9 / 59.2).
- **The decaying learning rate works as intended:** MAP rises to the end and the run ends at its best, so the last
  checkpoint can be reported. Up to step 844 the two schedules are the same within noise (MAP abs 53.1 vs 54.4 at the
  shared steps 200/422/844); the gain comes from the second half.
- **Content level better than 4B:** WSS@95% 84.6 (4B 82.7), specificity at 95% recall 92.2 (4B 90.4).
- **Abstract-level WSS@95% does not improve with more training:** about 67, below the old schedule's late steps
  (72.7), labels only (71.2) and 4B (76.8). Longer training on Cochrane improves everything at the content level but
  not this; entry 19 shows why.

## 19. Why abstract-level WSS@95% drops with Cochrane: the missed includes (2026-11-21)

Analysis of the saved val scores only (no new runs), via
[scripts/missed_includes.py](scripts/missed_includes.py). Compared: entry 18 at step 2344 (3 seeds), 4B at step 844,
labels only at step 844 (3 seeds).

Of the 416 abstract-level includes in the val reviews, 147 (35%) were excluded after full text.

| Median P(include) | Abstract include, final exclude | Final include | Exclude |
|---|---|---|---|
| Qwen3.5-4B | 0.80 | 0.90 | 0.084 |
| 0.8B, Cochrane 1 epoch (entry 18) | **0.51** | 0.90 | 0.019 |
| 0.8B, labels only | 0.84 | 0.90 | 0.095 |

- **Real includes are unaffected** (0.90 for all three).
- **Records included at the abstract stage but excluded after full text are pushed down:** 16% get P < 0.1 from the
  Cochrane model, 5% from 4B. The model has learned Cochrane's final-decision labels and screens like a full-text
  reviewer; this is why the content level improves and the abstract level does not.

The gap comes from 4 of the 17 val reviews. Share of records to screen to reach 95% abstract-level recall (lower is
better):

| Review | Includes (of which final excludes) | 4B | Cochrane | Labels only |
|---|---|---|---|---|
| CD011380 (infant seborrhoeic dermatitis) | 8 (4) | 21% | **78%** | 59% |
| CD012120 (exercise in spinal muscular atrophy) | 7 (7) | 20% | **65%** | 41% |
| CD011436 (ultrasound-guided blocks in children) | 25 (6) | 19% | **52%** | 25% |
| CD010526 (liners under posterior composites) | 21 (13) | 7% | **28%** | 15% |

In three reviews the Cochrane model needs clearly less than 4B: CD005139 (33% vs 50%), CD008170 (16% vs 30%),
CD008018 (25% vs 35%).

In all four, the lowest-ranked includes are final excludes, and many break a criterion visible in the abstract:
- CD011380 (children up to 24 months): a dandruff shampoo trial in adults; Cochrane model P 0.01 (rank position 78%),
  4B 0.12.
- CD012120 (randomised trials): a case report on aquatic therapy (P 0.03 vs 0.13 for 4B); a whole-body vibration
  study (0.02 vs 0.57). All 7 abstract-level includes of this review are final excludes.
- CD011436: a paravertebral block vs spinal anaesthesia trial for hernia repair; P 0.01.

So the Cochrane model is often right by the review's criteria. The human screeners were generous at the abstract
stage ("when in doubt, include"), and abstract-level WSS@95% rewards that. For title/abstract screening the
abstract-level recall is what matters, so the generous behaviour should come back without losing the gains.

- **Caveats:** 17 val reviews and 4 of them cause the effect; CD012120 alone has only final-excluded abstract
  includes.
- **Next:** Cochrane + distillation (open question 17). The 4B model gives these borderline records about 0.8, so its
  scores in the target may pull them back up. A cheaper but untargeted alternative: a lower target for Cochrane
  includes (for example 0.9).

## 20. Order of review and record in the state: quality and throughput (2026-11-21)

Unsloth renders the state with sorted keys, so every model so far was trained and evaluated with the **record first**
(`{"record": …, "review": …}`). Two production scenarios would want different orders for vLLM prefix caching: screening
one review (the review is shared by all records, so review first) and matching incoming articles against many reviews
(the article is shared, so record first). Three checks, all with the 0.8B model and the best setup of entry 18
(SYNERGY+ and Cochrane, 1 epoch, learning rate decaying to 0), on the same val records.

### a. Trained record-first, scored review-first (no retraining)

Via [scripts/score_val_order.py](scripts/score_val_order.py) (`runs/order-test.sh`), seed 1, step 2344. Only the
top-level order changes; inner keys stay sorted. Scoring in the training order reproduces the saved val scores
(MAP 56.61 / 59.22 vs 56.63 / 59.18; bf16 rounding), so the script scores as training does.

| State order at scoring | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| Record first (as trained) | 56.6 | 59.2 | 69.1 | 83.4 |
| Review first | 31.7 | 30.7 | 58.4 | 64.0 |

- **The trained model depends on the order it was trained with.** Rank correlation between the two orders 0.11 overall
  (per review −0.42 to 0.62); median P(include) of excludes rises from 0.015 to 0.22. It still separates includes
  from excludes somewhat (random order: MAP 6.5, entry 12), but a model can only be served in its training order.

### b. vLLM throughput with prefix caching

Via `bench/bench_vllm.py` (`runs/bench-order.sh`), GPU 0, vLLM 0.34, merged 0.8B model, the 4,555 val records with an
abstract of the benchmark sample (about 1,100 tokens each). With the review first, 52% of all tokens are a review
prefix shared with other records (per review 342–1,370 tokens). Speed does not depend on the trained weights.

| State order | Prefix caching | Records/s |
|---|---|---|
| Record first | off | 132.0 |
| Record first | on | 126.9 |
| Review first | off | 129.9 |
| Review first | on | 126.0 |

- **No speedup:** prefix caching does not work for these models in vLLM 0.34. `ModelConfig.is_prefix_caching_supported`
  is False for pooling models with hybrid attention (Qwen3.5 mixes attention and linear-attention layers); enabling it
  by hand only logs a warning ("may cause the engine to crash or produce incorrect outputs") and saves nothing. vLLM
  supports prefix caching for hybrid models only when they generate text. Expected with a working cache: roughly
  1.6–2× for review-first (52% of tokens cached).

### c. Trained review-first

Via `--state-order review-first` in [scripts/train_decision_model.py](scripts/train_decision_model.py)
(`runs/review-first.sh`; GPU 0); outputs `runs/Qwen3.5-0.8B__…__plus-cochrane-train_neg1__steps2344__warmup60__review-first__seed1/`.
**Only the state order changes** (train and val); everything else as entry 18, seed 1. The script checks the order of
the first train and val input. The same 4 train requests are cut at 8,192 tokens as before (now the end of the
record instead of the end of the criteria).

| Run (seed 1) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| Record first, last step 2344 (entry 18) | **56.6** | **59.2** | **69.2** | **83.5** |
| Review first, last step 2344 | 55.3 | 58.8 | 67.1 | 81.3 |
| Record first, all 6 steps | **54.4** | **57.7** | 66.4 | 81.2 |
| Review first, all 6 steps | 52.8 | 54.8 | **67.8** | 81.2 |
| *Record first, seeds 1–3 at step 2344 (range)* | *56.6–59.9* | *59.2–63.1* | *65.4–69.2* | *83.5–85.8* |

Per step (review first / record first), MAP abs: 48.5 / 46.6, 51.1 / 55.4, 55.6 / 58.2, 51.4 / 53.8, 54.7 / 56.0,
55.3 / 56.6; WSS@95 abs: 66.8 / 64.6, 70.1 / 67.9, 71.1 / 66.8, 62.0 / 61.2, 69.9 / 69.0, 67.1 / 69.2.

- **The order makes little difference when the model is trained with it.** At the last step all differences are
  within single-seed noise (−0.4 to −2.2); the three record-first seeds alone differ by 3.3 MAP abs at step 2344.
- **Slight tendency against review-first:** lower on all four final metrics and 1.6 / 2.9 lower in MAP averaged over
  the steps; its final MAP abs (55.3) is just below the record-first seed range. Its WSS@95 abs advantage at steps
  200–1758 is gone at the end. More seeds would be needed to tell a 1–2 point effect from noise.
- **One seed per order.**

### Conclusion

- A model must be served in the order it was trained with (a); either order trains about equally well (c). So
  mixed-order training (random order per example) for both production scenarios is plausible, but untested.
- With vLLM 0.34 there is no throughput reason to change the order (b). Getting prefix caching to work for hybrid
  pooling models would need changes in vLLM; the score only uses the last tokens (question and options), which are
  never in the shared prefix, so it is possible in principle.
- Later runs keep the record first (default) unless both scenarios are served.

## 21. Slot-readout model for faster serving: architecture choice and a causal OneJev run (2026-11-21)

**Why:** entry 20b showed that the Clef joint-schema models cannot use vLLM's prefix cache, so the review is
re-encoded for every record. Goal: a model whose review prefix is computed once and shared by all articles of a
review, without articles influencing each other's scores.

### Why the Clef head blocks prefix caching

`ClefFlashForJointSchema` (what vLLM detects from `joint_head_config.json`, written by Unsloth's decision training)
pools all tokens (`tok_pooling_type="ALL"`): its head cross-attends over the final hidden state of every prompt token
and averages them over the question and option spans. A prefix-cache hit skips the prefix and never produces those
hidden states, and vLLM refuses prefix caching for hybrid pooling models. A next-token ("slot") readout only needs
the last token's logits, which the cache supports.

### Throughput (0.8B, GPU 0, the 4,555 val records with an abstract of `data/processed/bench/sample5000.jsonl`)

Reference: 246 articles/s. Untrained weights; speed does not depend on them.

| Setup | Articles see each other | Articles/s | vs 246/s |
|---|---|---|---|
| **Causal slot model (OneJev-0.8B) as plain generative Qwen3.5, vLLM 0.34 offline, review first, prefix cache, bf16 GDN state** | no | **246** | **1.00×** |
| Same model behind a vLLM 0.34 server (256 requests in flight; 512: 104/s) | no | 245 | 1.00× |
| Same, offline, prefix cache with fp32 GDN state (cache block 576 tokens instead of 320) | no | 194 | 0.79× |
| Same, offline, no prefix cache | no | 152 | 0.62× |
| `Qwen3_5ForSlotDecision` (block-bidirectional), vLLM main `c2fb5c5`, offline, bf16 state | no | 199 | 0.81× |
| `Qwen3_5ForSlotDecision`, its `/v1/systemone` server, 16 articles per request (1 per request: 80/s) | no | 197 | 0.80× |
| Clef model, k articles as k questions of one request (k = 4 / 8 / 16) | **yes** | 221 / 238 / 235 | 0.90–0.97× |
| Clef model (current Unsloth models), 1 article per request | no | 127–133 | 0.52–0.54× |

Scripts: `bench/bench_vllm_slot.py`, `bench/bench_slotdecision_offline.py`, `bench/bench_slot_server.py`,
`bench/bench_causal_server.py`, `bench/bench_vllm_multiq.py`; samples from `bench/make_slot_samples.py` and
`bench/make_multiq_samples.py`.

- **All gain comes from not re-encoding the review** (about 54% of all tokens; ceiling about 2.2×). Several
  articles per request computes nothing less than separate requests that share a cached prefix.
- **bf16 Gated DeltaNet state** (`mamba_ssm_cache_dtype="bfloat16"`) shrinks vLLM's cache block from 576 to 320
  tokens, so more of each review is reusable; scores unchanged (Spearman 0.996 against HF, as with fp32).
- **`Qwen3_5ForSlotDecision` costs about 20%** offline and via its server alike: forced Triton attention with block
  masks, no chunked prefill, and an extra prefill of the prefix per request.
- **vLLM main here is fragile:** the only build of current main targets CUDA 13.2, the driver supports 13.0; it runs
  only with `--limit-mm-per-prompt '{"image": 0, "video": 0}'` (the vision encoder's kernels do not load).

Agreement checks: causal slot model in vLLM 0.34 vs HF Spearman 0.996 (mean |Δp| 0.004); `Qwen3_5ForSlotDecision`
vs our packed HF forward (`scripts/slot_packed.py`) Spearman 0.998.

### Architectures compared

| | Clef (current) | Causal slot | `Qwen3_5ForSlotDecision` |
|---|---|---|---|
| Speed vs 246/s | 0.53× | **1.00×** | 0.81× |
| Screening quality | **measured** (MAP 55–59, entries 18/20c) | this entry | untested |
| vLLM | 0.34 | 0.34 (any engine that serves Qwen3.5) | main only |
| Mask | causal + all-token head | causal | prefix and question as bidirectional blocks (full-attention layers) |
| Training code | Unsloth | OneJev (Apache-2.0), unchanged | none public (Base Labs unreleased); ours |

Base Labs report +3.8 Decision Index points for block-bidirectional over causal at fixed data (not tested here).

### Training: one article per row vs packed

Packed training (`scripts/slot_packed.py`, `scripts/train_slot.py`: review once, each article continuing from a copy
of its state) computes the same model as one article per row (fp32: logits within 0.006, gradients 0.2% median
difference), but 30-step smoke tests on the same slot-layout data showed it is slower and much larger:

| Training (30 steps, GPU 0 alone) | s/step | Articles/s | Peak memory |
|---|---|---|---|
| **OneJev `train.sft`, one article per row** | **3.1** | **~22** | **37 GB** |
| Packed, 16 articles per forward | 4.1 | ~17 | 91 GB, then out of memory |

OneJev's own packed mode (`--share-prefix`) cannot be used for Qwen3.5: it crashes (4D mask passed to the GDN layers),
and with that patched, articles after the first see earlier ones through the GDN state (Δlogit 0.06–0.26).

Training one article per row does not limit serving: with the causal mask an article sees the review and itself in
both cases, so the model can later be served with many articles sharing one cached review.

### Decision and run

**Causal slot model, OneJev training code unchanged, one article per row** (`runs/onejev-slot.sh`; outputs
`runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/`): fastest serving (246/s), runs on the
installed vLLM, tested training code, about the same training time as Unsloth (about 1.8 h + scoring).

- Init OmniJev/OneJev-0.8B (revision `c02e305`, Apache-2.0); code OneJev commit `9bacd38` in `external/` (not committed).
- Data and schedule as entries 18/20c: same request set (SYNERGY+ and Cochrane, 149,998 train rows; 4 over 8,192
  tokens dropped), same 27,870 val records and metrics, 1 epoch, warmup 60 steps, cosine to 0, seed 1.
- Slot layout (`scripts/slot_format.py`, `scripts/to_onejev.py --layout slot`): state = the review, question = the
  include instruction + the record. Prompt = vLLM main's slot prompt byte for byte. Readout = softmax over the `A`/`B`
  logits at the last token.
- LoRA r16 / α16 / dropout 0 on all 186 linear projections; lr 2e-4; AdamW (0.9, 0.95), weight decay 0.01, clip 1.0;
  OneJev loss (cross-entropy + Brier) and augmentation (option order, state JSON compact or indented).
- Steps hold ≥ 64 rows (mean ~70): 2,114 steps. Scored at step 0 and every 423 steps; report the last.

**Differs from entry 20c in more than one factor** (initial weights, readout, loss, augmentation, layout), so this
compares model lines. A run from base Qwen3.5-0.8B would separate the effect of OneJev's pretraining.

Step 0 (no training), for orientation:

| Val, step 0 | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| BM25 (entry 9) | 16.4 | 16.8 | 41.3 | 50.1 |
| OneJev-0.8B, record in the state, causal | 14.5 | 12.2 | 36.9 | 38.8 |
| OneJev-0.8B, slot layout, block-bidirectional | 17.7 | 16.7 | 52.9 | 56.3 |
| OneJev-0.8B, slot layout, causal (this run) | 20.5 | 20.3 | 52.8 | 56.2 |

### Result (seed 1)

Val was scored inside the training process (`scripts/train_onejev.py`, restarted that way at 18:57) at steps 0, 423,
846, 1269, 1692 and 2114; run files converted to the Unsloth layout by `scripts/onejev_run_files.py`. Training took
2 h 36 min including the 6 val scorings (about 7.8 min each).

| Run (seed 1) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| Clef, review first (entry 20c), last step 2344 | 55.3 | 58.8 | **67.1** | 81.3 |
| **Causal slot, OneJev (this entry), last step 2114** | **58.4** | **59.2** | 64.3 | **81.4** |
| Clef, review first (entry 20c), mean of 6 steps | 52.8 | 54.8 | **67.8** | **81.2** |
| Causal slot, OneJev (this entry), mean of 5 steps | **55.4** | **56.9** | 66.7 | 80.9 |
| *Clef, record first (entry 18), last step, mean of 3 seeds* | *58.6* | *61.4* | *67.3* | *84.6* |

Eval steps differ: Clef 200, 422, 844, 1266, 1758, 2344; slot 423, 846, 1269, 1692, 2114 (both end at 1.0 epoch).
Per step, MAP abs / WSS@95 abs: 52.4 / 74.1, 50.4 / 63.9, 57.2 / 64.6, 58.5 / 66.4, 58.4 / 64.3.

- **MAP better than the Clef model with the same order:** +3.1 abs and +0.5 content at the last step, +2.6 / +2.1 over
  the steps; at the level of the record-first Clef seeds (entry 18, MAP abs 56.6–59.9).
- **Abstract-level WSS@95% somewhat lower** (−2.8 last step, −1.1 over the steps); content level the same. It peaked
  early (74.1 at step 423) and then fell, like the Cochrane runs of entries 17–19 (final-decision labels).
- **So the faster model (1.9× the Clef models in vLLM, entry 21 throughput) costs no quality on this seed.**
- **Caveats:** one seed (single checkpoints vary by about 4 MAP, entry 13); several factors changed at once (initial
  weights, readout, loss, augmentation, layout).

### Trained model in vLLM and the PubMed estimate

Final adapter merged with `scripts/export_onejev_merged.py`; the 5,000-record throughput sample of INFERENCE.md in
the training layout (`bench/make_slot_layout_samples.py`); vLLM 0.34 offline (`bench/bench_vllm_slot.py`), GPU 0
alone. Details in [INFERENCE.md](INFERENCE.md), section "Slot-readout model".

| Model (0.8B, 1 GPU) | rec/s, with abstract | rec/s, title only | Full PubMed, 1 review |
|---|---|---|---|
| Clef (INFERENCE.md, 2026-11-20) | 133 | 191 | 79 h |
| Slot model, no prefix cache | 152 | 239 | 68 h |
| **Slot model, prefix cache + bf16 GDN state** | **256** | **690** | **37 h** |

PubMed: 29.77M records with abstract, 11.70M title only (NCBI, 2026-11-20). Title-only records gain most because 89%
of their prompt is the shared review (57% with abstract).

On the 4,555 sample records with abstract, vLLM matches the training-time scores (Spearman 0.9993, mean |Δp| 0.0017;
MAP abs 67.0 in both), with and without the cache. The same records scored title only: MAP abs 51.9 / content 43.7
(with abstract 67.0 / 70.1), so PubMed's 11.7M records without abstract will be ranked noticeably worse.

### Conclusion

The switch was worth it on this evidence: about **2× the throughput** (PubMed 37 h instead of 79 h per review),
**equal or slightly better MAP**, a simpler serving path (plain generative Qwen3.5 in the released vLLM, no custom
head), and about the same training time (2 h 36 min). Costs: abstract-level WSS@95% 2.8 lower, Unsloth no longer
used (OneJev + `scripts/`), and only one seed so far.

Next (open questions 23–26): seeds 2–3 of this run to confirm the MAP lead; the same run from base Qwen3.5-0.8B to
separate OneJev's pretraining; then the block-bidirectional variant if more quality is needed.

## 22. OneJev-9B, causal slot model (2026-11-22)

Run via `runs/onejev9b-slot.sh`; output `runs/OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/`
(adapters at steps 423, 846, 1269, 1692 and the end). Open question 20, in the slot format of entry 21.

**Only the initial weights change** against entry 21: OmniJev/OneJev-9B (`da3299f`) instead of OneJev-0.8B. Same data
(SYNERGY+ and Cochrane, 149,998 rows), 1 epoch (2,114 steps of ≥ 64 rows), warmup, cosine to 0, LoRA r16/alpha16 on all
linear projections, lr 2e-4, OneJev loss (CE + Brier), seed 1. Gradient checkpointing on (off does not fit in 96 GB).
Training took **20.9 h** on GPU 0 (2.0 examples/s, about 27 s/step) plus 6 val scorings of about 47 min each.

| Step (epoch) | MAP abs | MAP content | WSS@95 abs | WSS@95 content | TNR@95 abs | TNR@95 content |
|---|---|---|---|---|---|---|
| 0 (base OneJev-9B) | 54.80 | 58.32 | 75.11 | 84.49 | 83.87 | 92.18 |
| 423 (0.2) | 65.09 | 66.11 | **74.88** | **87.50** | **83.38** | **95.30** |
| 846 (0.4) | 62.33 | 65.21 | 66.42 | 87.22 | 74.82 | 95.01 |
| 1269 (0.6) | **65.57** | **68.65** | 67.52 | 86.69 | 76.06 | 94.47 |
| 1692 (0.8) | 64.78 | 68.41 | 62.73 | 86.74 | 70.93 | 94.53 |
| 2114 (1.0) | 63.73 | 68.09 | 58.97 | 86.62 | 66.98 | 94.41 |
| *0.8B, entry 21, step 2114* | *58.41* | *59.24* | *64.34* | *81.36* | *72.21* | *88.93* |

"Content" here is the final (post-full-text) label of the val records, as in entries 9–21.

- **The 9B is the best model so far on the content level:** last step MAP content 68.1 (0.8B 59.2), WSS@95 content
  86.6 (0.8B 81.4). MAP abs +5.3 over the 0.8B.
- **Abstract-level WSS@95% falls steadily from step 423 on** (74.9 → 59.0), to below the untrained model (75.1), while
  MAP rises. Not instability but drift, with the mechanism of entry 19, faster at 9B. Median P(include) and share
  with P < 0.1 by group:

| Step | Abstract include, final exclude (147 records) | Final include | Exclude |
|---|---|---|---|
| 0 | 0.27 (2%) | 0.52 (0%) | 0.12 (37%) |
| 423 | 0.36 (22%) | 0.96 (2%) | 0.013 (88%) |
| 2114 | 0.26 (27%) | 0.93 (5%) | 0.012 (83%) |

  The 0.8B run of entry 21 shows the same pattern, weaker (abstract include, final exclude: 17% below 0.1 at the end).
- **Fixed cutoff p ≥ 0.5, last step** (mean over reviews): content level sensitivity 95.4, specificity 96.2, 93.5% of
  records skipped, but the weakest review keeps only 61.8% of its final includes (37 of 269 missed in total). Abstract
  level sensitivity 76.7 (base model 47.7). p ≥ 0.5 is not a safe stop rule.
- **Averaging the scores of checkpoints** (saved val scores, no new runs):

| Scores (9B, seed 1) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| last step (2114) | 63.73 | 68.09 | 58.97 | 86.62 |
| step 423 | 65.09 | 66.11 | **74.88** | **87.50** |
| mean of steps 423–2114 | **67.16** | **69.43** | 68.26 | 87.36 |
| mean of steps 0 and 2114 | 63.05 | 66.49 | 74.56 | 87.53 |

  Averaging gives the best MAP of any 9B score set but recovers only half of the abstract-level WSS@95%.
- **Tied scores.** P(include) comes from bf16 logits, so the 27,870 val records get only about 300 distinct values
  (step 423: 297). The official tie-break (record id) is arbitrary. Breaking ties in favour of / against the includes
  moves MAP abs by up to 3.4 points (step 423: 64.9–68.3) and WSS@95% by under 1. Part of the step-to-step MAP noise is
  this measurement artefact; the WSS@95% drift is not. Fix: compute the two slot logits in fp32 before the softmax.
- **Why CD008170 (hypertension, 12,320 records, 88 includes) has AP 8.4** (0.8B, entry 21): every include is in the
  top 21% of the ranking (half in the top 6%), but more than 1,100 records score ≥ 0.5. The top false positives are
  companion papers of the big hypertension trials (secondary analyses, design papers, observational follow-ups), with
  the review's drugs and population; the criteria that decide (double-blind, ≥ 6 months, first-line) are rarely in an
  abstract. A ranking problem among on-topic papers, not a topic problem.
- **Caveats:** one seed; the step-423 lead is chosen on val (by the recipe the last checkpoint is the one to report).

Two 0.8B runs against the drift were started and stopped after a few minutes for the CLEF adaptation of entry 23
(`runs/onejev-cochrane-fix.sh`: Cochrane negatives with target 0.2; Cochrane rows of a random third of the reviews;
data sets by [scripts/derive_onejev_set.py](scripts/derive_onejev_set.py)). No results.

## 23. Stage 2: adaptation on CLEF TAR val reviews, cross-fitted (2026-11-22)

Folds and data by [scripts/clef_crossfit.py](scripts/clef_crossfit.py) (`build`, `combine`); runs via
[runs/clef-crossfit.sh](runs/clef-crossfit.sh); outputs `runs/OneJev-0.8B-cochrane-slot__clef-cf3-f<k>[__tl0.5]__lr1e-4-ep2__seed<s>/`.

No training data so far comes from CLEF TAR (entry 17 removes every CLEF review and val/test paper from the Cochrane
set; SYNERGY+ has no Cochrane reviews). CLEF has what neither train source has: Cochrane-style criteria together with
title/abstract labels and real search results as negatives. The only interventional CLEF reviews are val (17 with
includes) and test (20), so the adaptation uses the val reviews, **cross-fitted** to stay zero-shot: the 17 val
reviews are split into 3 folds by review (balanced by includes: 139/138/139); fold k is adapted on the other two folds
and scores only its own reviews. Together the held-out scores cover all 27,870 val records once; no review's labels
influence its own scores. Test is not touched.

- **Start model:** the 0.8B slot model of entry 21 (final adapter, merged; scores 58.47 MAP abs vs 58.41 unmerged).
- **Adaptation rows per fold:** all abstract-level includes of the training folds plus 3 sampled negatives per include
  and review (about 1,110 rows, 277 includes; sampling seed 0, the same rows for every variant and seed).
- **Training:** new LoRA r16 on the merged model, lr 1e-4, 2 epochs (32 steps of 64 rows), warmup 10%, cosine to 0.
  About 2 min training per fold; scoring before (step 0) and after.
- **Variants:** binary abstract-level targets; and **three-level** (`__tl0.5`): final include 1, abstract include
  but final exclude 0.5, abstract exclude 0 (95 of the 1,108 rows of fold 0 change).

| Run (0.8B, 17 val reviews, held-out scores) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| before adaptation (entry 21) | 58.47 | **59.10** | 64.22 | 81.39 |
| **binary, mean of seeds 1–2** | **59.90** | 57.09 | **73.61** | **84.27** |
| binary, seed 1 / seed 2 | 61.34 / 58.45 | 58.41 / 55.76 | 73.47 / 73.74 | 84.41 / 84.13 |
| three-level, seed 1 | 60.45 | 59.02 | 72.24 | 84.02 |

TNR@95 (binary, mean of 2 seeds): 81.9 abs (before 72.1), 91.9 content (before 89.0).

Per fold (before → binary seed 1 / seed 2):

| Fold | MAP abs | WSS@95 abs | WSS@95 content |
|---|---|---|---|
| 0 (5 reviews) | 77.2 → 77.8 / 69.4 | 61.0 → 70.9 / 72.8 | 82.2 → 83.6 / 83.3 |
| 1 (5 reviews, incl. CD008170) | 42.6 → 43.6 / 43.1 | 65.3 → 70.0 / 70.5 | 85.1 → 87.5 / 87.9 |
| 2 (7 reviews) | 56.5 → 62.3 / 61.6 | 65.8 → 77.9 / 76.8 | 77.6 → 82.5 / 81.7 |

- **The workload saving comes back, robustly:** WSS@95% abs +9.4 (64 → 73.6), back at the level before Cochrane
  (labels only 71.2, 4B 76.8); content level +2.9. Every fold and both seeds improve; the two seeds differ by 0.3.
- **MAP does not move reliably:** seed 1 +2.9 abs, seed 2 ±0; content −2.0 on average. Seed 2 loses 8 MAP abs in fold
  0 alone (5 reviews, one with a single include). Stage 2 mainly lifts the lowest-ranked includes rather than
  reordering the top.
- **Three-level targets: no measurable difference** from binary with one seed (all within 1.3). Seed 2 was stopped
  after fold 0; seed 3 of both variants was not run.
- **Cheap:** about 2 min of training per fold for the 0.8B.
- **Caveats:** two seeds (binary), one (three-level). Fold models learn from 11–12 reviews; a final model adapted on
  all 17 should do somewhat better, but then has no val left, so the final number must come from test (once).
  Choosing settings on these folds uses up some of val's independence.

**9B** (`runs/clef-crossfit-9b.sh`; start model: entry 22 at **step 423**, merged — the best 9B checkpoint on
WSS@95% and TNR@95, chosen on val; the final-checkpoint attempt was stopped after a few minutes, `runs/_aborted/`). Same
folds, rows and recipe (binary, seed 1); gradient checkpointing on; only the held-out reviews scored after training,
"before" = entry 22's step-423 scores. GPU 1 was shared with another user's jobs (fold 1 took 83 min).

| Run (17 val reviews, held-out scores) | MAP abs | MAP content | WSS@95 abs | WSS@95 content | TNR@95 abs | TNR@95 content |
|---|---|---|---|---|---|---|
| 9B step 423, before | 65.09 | 66.11 | 74.88 | 87.50 | 83.38 | 95.30 |
| **9B step 423 + stage 2, seed 1** | **66.91** | **66.97** | **76.67** | **87.58** | **85.34** | **95.38** |
| Δ | +1.82 | +0.86 | +1.79 | +0.08 | +1.96 | +0.08 |
| 0.8B + stage 2, mean of 2 seeds | 59.90 | 57.09 | 73.61 | 84.27 | 81.9 | 91.9 |

Per fold, MAP abs / WSS@95 abs before → after: fold 0 69.3 / 72.0 → 69.8 / 75.8; fold 1 53.2 / 67.6 → 57.6 / 68.8;
fold 2 70.6 / 82.2 → 71.5 / 82.9.

- **The 9B gains less (+1.8 WSS@95% abs vs +9.4 for the 0.8B)** because step 423 has not yet drifted (entry 22):
  there is little abstract-level recall to recover. MAP rises a little at both levels, unlike the 0.8B.
- **The 9B after stage 2 is the best model so far** on every metric: +7 MAP abs, +10 MAP content, +3 WSS@95% abs,
  +3.3 content over the 0.8B after stage 2.
- **Caveats:** one seed; the start checkpoint was chosen on val, which flatters the 9B rows.

**Conclusion:** stage 2 on CLEF is the first fix for the abstract-level WSS@95% drop of the Cochrane runs (entries 17–22)
that works, at almost no cost. It does not raise MAP; for that, distillation from the 9B remains open (open question 17).

**9B (open question 30), 2026-11-23.** Same folds, rows and recipe (binary, seed 1, gradient checkpointing), starting
from the **step-423 checkpoint of entry 22** (best on WSS@95% and TNR@95, chosen on val), merged. Only scored after
training; "before" = entry 22's step-423 scores. Runs via [runs/clef-crossfit-9b.sh](runs/clef-crossfit-9b.sh); outputs
`runs/OneJev-9B-step423-cochrane-slot__clef-cf3-f<k>__lr1e-4-ep2__seed1/`. GPU 1 was shared with another user's jobs, so
folds took 35–83 min.

| Run (17 val reviews, held-out scores) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| 9B step 423, before stage 2 (entry 22) | 65.09 | 66.11 | 74.88 | 87.50 |
| **9B step 423 + stage 2 on val, seed 1** | **66.91** | **66.97** | **76.67** | **87.58** |
| 0.8B + stage 2 on val, mean of 2 seeds | 59.90 | 57.09 | 73.61 | 84.27 |

TNR@95: 85.3 abs, 95.4 content (before 83.4 / 95.3).

- **Smaller gains at 9B** (+1.8 MAP abs, +0.9 content, +1.8 WSS@95% abs): step 423 is already generous at the
  abstract level, so there is less to recover. Per fold: WSS@95% abs +3.9 / +1.2 / +0.8, MAP abs +0.5 / +4.4 / +0.9.
- **The 9B stays ahead of the 0.8B after stage 2 on every metric** (+7.0 MAP abs, +9.9 content, +3.1 WSS@95% abs,
  +3.3 content). On fold 0 alone the 0.8B looked better on MAP; that came from a single include in CD010019 (rank 1 vs 2).
- Caveat: two factors differ from the 0.8B comparison (size and a checkpoint chosen on val); one seed.

## 24. Search without a Boolean query: LitSense seeds and PubMed similar articles, no model (2026-11-22)

Script: [scripts/expansion_val.py](scripts/expansion_val.py) (`seeds`, `reach`); outputs
`results/expansion_val/seeds.jsonl`, `reach.jsonl`; raw LitSense responses in `data/raw/expansion_val/` (not committed).
**API only, no model scores.** Design: paper/NOTES.md, "Experiment: search without a Boolean query".

**Setup:** the 17 val reviews. Seeds = PMIDs of the LitSense 2.0 passages API (top 100 passages per query, rerank on;
queried 2026-11-22) for four queries per review: review title, *Objectives*, *Types of participants*, *Types of
interventions* (CLEF Task 1 criteria XML, cut at 1,000 characters). Every candidate must have a PubMed Entrez date in
the entry-date range of the review's CLEF Boolean query (`ED=start-end`). 1 hop = the top 50 PubMed similar articles
(`elink pubmed_pubmed`) of every date-valid seed, date-limited, plus the seeds. Recall against the CLEF val qrels,
which only cover the Boolean candidate set.

| | Candidates per review (mean) | In Boolean set (total) | Recall abs, macro (pooled) | Recall content, macro |
|---|---|---|---|---|
| Boolean candidate set (CLEF) | 1,639 | 27,870 | 100 (100) | 100 |
| LitSense seeds, date-valid | 133 | 353 | 16.5 (41 of 416) | 22.8 |
| Seeds + 1 hop of similar articles | 3,401 | 4,769 | **67.9** (244 of 416) | **70.9** |

- **LitSense alone finds few includes.** 59% of the 5,486 raw hits are outside the date range (mostly newer); of the
  rest, 16% of the abstract-level includes. Title and objectives queries do best (9.5 and 9.8% macro recall each),
  participants almost nothing (0.1%).
- **One hop of similar articles multiplies recall by four:** 68% macro abstract-level recall from about 3,400 unscreened
  candidates per review (about 2× the Boolean set; summed 57,819 vs 27,870). 7 of 17 reviews reach ≥ 86%, four reach
  100%.
- **Failures:** CD008170 (5%; 12,320 Boolean records, 88 includes; also hard for every model, entry 9) and CD012521
  (0 of 2 includes); CD007868 40%, CD012347 50%.
- Most 1-hop candidates are outside the Boolean set (4,769 of 57,819 inside); they are unjudged, not negatives.
- **Not yet measured:** model-guided expansion and its stopping rule, includes outside the Boolean set (Cochrane
  included studies).

**2 hops, unguided (2026-11-23; `reach2`, outputs `results/expansion_val/reach2.jsonl`, `reach2.log`).** The top 50
similar articles of every 1-hop candidate (57,819 expanded, all cached), date-limited as above (765,759 raw 2-hop
articles dated by esummary).

| | Candidates per review (mean) | Total | Recall abs, macro | Recall content, macro |
|---|---|---|---|---|
| Boolean candidate set (CLEF) | 1,639 | 27,870 | 100 | 100 |
| Seeds + 1 hop | 3,401 | 57,819 | 67.9 | 70.9 |
| **Seeds + 2 hops** | **44,417** | **755,086** | **87.4** | **88.8** |

- **The second hop brings recall to 87% at 27× the Boolean set.** 9 of 17 reviews reach 100% abstract-level recall
  (CD007868, CD012223, CD012347 new), CD005139 97% (112 includes), CD011436 and CD012930 96%.
- **Still weak:** CD008170 68% (from 5%), CD006715 77%, CD010355 78%, CD012521 0 of 2: its includes are in no
  seed's 2-hop neighbourhood, so the seeds are the problem, not the expansion.
- **The date filter costs one include:** CD006715 (range from 2012) has an include with Entrez date 2011-08; without
  the filter its recall is 85% (macro 87.8 abs, 89.5 content).
- 2-hop candidates per review range from 13k (CD006715) to 85k (CD010355); at the measured 256 records/s
  (entry 21) about 3 min of screening per review on one GPU, against about 37 h for all of PubMed.

**3 hops, unguided (2026-11-23; `reach3`, outputs `results/expansion_val/reach3.jsonl`, `reach3.log`).** The top 50
similar articles of all 684,252 2-hop articles. Recall is exact; the date-valid candidate count is estimated from a
random sample of 2,000 new articles per review (esummary). The script does not date-filter the recall set, so it counts
the one CD006715 include outside the date range (above); the table removes it.

| | Candidates per review (mean) | × Boolean | Recall abs, macro | Recall content, macro |
|---|---|---|---|---|
| Boolean candidate set (CLEF) | 1,639 | 1 | 100 | 100 |
| Seeds + 1 hop | 3,401 | 2 | 67.9 | 70.9 |
| Seeds + 2 hops | 44,417 | 27 | 87.4 | 88.8 |
| **Seeds + 3 hops** | **~448,000** (est.) | **274** | **95.9** | **92.9** |

- **The third hop closes most of the gap:** 13 of 17 reviews at 100% abstract-level recall; CD008170 68 → 98%,
  CD010355 78 → 100%, CD011380 88 → 100%, CD012120 86 → 100%. Left: CD005139 99%, CD006715 85% (date filter),
  CD012521 1 of 2.
- **At 10× the 2-hop cost:** about 448k date-valid candidates per review (87k–905k), about 29 min of 0.8B screening
  per review at 256 records/s, against about 37 h for all of PubMed. Unguided expansion reaches the 95% recall
  target only at 3 hops; a model-guided third hop (expand only high-scoring articles) is the obvious next step.
- Reachability is a ceiling, not system recall: end-to-end recall = reachability × the model's recall at its
  threshold, on labels that only cover the Boolean set.

## 25. Stage 2 on CLEF TAR 2018 DTA training topics instead of the val reviews (2026-11-23)

Data by [scripts/build_clef_dta_adapt.py](scripts/build_clef_dta_adapt.py) from a sparse clone of
github.com/CLEF-TAR/tar (`data/raw/clef_tar_repo/`, not committed); run via [runs/clef-dta-adapt.sh](runs/clef-dta-adapt.sh)
(GPU 0 with the user's permission, `gemma4` vLLM container stopped 00:40–00:57 and restarted); output
`runs/OneJev-0.8B-cochrane-slot__clefdta2018train__lr1e-4-ep1__seed1/`.

Entry 23 adapts on the val reviews themselves and needs cross-fitting. Earlier CLEF years offer the same kind of data
outside val: CLEF TAR 2017/2018 are **Cochrane DTA reviews** (diagnostic test accuracy) with abstract- and
content-level qrels and the Boolean search results as candidates. **Adaptation set:** the 42 topics of 2018 Task 2
*Training* (= the reliable 2017 topics); the 36 with Cochrane criteria in `data/processed/cochrane_criteria.jsonl` (6
without are left out). Criteria rendered "<section>: <text>" like the val criteria (DTA sections: types of studies,
participants, index tests, target conditions, reference standards). Rows: every abstract-level include plus 3 sampled
excludes per include and review; sampled records without abstract left out (932) → **8,420 rows, 2,195 includes**.
**Leakage guard:** no topic is a 2019 val/test review or in the Cochrane train set (asserted); 1,131 candidate papers
that are records of 2019 val/test reviews are removed. **The 30 topics of 2018 Task 2 *Testing* are not read** and
stay a held-out test (now new reviews of a type seen in stage 2; only 2019 qualitative and prognosis stay unseen types).

**Run:** start model and recipe as entry 23 (0.8B slot model of entry 21, merged; new LoRA r16, lr 1e-4, warmup 10%,
cosine to 0, binary targets), but **1 epoch of 8,420 rows (120 steps) instead of 2 epochs of ~1,110 rows (32 steps)**:
data and length change together. All 17 val reviews scored once at the end; no cross-fitting needed.

| Run (0.8B, 17 val reviews) | MAP abs | MAP content | WSS@95 abs | WSS@95 content |
|---|---|---|---|---|
| before stage 2 (entry 21) | 58.47 | **59.10** | 64.22 | 81.39 |
| stage 2 on val, cross-fitted, mean of 2 seeds (entry 23) | **59.90** | 57.09 | **73.61** | 84.27 |
| **stage 2 on CLEF 2018 DTA train topics, seed 1** | 59.61 | 57.44 | 73.45 | **85.17** |

TNR@95: 81.7 abs, 92.9 content (entry 23: 81.9 / 91.9; before 72.1 / 89.0).

Median P(include) per val group (share with P < 0.1):

| | Abstract include, final exclude | Final include | Exclude |
|---|---|---|---|
| before (entry 21) | 0.50 (17%) | 0.87 (2%) | 0.023 (79%) |
| stage 2, DTA | 0.67 (11%) | 0.89 (2%) | 0.008 (81%) |
| stage 2, val cross-fit (seed 1) | 0.68 (12%) | 0.89 (2%) | 0.008 (79%) |

- **The DTA reviews work as well as the val reviews themselves:** +9.2 WSS@95% abs, +3.8 content; the same effect
  on the borderline records (pushed up) and the excludes (pushed down), real includes unchanged.
- **The review type matters little.** What transfers is the generous abstract-stage standard and real search
  results as negatives, not the diagnostic topic.
- **Better for the method:** val is never trained on, so it stays clean for every later decision, and the final
  model adapts once (no fold models).
- MAP content −1.7, as in entry 23.
- **Caveats:** one seed; data and number of steps changed together.

**Decision (2026-11-23, user):** stage 2 uses the CLEF 2018 DTA training topics (paper/NOTES.md, Decisions). Queued
(`runs/kd-9bdta-queue.sh`, GPU 1, seed 1): the same stage 2 for the 9B (step 423), then the adapted 9B as teacher for
an 0.8B and then a 4B student (open question 32).

**9B** (step 1 of that queue; output `runs/OneJev-9B-step423__clefdta2018train__lr1e-4-ep1__seed1/`, 01:28–05:45 on a
GPU 1 shared with another user's jobs, 77 s/step): entry 22 step 423 (merged; chosen on val) + the same DTA stage 2
(120 steps, gradient checkpointing), all 17 val reviews scored at the end.

| Run (17 val reviews) | MAP abs | MAP content | WSS@95 abs | WSS@95 content | TNR@95 abs | TNR@95 content |
|---|---|---|---|---|---|---|
| 9B step 423, before | 65.09 | 66.11 | 74.88 | 87.50 | 83.38 | 95.30 |
| 9B + stage 2 on val, cross-fitted (entry 23) | 66.91 | 66.97 | 76.67 | 87.58 | 85.34 | 95.38 |
| **9B + stage 2 on DTA, seed 1** | **68.72** | **70.20** | **80.20** | **88.06** | **89.23** | **95.87** |
| 0.8B + stage 2 on DTA (above) | 59.61 | 57.44 | 73.45 | 85.17 | 81.74 | 92.86 |

- **For the 9B the DTA stage 2 is clearly better than the val cross-fit:** +3.6 MAP abs, +4.1 MAP content, +5.3
  WSS@95% abs over the step-423 start, against +1.8 / +0.9 / +1.8. The best model so far on every metric. Likely the
  4× more data (36 reviews vs 11–12 per fold) and 120 vs 32 steps; one seed, so not separated.
- This model is the teacher of open question 32.

## Recipe for later decision-model runs (decided 2026-11-20)

These are fixed for all later runs unless a run tests one of them:

1. **Warmup** over the first 60 steps (entry 13; prevents the collapse of entry 11).
2. **All 92 train reviews**, including those with only final labels (entry 14).
3. **Distillation from Qwen3.5-4B**, target 0.5 × label + 0.5 × teacher score (entry 15).
4. **Learning rate decays to zero at the last step** (`--schedule-steps` = `--max-steps`), and **training stops after
   about 1–1.5 epochs** (422–633 steps of the 92 reviews). The last checkpoint is then the one to report, with no step
   chosen on val (entry 15). Not yet run: the first run with this schedule also checks that it does not cost MAP.
5. **Compare run sets by the mean over seeds (3) and eval steps**, never by one best checkpoint (entry 13). Save
   checkpoints.
6. Keep the val records, request set and metrics fixed so runs stay comparable.

Update 2026-11-21:
- **Cochrane training data** (entries 17–18) helps more than any of the above and is the current best 0.8B setup:
  SYNERGY+ and Cochrane, 1 epoch (2,344 steps), learning rate decaying to 0, report the last checkpoint. Not yet decided
  whether it becomes part of the recipe, because of its weaker abstract-level WSS@95% (entry 19).
- **Point 4 confirmed** with Cochrane: the decaying schedule ends at the best checkpoint and costs no MAP (entry 18).
  The step counts in point 4 refer to the 92 reviews alone; with Cochrane one epoch is 2,344 steps.
- **Point 3 is not yet combined with Cochrane** (open question 17).

Update 2026-11-22:
- **Stage 2 on CLEF val reviews, cross-fitted** (entry 23): +9 WSS@95% abs, +3 content for about 2 min of training.
  Candidate for the recipe once the 9B check (open question 30) is in. Binary targets (three-level gave no gain).

Update 2026-11-23:
- **Stage 2 = 1 epoch on the CLEF TAR 2018 DTA training topics** (entry 25): as good as the val cross-fit, and val
  stays clean. Recipe: new LoRA r16 on the merged stage-1 model, lr 1e-4, warmup 10%, cosine to 0, binary
  abstract-level targets, all includes + 3 negatives per include.

## Open questions / next runs

1. **Fix the split-questions notebook:** its saved tables compare against the one-question and
   criteria-in-state runs, which exist only for the subset; on the held-out reviews those columns
   are wrong. Compare against entries 1 and 3 instead (free).
2. **Combination:** title + abstract without results in the state, plus the split questions without
   outcomes as a second signal. Tests whether the review description (good top of the ranking) and
   per-section questions (good end of the ranking) add up. Subset first.
3. **Title vs research questions:** full-text criteria + title only, to see which of the two
   carries the 4–5 MAP in entry 5. Subset, about $0.23.
4. **Review abstract without *Selection criteria*.** Tests whether Jev needs criteria at all when
   it has a short description of the review.
5. **Review title only** (README plan). Lower bound for review information.
6. **Full-text criteria on CD012069 alone** (about $0.35): does fixing LGAR's omission recover the
   84 RCT includes?
7. Records without an abstract are ranked lower with the review abstract; a record-information
   experiment could address this.
8. ~~Stable start for the decision models~~: done, warmup 60 steps prevents the collapse; seeds vary by about 4 MAP
   (entry 13).
9. **Does the trained model use the criteria?** Answered for 4B: yes (entry 12). Still open: the 0.8B model (needs
   a retrained run with checkpoints saved), and whether finer criteria within a topic are applied (change one
   criterion, keep the topic).
10. Optional for entry 11: a second 46-review subset (k46-s2) to see how much the result depends on which reviews
    were picked; the 12- and 23-review points only if more reviews ever show a gain.
11. ~~Label-smoothing control for entry 15~~: done, softer targets alone do not help (entry 16).
12. **First run with the new recipe** (decaying learning rate, stop at about 1–1.5 epochs, distillation; see "Recipe
    for later decision-model runs").
13. **Better teachers:** teacher weight 1.0; or two 4B teachers trained on disjoint halves of the train reviews, each
    scoring the half it never saw (more informative targets; about 4.5 h extra).
14. **Weight averaging:** average the LoRA weights of several checkpoints of one run into one model, to get part of
    the score-averaging gain of entry 13 without running several models.
15. **Full text for the final-label reviews:** give the full text in the input where the label is the final decision,
    so label and input match (entry 14). Needs open-access full texts; first check their coverage.
16. ~~Cochrane for longer, learning rate decaying to 0~~: done, MAP at the 4B level (entry 18).
17. **Cochrane + distillation (next):** the 4B model scores the 123k Cochrane records (about 2 h), then 3 seeds as in
    entry 18 with target 0.5 × label + 0.5 × 4B score (about 2 h 45 min each). Aims at the weaker abstract-level
    WSS@95% (entry 19).
18. ~~Why abstract-level WSS@95% drops with Cochrane~~: done, the final-decision labels (entry 19).
19. **4B with Cochrane:** if the 0.8B gain holds, the 4B model (and the teacher) may gain as well.
20. ~~9B ceiling run~~: done with OneJev-9B in the slot format (entry 22). The Qwen3.5-9B variant in
    `runs/qwen9b-cochrane.sh` was not run.
21. **Mixed-order training** (random state order per example) for serving both scenarios of entry 20; evaluate in both
    orders against the single-order runs.
22. ~~Prefix caching for hybrid pooling models in vLLM~~: sidestepped with a slot-readout model that caches in
    vLLM 0.34 (entry 21, 1.9× the Clef models).
23. **Block-bidirectional slot model** (`Qwen3_5ForSlotDecision`) with the same setup as entry 21, if the causal one
    holds up: needs a block mask in training (OneJev patch or `scripts/train_slot.py`) and vLLM main.
24. **Causal slot model from base Qwen3.5-0.8B**: separates OneJev's pretraining from the readout change in entry 21.
25. **Seeds 2 and 3 of entry 21** (`runs/onejev-slot.sh` with `--seed 2/3`, about 2.6 h each): the MAP lead over
    Clef (+3.1 abs) is within single-checkpoint noise until then.
26. **Title-only records** (11.7M in PubMed): the slot model loses 15 MAP abs without the abstract (entry 21). Training
    with some title-only copies of the train records may help.
27. **fp32 slot logits for scoring** (entry 22): bf16 logits leave about 300 distinct scores on 27,870 records; ties
    move MAP by up to 3.4. Rescore saved adapters before comparing small differences.
28. **9B as teacher** (open question 17 with a better teacher): step 423 of entry 22 is the best 9B checkpoint on
    every metric and has seen only 20% of the train rows. Score the 150k train rows with it, then distil the 0.8B.
29. **How many of the 147 abstract-include / final-exclude val records are excludable from the abstract?** Annotate
    (manual or LLM, checked on a sample). Decides whether content-level labels should be the main target.
30. **Stage 2 for the 9B** (entry 23 on the 9B of entry 22, binary targets): started 2026-11-22 from the step-423
    checkpoint (best of entry 22 on WSS@95% and TNR@95 at both levels; chosen on val), `runs/clef-crossfit-9b.sh`.
31. **Full texts:** `scripts/fetch_fulltext.py --subset core` restarted 2026-11-22 after a crash (non-UTF-8 redirect);
    Europe PMC answers HTTP 500 for about half the papers, retried later with `--retry-europepmc`. Unused key:
    `WILEY_TDM_TOKEN` (Wiley TDM API for subscribed papers).
32. **9B teacher after DTA stage 2, then distillation** (queued 2026-11-23, `runs/kd-9bdta-queue.sh`, GPU 1, seed 1):
    9B step 423 + stage 2 on the DTA topics (entry 25) → scores all 149,998 train rows (it saw no val/test labels, so
    the students stay zero-shot) → targets 0.5 × label + 0.5 × teacher → OneJev-0.8B student, then OneJev-4B student,
    both with the entry-21 recipe. Stage 2 for the students is not queued yet.
