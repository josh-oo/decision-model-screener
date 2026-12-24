# Findings

Running record of the experiments: what was run, on which data, what came out, and what it means.
Newest entry at the bottom. Numbers are computed from the response caches in `results/`.

## Summary so far (2026-12-03)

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
22. **Official CLEF TAR 2019 runs, scored on our test records (entry 26):** the best zero-shot run (Sheffield,
    Log-likelihood) reproduces the published 29.3 MAP abs (content 27.2). The active-learning runs that use the
    review's labels (Amsterdam) reach 56.7–59.7 MAP abs but about 50 WSS@95%; they go in a separate group.
23. **Zero-shot MedCPT (entry 27):** cross-encoder 31.5 / 23.5 and bi-encoder 33.3 / 23.2 MAP on test (val 25.7 and
    30.4 abs), about 10 above BM25 and about 25 below the LLM systems. With the selection criteria instead of the title
    (article encoder on both sides) it gets worse (test 23.5 / 15.9).
24. **LGAR reproduced on our test records (entry 28):** MAP 56.8 abstract level, exactly as published, for $26.92 via
    OpenRouter. New content-level result: 50.8 MAP, 9.9 below Jev with the same review information (CI −15.7 to −4.1);
    WSS@95% level with Jev at both label levels.
24. **Distillation from the 9B + DTA teacher (entry 28, 1 seed each):** the 0.8B student reaches MAP 61.5 / 60.4
    (+6.0 / +3.7 over the same data without distillation), the 4B student 63.5 / 66.4 and the teacher's content-level
    WSS@95% (88.0 vs 88.1). Not yet combined with a DTA stage 2 for the student.
25. **Training data ablation (entry 29, 0.8B, 3 seeds):** Cochrane → DTA is as good as SYNERGY+ + Cochrane → DTA
    (MAP 59.7 / 57.4 vs 59.8 / 56.9; paired CIs around 0), so **SYNERGY+ is dropped from training**. DTA alone gives
    41.7 MAP abs, SYNERGY+ → DTA (public data only) 51.3. SYNERGY+ helps only without DTA: both supply abstract-level
    labels, and DTA does it better.
26. **Dense MedCPT retrieval over all of PubMed beats the similar-articles graph at every budget (entry 30, no
    model).** Over our embeddings of 40M records (date-limited), a hypothetical included-study abstract written from
    the selection criteria (HyDE) puts about 90% of the abstract-level includes in the top ~3,400 per review (graph
    68%) and about 99% in the top ~44k (graph 87%; 14–15 of 17 reviews at 100%). The review title alone is close
    behind (87 / 98%). Opus 5.5 vs Llama-3.3-70B as generator: no clear difference. Search takes about 20 s.
27. **Dense search + 0.8B screening, pilot on one val review (entry 31, CD005139, Cochrane → DTA 0.8B, PyTorch):** the
    top 40k dense candidates hold all 112 abstract-level includes; with unjudged records counted as irrelevant, 95%
    recall needs about 1.9k reads vs 1.0k when the same model ranks the Boolean set. On judged records alone the
    ranking is as good (917 reads); the top unjudged records are mostly near-misses, and 2 kept records are
    title/abstract-relevant per the Cochrane reference lists (missed by the Boolean search). 80 rec/s in PyTorch.

28. **Selection criteria optimized with GEPA for a review without fixed criteria (entry 32, pilot):** starting from
    criteria written from the reviewers' screening questions, 10 GEPA proposals (Sonnet 5.5, $0.33) scored by the
    0.8B model raise sensitivity at P ≥ 0.5 from 29.5% to 86.3% (specificity 99.5 → 97.2) and TNR@95% from 74.5 to
    93.9 on the next search update (u7, scored once), as on val. Criteria in gepa/criteria/.
29. **Stage-2 ratio 1:1 instead of 1:3 does not help (entry 33, 0.8B, 3 seeds):** ranking unchanged (MAP abs +0.3,
    WSS@95% abs −1.0, CIs include 0), probabilities higher everywhere (mean P 0.16 vs 0.11 at 1.5% includes; ECE
    0.15 vs 0.09) with the same slope. A constant prior correction from the training ratio removes most of the
    miscalibration of both (ECE ≈ 0.003, simulated on cached scores). Keep 1:3.
30. **OneJev 1.6 is a better untuned screener but no better after training (entry 34, 0.8B, 3 seeds):** zero-shot
    WSS@95% +6 abs / +10 content (CIs exclude 0); after Cochrane → DTA every difference is within ±1 (MAP +0.5 / +0.9,
    CIs include 0). The training data, not the base release, sets the quality. Staying on 1.0 costs nothing.
31. **Stage 2 at the natural include share (1.46%) does not help (entry 35, 3 seeds):** 19× the steps; MAP abs −0.3,
    content −3.0 [−6.0, −0.3], WSS@95% abs +1.6 (CI includes 0) against 1:3. Over 1:1 / 1:3 / natural, more excludes
    trade content-level MAP for abstract-level WSS@95%, all within a few points.
32. **Probabilities: calibrated across reviews after a prior-shift correction, not within a review (entry 36).** The
    training ratio shifts every logit by the prior offset (slope ≈ 1); one constant from the training include share
    gives 1:3 O/E 0.97, ECE 0.002 at abstract level (natural-share training: O/E 0.40), ranking unchanged. Per review
    the include rate is off by about 2× either way and no per-review prior correction fixes it (true share: ×2.1 →
    ×1.8; EM fails). Include counts are about 20× over-dispersed against independent Bernoulli decisions, so ΣP is no
    per-review estimate of the includes.
33. **Stage 2 on the cleaned official DTA dev set (71 topics, 3× the includes): 1:1 = 1:3; both ≥ the old 36-topic
    data (entry 37).** 1:1 − 1:3: MAP abs −0.2 [−1.1, +0.7], content +0.6 [−0.3, +1.6]; new 1:3 vs old release 1:3:
    +1.8 MAP abs [+0.3, +3.5], content −0.5 (several factors). Both calibrated after the prior-shift correction (O/E
    abs 1.09 / 0.87). Decision (user, 2026-11-26): stage 2 = 71 topics at 1:1 (same ranking, half the steps).
34. **Cochrane pretraining is still needed with the larger stage 2 (entry 38, 3 seeds):** without it, MAP abs −15.0
    [−21.9, −7.9], MAP content −16.7 [−24.8, −8.6], WSS@95% content −10.0 (stage 2 = 71 topics, 1:3). 3× the stage-2
    data narrows the gap only slightly (entry 29: −18 MAP abs on 36 topics).
35. **Jev scores are noisy from call to call; several records per call change them no more than that (entry 39, one
    test review, 195 records):** the same request twice gives a different score for 37% of the records (max 0.09,
    Spearman 0.98); 8 records per call differs from 1 per call by the same amount (Spearman 0.985, AP 79.8 vs
    80.5 / 80.9). Batching would cut a Jev run's cost by about 65%.
36. **Our models vs zero-shot Jev with the same request, test (entry 40, $3.19):** Jev 53.8 / 62.0 MAP (abs / content).
    4B +11.6 / +8.2 and 9B +14.4 / +8.8 MAP (CIs exclude 0); 0.8B +5.3 abs (CI includes 0), +7.8 WSS@95% abs, level
    at content level (−3.9 MAP, CI includes 0).
37. **Fine-tuning is needed at every size (entry 41, test once):** untrained OneJev 1.0 vs fine-tuned, MAP abs 0.8B
    20.7 → 59.1, 4B 45.9 → 65.4, 9B 54.1 → 68.2 (CIs exclude 0, 19–20 of 20 reviews better). The fine-tuned 0.8B
    beats the untrained 9B at the abstract level. On the 11 other review types the gain is smaller (9B +4.7, CI
    includes 0).
38. **Jev and LGAR on all 31 CLEF TAR 2019 test reviews; by review type (entry 42, $2.12 + $25.69):** over all 31,
    MAP abs LGAR 49.7, Jev 50.1, 0.8B 53.2, 4B 58.1, 9B 60.2. On DTA (8; our stage 2 trains on other DTA reviews) our
    models beat both on WSS@95% (+8 to +10 abs, CIs exclude 0) and LGAR on MAP abs (+10 to +12, 8/8), and are level
    with Jev on MAP. Qualitative (2) and prognosis (1) are too few to rank.
39. **Search without a Boolean query matches the Boolean setting on recall (entry 43, frozen, test once, 3 seeds):**
    Llama HyDE → MedCPT top 50k over PubMed → final 0.8B. The top 50k hold 98.3 / 99.9% of the test includes (abs /
    content); at the val-fitted threshold sensitivity is 91.4 / 96.9 vs 91.0 / 96.8 on the Boolean set. It keeps
    1,437 records per review vs 308, 80% of them unjudged (counted as irrelevant, so a worst case); on judged records
    the ranking is the same (reads for 95%: 167 vs 172). 50k records take about 3 min per review. Only 1.1% of the
    kept unjudged records are confirmed relevant by the Cochrane reference lists (a floor). **The 9B (one seed)**
    needs a median 366 reads for 95% vs 1,053 (14 of 18 reviews fewer) and keeps 999 records at 92.6 / 98.4
    sensitivity; 100k candidates instead of 50k add +0.7 points for +25% records, so K = 50k stays.
40. **Zero-shot Qwen baselines of our smallest size are far behind the fine-tuned 0.8B (entry 44, test once):** on
    all 31 test reviews, MAP abs Qwen3-Reranker-0.6B 28.0, Qwen3.5-0.8B prompted 16.9 vs fine-tuned 0.8B 53.2
    (+25.2 and +36.3, CIs exclude 0, 31/31 reviews). The prompted base says yes to 94% of records. Prompted 4B/9B
    dropped (user, 2026-11-29); Reranker-4B zero-shot: entry 46.
42. **Continued-adapter models on test, and the fine-tuned reranker (entry 46, test once):** the retrained 0.8B (3 seeds)
    / 4B / 9B are within ±0.6 of the old models on test (MAP abs 53.6 / 58.6 / 60.7). Qwen3-Reranker-0.6B fine-tuned
    with the same recipe (3 seeds) ties our 0.8B on val but is **4.1 MAP abs below on test** [−6.7, −1.7] (22/31
    reviews), at 1.45× the speed (423 vs 290 rec/s). Zero-shot Reranker-4B: 43.5.
43. **Threshold fixed in advance on val (entries 47, 65, 67; macro rule since 2026-12-09, test evaluated twice):** the
    highest score at which the val reviews keep 95% of their includes on average. The 0.8B keeps 98.0% of the
    content-level and 94.2% of the abstract-level includes per review while removing 76.1% of the records (4B/9B:
    ~99% content, 94.0/94.9% abstract, ~80% removed); 12–13 of 31 reviews fall below 95% at the abstract level.
    Specificity 79–83%, precision 21–26% (abstract level; base rate 5.6%). The pooled rule used before gave 92.7–93.2%
    abstract-level sensitivity. BM25 with a share of every review fixed on val the same way removes only 18% at about
    6% precision (entries 66, 67). The per-review score at 95% recall spans 0.05–0.98 on val (9B; 5/17 reviews below
    the fixed threshold, 12/31 on test; entry 66). A fixed reading depth is worse at the same reading: the top 20% of every
    review keeps 90.7% of the abstract-level includes (9B, worst review 37.8%; entry 99).
41. **Stage 2 with the continued stage-1 adapter, now the recipe (entry 45):** continuing the stage-1 adapter
    instead is level at the abstract level (MAP 60.2 vs 60.2) and slightly worse at the content level (MAP −1.2,
    WSS@95% −0.5, CIs exclude 0, 2/16 reviews better); 0.8B, 3 seeds, val. Adopted anyway as cleaner (user).
42. **ROC-AUC compresses all LLM systems into 93–98 (entry 48):** test, 31 reviews; 4B/9B significantly above Jev and
    LGAR at the abstract level, 0.8B not; the 0.8B's content-level gap to Jev lies at the top of the ranking (FPR
    0.02–0.05). Appendix only; TNR@95% stays the operating point in the main text.
43. **Fine-tuning separates the classes; lost includes sit near the threshold (entry 49):** test, 31 reviews.
    Untrained models score 99% of records between 0.01 and 0.76; fine-tuned, excludes peak near 0.001 and includes near
    0.95–0.98. The ≈ 7% of includes the fixed threshold loses are in the include tail near it; under 0.5% of
    includes score below 0.01. Appendix figure.
44. **Search without a Boolean query with the continued-adapter models (entry 50, test once per model):** point 39
    holds. 0.8B (3 seeds): sensitivity abs 91.6 dense vs 92.0 Boolean (content 97.0 / 96.8), 1,313 vs 300 records read,
    reads for 95% on judged records 157 vs 158. 9B: 92.0 vs 91.0 (content 98.6 / 98.5), 919 vs 220 records; it cuts the
    unjudged reading by a third (686 vs 1,029) and needs 424 reads for 95% vs 945 for the 0.8B, but only on 10 of 18
    reviews (earlier 9B: 366 vs 1,053, 14 of 18). Paper section updated.
45. **Fine-tuned Qwen3-Reranker-4B and -8B (entry 51, test once):** with our recipe the reranker ties our model on val
    at every size but ranks below it on test: MAP abs −2.0 [−3.2, −0.8] at 4B and −3.2 [−6.7, −0.3] at 8B/9B (content
    −2.5 [−5.2, +0.7] and −3.0 [−5.1, −1.0]); WSS@95% differences within ±1.3, CIs include 0. The reranker is about
    1.3× faster. The decision model is at least as good a starting point at every size; the gap does not shrink with size.
46. **Cochrane stage only, no CLEF TAR stage (entry 52, val only):** the CLEF TAR stage adds most at the abstract-level
    operating point: WSS@95% abs 60.1 → 76.8 (+16.7 [+8.8, +25.2]), MAP abs 56.0 → 60.2 (+4.1 [−3.9, +11.8]); at the
    content level MAP is unchanged (57.1 vs 56.2) and WSS@95% +5.3 [+0.1, +11.0]. Cochrane alone beats CLEF TAR alone
    (1 epoch) on MAP (+11.3 abs, +17.6 content) but not on WSS@95% abs (−10.1 [−20.8, +0.5]): each stage has its role.
47. **PubMedQA transfer (entry 53, test once, not in the paper):** the screening fine-tuning does not transfer to
    research-question answering. Accuracy fine-tuned − untrained: 0.8B −4.8 [−8.5, −1.0] (62.4 vs 67.2), 4B −1.2
    [−4.6, +2.2], 9B +3.6 [+0.2, +7.0] (75.8 vs 72.2); yes/no AUROC never improves (0.8B −5.1 [−7.3, −3.0], 4B and 9B
    −0.9 and −0.8, CIs include 0). Fine-tuning shifts answers to "yes" (0.8B: 84% yes, 2% maybe); the 9B gain is fewer "maybe"
    answers, not better separation of yes and no.
48. **Why the Boolean searches missed the Cochrane-listed dense candidates (entry 54):** a replay of the 20 Ovid
    queries on PubMed (98.7% of the CLEF Boolean sets retrieved) puts 193 of the 294 down to a concept block
    (condition/population 76, intervention 49, study design filter 68), 8 to several blocks, 1 to a NOT filter, 53 to
    MEDLINE indexing after the search date; 39 are retrieved by the replay without an explanation.
49. **Qualitative error analysis of the fine-tuned models (entry 55, cached test scores, nothing chosen):** the 9B
    loses 161 of 1,682 abstract-level includes at its val-fitted threshold, only 24 of them content-level. 60 of the
    161 are studies the reviewers excluded after full text, and 47 come from one review (CD012069, harms of
    methylphenidate in any study design). The 24 costly misses come from 4 reviews: an inclusion reason that
    is only in the full text (CD012069 14, CD012661 2) or needs product knowledge (CD011977 7: blue-light-filtering
    lenses that the abstract names only by model). Confident false positives (top 1% for all three sizes, 222) are mostly
    on-topic studies that miss one specific criterion (no central venous catheter, healthy volunteers, staging instead
    of resectability); 29 are on the included, awaiting or ongoing lists of the review version used by CLEF, 11 of them in
    CD009069, where CLEF labels most included reports exclude. Jev fails on most of the same records.
50. **Vs the published QA system of Akinseloyin et al. (entry 56, their per-review results, abstract level):** asked
    their questions, our fine-tuned models score above their GPT-3.5 system with re-ranking (MAP 39.6, WSS@95% 58.5) at
    every size, significantly only for the 9B on WSS@95% (+9.3, Holm .0025); 0.8B and 4B are on par. Their record sets
    apparently leave out records without an abstract.
51. **SYNERGY+ test split (entry 57, 23 reviews, tested once, extra; split dropped as benchmark 2026-11-24):** the
    fine-tuning transfers outside Cochrane: MAP abs (12 reviews) untrained → fine-tuned 24.9 → 43.9 (0.8B), 44.1 → 52.5
    (4B), 47.4 → 54.2 (9B); final labels (23 reviews) 11.0 → 33.8, 37.2 → 46.2, 40.2 → 47.6, all CIs above 0. Lower than
    on CLEF TAR test; 751 records (0.65%) are training papers, without them nothing changes.
52. **SYNERGY+ test vs the dataset authors' ASReview simulations (entry 58, their records: 33,001, open access with
    abstract):** WSS@95 (final labels, Cohen 2006 definition for every system) fine-tuned 9B 78.4 vs ELAS-u4 65.2 / h3
    72.1 / l2 65.3 and vs the per-review best of the three 74.4 (+3.9, Holm .28); 4B 73.2 on par (−1.2); 0.8B 64.3
    (−10.1, Holm .03); zero-shot vs active learning. Their published WSS@95 code divides by the include count without
    the start include (5–11 points more here; no reason given, their text cites Cohen 2006).
53. **Where a decision model does better: TREC CT 2022 (entry 59, test year once, no TREC training):** separating
    eligible from excluded patients, the 3-option decision model beats a reranker of the same size, untrained and
    trained with the same screening data, by 6 to 14 AUROC points at 4B and 9B (Holm p ≤ .0002); 0.8B small and not
    significant. On relevant vs not relevant the rerankers are equal or ahead.
54. **Rerankers on the per-criterion questions (entry 60, 4B; 0.6B one-seed test):** fine-tuned reranker and
    fine-tuned OneJev tie (4B MAP abs 45.8 vs 41.8, n.s.); the decision model is faster there (18 vs 14 rec/s).
55. **Review title before the criteria (entry 61, val chooses, test once):** helps the 0.8B on val (MAP abs +4.2
    [+1.0, +8.1], content +5.2 [+1.7, +9.7]), not the 4B/9B (MAP +3.3 / +0.6, CIs include 0; abstract WSS@95% −1.2 /
    −2.4). Test 0.8B: +1.6 [−0.5, +4.2] abs, +2.8 [+0.2, +5.7] content. Extra 0.8B row in tab:main, all sizes in
    app:title (user). The criteria-only 0.8B gets +2.8 from the title as a text line without retraining.
56. **The HF adapters are the reported models (entry 62):** byte-identical weights; rescoring 6 test reviews shifts
    some whole reviews by vLLM run-to-run noise (|dp| ≤ 0.036, one review ±1.5 MAP), sample means within 0.25.

57. **Screening as a three-option question, frozen models, val (entry 63):** asking include / unclear / exclude
    instead of yes/no never improves ranking (fine-tuned: within ±1.7 at every size; untrained 0.8B/4B worse); the
    fine-tuned models hardly use "unclear" (mean P 0.06-0.10). Separating content-level from abstract-only includes
    (TREC's eligible vs excluded): the 4B/9B decision models beat the same-size rerankers by +8 to +12 AUROC (both
    question formats), the 0.6B reranker beats the 0.8B; no comparison significant after Holm (15 reviews).
    Both asked the three options (reranker once per option, softmax): the decision model is ahead in 41 of 42 tests (39 significant after
    Holm) at every size (e.g. fine-tuned 4B abstract MAP 66.2 vs 3.1, include split 85.1 vs 64.1); the reranker gives
    all three statements the same P(yes), so it cannot represent the options.

58. **Search without a Boolean query in the metrics of Lagopoulos & Tsoumakas 2020 (entry 64, frozen scores, no
    re-scoring):** CLEF TAR 2019 Subtask 1 got no runs at the lab, but L&T ran a Boolean-free search on the 2019
    reviews. On their 16 intervention test reviews and their updated labels, recall@5000 is 98.1 (0.8B, 3 seeds) / 98.9
    (9B) and MAP 0.54 / 0.68. They report 72.4 / 0.099 on 26 reviews of 4 types (Table 3) and 82.3 / 0.092 for their
    intervention row (Table 4, split not stated), with a stage that uses the review's own labels. Inputs, PubMed
    snapshot, date limit and review set differ, so this is a related-work comparison, not a same-records one.

59. **What the CLEF TAR 2019 Subtask 1 labels are (entry 68, label files and frozen scores, no re-scoring):** the
    official test labels for the 20 intervention reviews (CLEF-TAR/tar, identical to the copies in the L&T fork) hold
    positives only: the 937 abstract-level includes of the Boolean searches plus 378 includes outside them (content
    level 510 + 148). 294 of the 378 are among our 50,000 dense candidates, and 267 of our 294 reference-list
    matches are among them, so the official labels confirm our own matching. On these labels the PicoJev order of the
    candidates beats the MedCPT order on every abstract-level metric (R@100 39.0 -> 58.3 / 62.1, MAP 17.5 -> 42.4 /
    50.9 for 0.8B / 9B; all significant after Holm). In the paper as Table tab:subtask1 (new Section 6).
60. **Why Jev gains on PicoJev-0.8B at the content level (entry 69, frozen scores, post hoc):** both rank the
    content-level includes equally well above the excludes (AUROC 97.0 and 97.0, 27 test reviews); PicoJev-0.8B is
    ahead only on the abstract-only includes, kept at screening and excluded on the full text (92.2 vs 89.7, +2.5,
    CI 0.8 to 4.5), which are excludes at the content level. Base 9B and LGAR rank them as Jev does. In the paper
    as Appendix app:content, paragraph "Abstract-only includes".
61. **What a training batch holds (entry 70, description of the reported runs, nothing re-trained):** one forward pass
    holds at most 16,384 tokens (11 rows on average); an optimizer step accumulates 6 to 7 of them until it has at
    least 64 rows (70 rows and 100,000 tokens on average, both stages). In the paper: Experimental Setup gives the
    16,384-token limit and the accumulation rule; no appendix paragraph (user, 2026-12-11).
62. **Main-table models vs the published per-review results of the QA framework (entry 71, cached scores, their
    numbers copied, not rerun):** with all criteria in one question, the fine-tuned models are above the published
    GPT-3.5 system on abstract-level MAP by 14.0 [9.4, 19.1] / 19.0 / 21.1 points (0.8B / 4B / 9B) and on WSS@95% by
    14.7 [10.2, 19.4] / 18.0 / 18.1, better on at least 28 of 31 reviews, all Holm p .0001. Their record sets differ
    slightly from ours. This is the paper's argument for not rerunning their system (user, 2026-12-11).
63. **Recall of the dense search against K on the Subtask 1 labels of the val reviews (entry 72, frozen dense
    rankings, no model):** with all 784 abstract-level Subtask 1 includes of the 17 val reviews (official training
    labels; the Boolean searches hold 416), recall is 86.6 at K = 20,000, 87.7 at 50,000 and 90.1 at one million; same
    shape as on the Boolean includes (98.7 at 50,000), on which K = 50,000 was chosen. In the paper as Figure fig:dense-k
    (Section 6 now uses the Subtask 1 labels throughout, user 2026-12-14).
64. **Why the Boolean searches missed the Subtask 1 includes among the dense candidates (entry 73, query replay
    rerun on the 294 Subtask 1 includes instead of the reference-list matches):** 212 fail the query's wording, 49 were
    indexed for MEDLINE only after the search date, 33 are retrieved by the replay without explanation (entry 54:
    202 / 53 / 39). In the paper as the appendix paragraph on the Boolean search; the reference-list table is dropped.
65. **Fine-tuned reranker vs PicoJev on test, Holm-corrected (entry 75, cached scores, nothing re-scored):** on the
    31 test reviews PicoJev is ahead of the fine-tuned Qwen3-Reranker of its size group in abstract-level MAP by +4.1
    (0.6B/0.8B), +2.0 (4B) and +3.2 (8B/9B); after Holm over the 18 comparisons the first two are significant (both
    p .046), nothing else is (WSS@95% / TNR@95% +0.3 to +1.6). The lead also holds on the 20 intervention test reviews
    (+3.7 / +2.6 / +3.4). On val the two tie (entry 51). Paper draft: Table tab:reranker and its text moved to test.
66. **One Holm correction for the per-criterion appendix (entry 76, cached scores, nothing re-scored):** the 30 tests
    of Appendix app:qa (18 fine-tuned vs base on the published questions, 6 vs the published system, 6 single question
    vs the published system) corrected together instead of in three families: no conclusion changes (15 of 18
    significant, only 9B WSS@95% vs published at .005, all six single-question differences at .0003).
67. **One rule for the Holm corrections (entry 77, cached scores, nothing re-scored):** every family is "all tests of
    one table, or of one comparison in the text", stated once in the paper (Setup, Metrics). Two families adjusted to
    it: the ROC-AUC table now includes BM25 (18 tests instead of 12; same markers), and PicoJev vs base model on test
    is now tested with the randomization test like everything else (before: bootstrap p): all 18 significant, Holm p
    .0002. No conclusion changes.
68. **MAP on SYNERGY+ test vs the ASReview simulations (entry 78, cached scores and their published orders, nothing
    re-scored; final labels, their 33,001 records):** fine-tuned 0.8B / 4B / 9B 37.3 / 50.7 / 51.3 (untrained 11.7 /
    39.0 / 42.5) vs ASReview TF-IDF 36.1, mxbai 39.1, e5 35.6, per-review best of three 40.7. Fine-tuned − best of
    three: 0.8B −3.4 (Holm .70), 4B +10.0 (.043), 9B +10.6 (.016). Holm now over the 6 tests of the table, so the
    WSS@95 p-values of entry 58 become .043 (0.8B), .76 (4B), .41 (9B); same conclusions.
69. **The threshold is not clearly less review-dependent at the content level (entry 79, cached scores, post hoc,
    nothing chosen):** the per-review score at 95% recall is higher at the content level (test median 0.84-0.94 vs
    0.29-0.42) and tighter in the middle (IQR 0.10-0.23 vs 0.57-0.67), but a few reviews sit near 0, so the SD is only
    a little lower (0.23-0.26 vs 0.30-0.34) and the same on the logit scale. A threshold fitted on val at the content
    level misses 95% on fewer test reviews (5-7 of 28 vs 12 of 31, 4B/9B) but with a larger spread of sensitivity
    (SD 11-12 vs 7-9 points); half the reviews have under 20 content-level includes, so one lost include decides.
    The abstract-level threshold does not follow the share of abstract-only includes (test Spearman -0.02 to -0.07).
    Not for the paper.
70. **The leakage guard does not cover the dense candidates outside the Boolean searches or SYNERGY+; the results
    hold without the training records (entry 80, frozen scores, nothing re-scored):** the guard removes the
    Boolean-set records of the CLEF TAR 2019 val/test reviews only. 50,708 of the 979,944 dense candidates outside the
    Boolean searches of the 20 test reviews (5.2%) are training records of other reviews, among them 56 of the 294
    Subtask 1 includes among the candidates (65 of all 378; 44 of the 56 as positives, 22 from one companion review
    of CD012069). Without them Table tab:subtask1 rises by 0.2 to 1.6 points in all three orders, the same
    differences are significant, and the selections hold 1,041 / 1,048 includes (+11% / +12% over the Boolean
    searches instead of +16%). Trained-on includes are not selected more often (78% vs 83%). SYNERGY+ on the
    ASReview records: 215 of 33,001 (0.65%), table moves by at most 0.6. Expert assessment: 2 of the 50 records.
    In the paper: scope of the filter in Methods, one sentence in Section 6, a paragraph in app:dense-k, a sentence
    in app:synergy.
71. **At an equal reading budget the dense pool beats the ranked Boolean pool; the union adds nothing (entry 81,
    frozen scores, post hoc):** all three pools ranked by the same PicoJev model, n records read from the top, recall
    of all Subtask 1 includes of the 20 intervention test reviews. Reading as many records as the Boolean search
    returned: Boolean 70.0% (its ceiling), dense 82.8% (0.8B, +12.8 [5.3, 20.1], Holm p 0.07) and 85.2% (9B, +15.2
    [8.0, 22.3], p 0.019); ahead also at 10, 25 and 50% of that workload, there not significantly. Union − dense at
    most +0.4 points. Without the training records: +11.5 and +13.5 (9B p 0.039). Worse in three reviews with small
    Boolean searches.
72. **The final models depend on the criteria at every size (entry 82, val, frozen models):** with the criteria of
    another val review, abstract-level MAP falls from 60.2 / 67.0 / 69.2 (0.8B / 4B / 9B) to 5.4 / 6.7 / 4.8, the level
    of a random order (6.4), on every review, and the mean score from 0.12-0.18 to at most 0.003. Without criteria
    9.1 / 12.9 / 11.1 (WSS@95% 23 to 36 against 8). It separates topics; it does not show that finer criteria such as
    the study design are applied.
73. **BM25 over all of PubMed finds fewer includes than the dense search (entry 83, 20 intervention test reviews,
    no model):** top 50,000 per review, Subtask 1 abstract-level labels. Share of the includes among the candidates:
    BM25 with the review title 75.4%, BM25 with the HyDE text 84.1%, dense search 93.2% (BM25 − dense −17.8 and −9.1
    points, both Holm p < 0.01; BM25 ahead in 2 and 0 of 20 reviews). R@100 23.0 / 33.2 / 39.0. The generated query
    helps BM25 by 9 points, the dense retriever adds another 9. The pools overlap by only 21 to 27%, but the union
    holds no more includes than the dense pool alone (94.3 / 93.6 against 93.2).
74. **For MedCPT the hypothetical study improves the order, not the pool (entry 84, 20 intervention test reviews, no
    screening model):** the review title through the MedCPT Query Encoder instead of the HyDE text through the Article
    Encoder (query text and encoder both differ). Share of the abstract-level includes among the first 50,000: title
    93.6%, HyDE 93.2% (+0.4 [−0.8, 1.7]). Earlier in the list the title is lower: R@100 27.1 against 39.0, R@1k 56.8
    against 66.7, R@5k 76.1 against 84.5, MAP 9.4 against 17.5; at abstract level none of these is significant after
    Holm (smallest p 0.08), at content level R@100 (−21.4) and MAP are. With the title as query MedCPT is above BM25
    (pool 93.6 against 75.4, Holm p 0.001). So the 9 points of entry 83 from the retriever hold for both queries, and
    the gain from the generated query at 50,000 candidates is specific to BM25.
75. **PicoJev ranks the dense search without HyDE equally well, but selects more records at the threshold (entry 85, 20
    intervention test reviews):** the first 50,000 records of MedCPT with the review title, ranked by the frozen 0.8B
    (3 seeds) and 9B. R@100 / R@1k / R@5k / MAP at abstract level: 0.8B 59.0 / 80.7 / 89.4 / 43.1 (HyDE pool 58.3 /
    81.0 / 90.4 / 42.4), 9B 62.4 / 84.9 / 91.3 / 51.7 (62.1 / 84.9 / 91.4 / 50.9); no difference above 1.0 point, none
    significant. Over the order of MedCPT (title) this is +31.9 (0.8B) and +35.3 (9B) at R@100, against +19.3 and
    +23.1 over MedCPT (HyDE). Records above the threshold, sum over the reviews: 0.8B 55,620 against 31,606 (+76%;
    at equal thresholds +35%), 9B 28,320 against 22,499 (+26%, same threshold), for 32 and 3 more includes. HyDE does
    not help the ranking; it gives a pool with fewer records that the model scores above the threshold.

75. **The expert lists depend on the query of the dense search (entry 86, register, no labels):** with the pilot's
    one-sentence query through the MedCPT Query Encoder instead of the HyDE study, 23 of the 30 records of the
    PicoJev-0.8B list and 20 of the 30 of the PicoJev-9B list stay. All but one of the 17 records that leave are still
    candidates; they are pushed out by records with a higher P that the HyDE search ranks below 50,000. The title pool
    holds 64.8% of the register's studies (HyDE 34.6%) and 13 records in its lists that no expert has been asked to
    judge. The lists sent to the experts are unchanged.
77. **Section 6 moved to the title query and one threshold per model (entry 87, user decision 2026-12-16):** the dense
    search is MedCPT with the review title (no LLM), and the threshold is the model's threshold of the standard setting
    (val scores alone: 0.8B 0.271 / 0.228 / 0.258, 9B 0.222), so the search no longer enters it. Ranking as entry 85
    (R@100 59.0 / 62.4, MAP 43.1 / 51.7, pool 93.6). Selection: 0.8B 39,262 records (7% fewer than the Boolean
    searches; HyDE pool and old rule 31,847, 24%), 9B 25,130 (40%; 22,499, 46%), with 1,073 and 1,084 abstract-level
    includes (+14.5% and +15.7% over 937). Equal budget at 100%: +12.8 (Holm p 0.050) and +14.2 (p 0.04); without the
    training records neither is significant. The title query and the rule were both chosen after test results were
    known; the expert lists move to the one-sentence query (entry 86), 16 more records to judge.
78. **Expert lists without the trial-word filter (entry 88, register, no labels):** the pilot's keyword filter is
    dropped (user, 2026-12-17); the lists are each model's top 30 of the unmatched candidates. 12 (0.8B) and 7 (9B) of
    the 30 change, all records without trial wording (mostly pilot, feasibility and pre-post studies). 53 records
    instead of 54, 18 new; of the first expert's pilot decisions 13 remain (5 include, 3 exclude, 5 undecided; with
    the filter 19: 8 / 4 / 7). The pilot never judged a record without trial words, so it cannot say what the filter
    removed.
79. **SYNERGY+ test against each ASReview configuration instead of the per-review best of three (entry 89, nothing
    re-scored):** the best of three is our oracle, not reported by the SYNERGY+ authors, and leaves the paper (user,
    2026-12-21). Holm over 18: MAP 9B and 4B significantly above TF-IDF, mxbai and e5 (+11.6 to +15.7), 0.8B on par;
    WSS@95 9B significantly above TF-IDF and e5 (+13.1 each), +6.3 over mxbai not significant (.33), 4B and 0.8B
    significant against none.
80. **Zero-shot Qwen3-Reranker-8B on all 31 test reviews (entry 90):** the 11 non-intervention test reviews scored
    (2026-12-22, same revision and settings), so the empty row of tab:reranker is filled: abstract / content MAP
    43.3 / 38.2, WSS@95% 69.9 / 78.5, TNR@95% 78.3 / 85.7, 41 rec/s; below its fine-tuned version and PicoJev-9B on
    every metric, MAP slightly below the zero-shot 4B (43.5). Markers (PicoJev vs fine-tuned reranker) unchanged.
81. **Expert assessment, both experts (entry 91, register, 53 records):** agreement on the abstract-level decision 46
    of 53 (kappa 0.68, 95% CI [0.45, 0.88]). Both exclude 12 (0.8B list 9 of 30, 9B list 3 of 30), all not randomised, 10 single-group.
    Of the 11 clear includes that expert 2 did not find in the register (0.8B 4, 9B 8, 1 shared), expert 1 keeps 10
    at abstract level. Only expert 2 checked the register.
82. **Why MAP is low on the qualitative reviews (entry 92, cached scores, post hoc, nothing re-scored):** one of the two,
    CD011558, has 2 abstract-level includes among 2,168 records, and no system exceeds MAP 7 on it. 51 more records
    are on its Cochrane "awaiting assessment" list but labelled 0; 7 of them are in the 9B's top 10. On the other
    review (CD011787, 111 includes) MAP is 47 to 54 for PicoJev, 57 for Jev, 53 for LGAR.
83. **Why the Boolean searches missed all 378 Subtask 1 includes outside them (entries 93 and 94, query replay):** 313
    (83%) are rejected by the query's wording, 49 were indexed for MEDLINE only after the search date, 16 are unexplained.
    Of the 82 that the dense search does not find either, 81 are rejected by the wording. Entry 94 matches the free-text
    parts by Ovid's documented rules (replay retrieves 99.7% of the Boolean sets); entry 93 had 296 / 49 / 33 (98.7%).
84. **Exact randomization test for every comparison (entry 97, nothing re-scored):** three of the 613 decisions change, all
    from Holm p just below to just above .05: 0.8B dense and union vs the Boolean search at equal budget (.0516), 4B vs
    ASReview mxbai in MAP (.0543). No marker of a table changes.
85. **One tie rule for every ranking (entry 98, nothing scored):** lower PMID first, also for the baselines. Jev, with 91.5% tied
    scores, moves from 50.1 / 65.5 / 73.9 to 50.0 / 64.9 / 73.3 (abstract level); no claim or marker changes.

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

## 26. Official CLEF TAR 2019 participant runs on our test records (2026-11-23)

Script: [scripts/eval_clef2019_runs.py](scripts/eval_clef2019_runs.py). Run files: the organisers' copy
(github.com/CLEF-TAR/tar, `2019-TAR/participant-runs/Runs.zip`), unpacked to `data/raw/clef2019_runs/` (not
committed). Output: `results/clef2019_runs/` (`per_review.csv`, `summary.csv`, `coverage.csv`).

First baseline from the literature that we score ourselves (paper/NOTES.md "Baselines"). External systems, frozen
in 2019, so scoring them on the 20 **test** reviews is allowed; there are no val numbers (the runs cover only the
test topics). All 36 Intervention runs of the three Task 2 teams were scored on our 41,996 records with
`screening.metrics`, in each run's own rank order (no ties). Every run covers all 41,996 records (0 missing); Padua
files have 1 extra line and the `distributed_effort` runs have duplicate PMIDs (first occurrence kept). Runs that
cover all 31 test reviews were filtered to the 20 Intervention ones.

**Check:** Sheffield Log-likelihood gives MAP 29.3, R@20% 72.3, WSS@100% 38.1, the same as Wang '22 Table 2's "best
CLEF 2019 run"; R@10% (55.1 vs 54.2) and WSS@95% (41.9 vs 45.8) differ slightly, probably from how the cutoff is
rounded.

Selected runs (all 36 in `summary.csv`); abstract-level / content-level (18 reviews), percent:

| Team | Run | Uses labels of the review? | MAP | TNR@95% | R@10% | R@20% | WSS@95% | WSS@100% |
|---|---|---|---|---|---|---|---|---|
| Sheffield | baseline (BM25, title + Boolean query terms) | no | 24.5 / 18.5 | 49.6 / 55.7 | 49.4 / 51.8 | 65.2 / 69.5 | 42.5 / 49.2 | 38.6 / 49.8 |
| Sheffield | **Log-likelihood** (+ terms learned on CLEF 2019 train) | no | **29.3 / 27.2** | 48.8 / 63.1 | 55.1 / 63.0 | 72.3 / 81.1 | 41.9 / 56.4 | 38.1 / 57.9 |
| Sheffield | Chi-squared | no | 26.2 / 22.3 | 52.0 / 58.5 | 53.7 / 59.0 | 69.8 / 76.2 | 45.0 / 52.0 | 41.5 / 51.7 |
| Padua | baseline_bm25_t1500 | no | 22.2 / 16.0 | 49.6 / 59.5 | 45.0 / 47.9 | 60.7 / 66.8 | 42.2 / 52.8 | 39.8 / 54.7 |
| Padua | 2018_stem_original_p50_t400 (CAL) | yes | 29.0 / 22.9 | 67.7 / 80.5 | 64.3 / 69.5 | 81.7 / 88.5 | 59.6 / 73.4 | 51.4 / 75.8 |
| Amsterdam | abs-hh-ratio (sampling + feedback) | yes | 56.7 / 84.9 | 57.5 / 84.8 | 68.3 / 88.8 | 77.3 / 94.6 | 49.8 / 77.3 | 48.0 / 75.5 |
| Amsterdam | doc-hh-ratio | yes | 59.7 / 90.3 | 57.3 / 86.0 | 68.6 / 93.1 | 79.1 / 95.1 | 49.7 / 78.7 | 44.0 / 78.6 |

**Meaning:**
- The zero-shot runs from the shared task stay far below the LLM systems (best 29.3 MAP abs vs LGAR 56.8, Jev 57.9).
  They give the paper its first content-level and per-review numbers for a published system.
- Padua and Amsterdam rank with simulated relevance feedback from the qrels (active learning), so they are not
  zero-shot and go into a separate "uses labels" group, as planned for active learning. Amsterdam reaches LGAR-level
  MAP (56.7–59.7 abs, 84.9–90.3 content) but low WSS@95% / TNR@95% (about 50 abs), probably because the ranking after
  its stopping point is not ordered by relevance. The `doc-*` runs presumably used content-level qrels as feedback,
  which may explain their high content-level scores; not checked.
- Copied number for the related-work table stays Wang '22; per-review scores for paired tests are now in
  `per_review.csv`.

## 27. Zero-shot MedCPT cross-encoder and bi-encoder, val and test (2026-11-23)

Script: [scripts/medcpt_rerank.py](scripts/medcpt_rerank.py); models downloaded by
[runs/download-medcpt.sh](runs/download-medcpt.sh) into `data/models/` (pinned revisions: Cross-Encoder `71caf65d`,
Query-Encoder `d83a36cc`, Article-Encoder `d05a736d`; full hashes in `results/medcpt/revisions.json`). Output:
`results/medcpt/` (`{val,test}_scores.csv` raw scores, `per_review.csv`, `summary.csv`). GPU 0, a few minutes.

MedCPT (Jin et al. 2023) is the standard zero-shot biomedical retriever/reranker, trained on PubMed search logs, not on
screening. Baseline from the literature (paper/NOTES.md "Baselines"); frozen published models, so test is scored once.
- **Cross-encoder:** logit of [query, "title abstract"], max 512 tokens. **Bi-encoder:** dot product of query [CLS]
  (max 64 tokens) and article [CLS] of [title, abstract] (max 512), as in the model cards.
- **Query:** review title (test: LGAR `info.json` titles, the same as BM25 and LGAR's monoT5; val: `reviews.jsonl`).
- **Article encoder on both sides (criteria only):** review = ["", selection criteria] (no title; the criteria text
  our decision models get, `build_requests.criteria_text`, all four sections), record = [title, abstract]; dot
  product. Criteria over 512 tokens are cut: 7 of 17 val and 14 of 20 test reviews (the outcome section, last, is
  cut first).
- **Records:** val = the 17 protocol val reviews (without CD008201, no criteria), 27,870 records (2,674 title only);
  test = the 41,996 records of every other system (2,183 title only). Ties by BM25, then PMID. Content level: 16 val
  and 18 test reviews. (A first run used 18 val reviews including CD008201; corrected.)

Abstract-level / content-level, percent:

| Split | System | MAP | TNR@95% | R@10% | R@20% | WSS@95% | WSS@100% |
|---|---|---|---|---|---|---|---|
| val | MedCPT cross-encoder (title) | 25.7 / 25.0 | 60.7 / 72.7 | 54.5 / 63.9 | 67.7 / 74.9 | 52.9 / 65.5 | 54.2 / 68.5 |
| val | MedCPT bi-encoder (title) | 30.4 / 25.8 | 65.5 / 71.3 | 55.3 / 58.0 | 71.2 / 75.7 | 57.8 / 64.2 | 57.4 / 66.5 |
| val | MedCPT article encoder, criteria only | 20.3 / 17.6 | 63.1 / 63.2 | 51.1 / 54.6 | 67.7 / 69.2 | 55.6 / 56.7 | 57.0 / 59.5 |
| val | BM25 (title) | 16.4 / 16.8 | 47.6 / 56.4 | 36.0 / 44.0 | 54.0 / 52.9 | 41.3 / 50.1 | 41.7 / 53.8 |
| test | MedCPT cross-encoder (title) | 31.5 / 23.5 | 64.9 / 72.6 | 61.5 / 71.4 | 75.7 / 83.6 | 57.2 / 66.1 | 55.1 / 68.3 |
| test | MedCPT bi-encoder (title) | 33.3 / 23.2 | 62.7 / 72.8 | 60.6 / 67.9 | 75.3 / 84.9 | 55.3 / 66.1 | 54.2 / 68.0 |
| test | MedCPT article encoder, criteria only | 23.5 / 15.9 | 54.6 / 63.1 | 52.4 / 62.5 | 69.9 / 78.3 | 47.3 / 56.6 | 43.2 / 56.1 |
| test | BM25 (title) | 22.3 / 17.0 | 39.5 / 49.5 | 46.2 / 47.0 | 60.7 / 65.2 | 33.3 / 43.6 | 28.7 / 44.6 |

**Check:** BM25 on test reproduces entry 1 exactly (MAP 22.3, TNR@95% 39.5).

**Meaning:**
- Both MedCPT variants beat BM25 by about 9–13 MAP abs, but stay about 25 MAP below the LLM systems (LGAR 56.8
  published, Jev 57.9). A zero-shot biomedical reranker with a title query is not enough for screening.
- Cross- and bi-encoder are about equal (bi-encoder slightly ahead on MAP); the difference is small.
- **The criteria as a pseudo-article are worse than the title as a query** (MAP abs 20.3 vs 30.4 on val, 23.5 vs 33.3
  on test), only about BM25 level at content level. Similarity to the criteria text is a weak screening signal for
  MedCPT; truncation (14 of 20 test reviews) may add to it. The decision models use the same criteria much better.
- monoT5-3B with a title query is published at 36.0 MAP abs (LGAR T7); our own monoT5 run (LGAR stage 2) will give
  the same-record comparison. MedCPT has about 110M parameters, monoT5 3B.

## 28. Distillation from the 9B + DTA teacher: 0.8B and 4B students (2026-11-23/24)

Run: steps 1–3 of [runs/kd-9bdta-queue.sh](runs/kd-9bdta-queue.sh) on the old server (open question 32), students via
[runs/kd-9bdta-resume.sh](runs/kd-9bdta-resume.sh) on the new server (0.8B GPU 0, 2026-11-23 15:47–18:22; 4B GPU 1,
16:00–04:43). Outputs `runs/OneJev-{0.8B,4B}__plus-cochrane-train_neg1__slot-causal__kd-9bdta-w0.5__lora16__seed1/`.

**Setup:** teacher = OneJev-9B step 423 + DTA stage 2 (entry 25; saw no val/test labels). It scored all 149,998
stage-1 train rows (SYNERGY+ + Cochrane); target = 0.5 × label + 0.5 × teacher score. Students: entry-21 recipe
(OneJev base, slot readout, LoRA r16, lr 2e-4, 60 warmup steps, 1 epoch = 2,114 steps, cosine to 0), **no stage 2**.
Seed 1 only. Last checkpoint reported. On the new server with `flash-linear-attention` 0.6.0 and `causal-conv1d` 1.7.0
(same kernels as the old server; throughput 25.8k tok/s vs 26.3k there).

17 val reviews (content level 16), abstract-level / content-level, percent:

| Run (last checkpoint) | MAP | WSS@95% | TNR@95% |
|---|---|---|---|
| 0.8B, same data, no distillation (entry 21 recipe, mean of 3 seeds, entry 29) | 55.5 / 56.7 | 64.5 / 81.2 | 72.4 / 88.7 |
| 0.8B + DTA stage 2, no distillation (C, mean of 3 seeds, entry 29) | 59.8 / 56.9 | 74.3 / 85.2 | 82.7 / 92.9 |
| **0.8B student, seed 1** | **61.5 / 60.4** | 72.4 / 85.0 | 80.5 / 92.7 |
| **4B student, seed 1** | **63.5 / 66.4** | 75.1 / 88.0 | 83.9 / 95.8 |
| Teacher: 9B + DTA (entry 25) | 68.7 / 70.2 | 80.2 / 88.1 | 89.2 / 95.9 |

4B student by step (MAP abs / content, WSS@95% abs): 0: 43.1 / 43.9, 69.9; 423: 64.0 / 65.1, 78.9; 846: 61.9 / 64.4,
71.0; 1269: 62.8 / 65.6, 72.0; 1692: 62.5 / 64.5, 74.2; 2114: 63.5 / 66.4, 75.1.

**Meaning:**
- **Distillation from the 9B lifts the 0.8B clearly** over the same data without it: +6.0 MAP abs, +3.7 content,
  +7.9 WSS@95% abs (seed 1 vs the 3-seed mean; the stage-1 seeds vary by about 2.5 MAP). The teacher passes on part of
  its DTA calibration without a stage 2 for the student.
- **Against stage 2 without distillation (C)** the student is +1.7 MAP abs (within single-seed noise), +3.5 MAP
  content, but −1.9 WSS@95% abs. Distillation and DTA stage 2 seem to help different things; their combination is
  not run yet.
- **The 4B student is level with the teacher on content-level WSS@95% and TNR@95%** (88.0 / 95.8 vs 88.1 / 95.9),
  5 MAP below it. Its abstract-level WSS@95% drops after step 423 (78.9 → 71–75), as for the 9B (entry 22); a stage 2
  would likely help. No non-distilled 4B slot run exists for comparison.
- Caveats: one seed each; the teacher and students were trained with SYNERGY+, which entry 29 finds unnecessary.

## 29. Data ablation: which training data matters? (0.8B, 3 seeds, 2026-11-23/24)

Run: [runs/data-ablation.sh](runs/data-ablation.sh) (two GPU lanes, 2026-11-23 21:19 – 2026-11-24 07:54). Subsets:
[scripts/split_stage1_sources.py](scripts/split_stage1_sources.py) splits the stage-1 data of entry 21 by
`label_source` (same row order, same val files). Paired comparisons:
[scripts/compare_run_sets.py](scripts/compare_run_sets.py).

**Question (user):** is the DTA stage 2 needed, or would DTA data alone be enough; and what do SYNERGY+ and Cochrane
each add? **Settings**, each 3 seeds (seed k = stage-1 seed k and stage-2 seed k):

| | Stage 1 (OneJev-0.8B base, entry-21 recipe, 1 epoch) | Stage 2 |
|---|---|---|
| A | none | DTA |
| B | Cochrane only (122,994 rows, ~1,760 steps) | DTA |
| C | SYNERGY+ + Cochrane (149,998 rows, 2,114 steps) = entry 21 | DTA (= entry 25) |
| D | SYNERGY+ only (27,004 rows: 17,198 abstract-, 9,806 final-labelled; ~358 steps) | DTA |

Stage 1 as `runs/onejev-slot.sh` (lr 2e-4, cosine to 0) with **60 warmup steps in every setting** (warmup fraction
rescaled for B and D; the recipe's 2.85% would give D only ~11 steps); val scored only at the end (scoring uses no
random state, so training is unchanged). Stage 2 as entry 25 (8,420 rows, 120 steps, lr 1e-4, warmup 10%) on the
merged stage-1 model; for A directly on the base model. C seed 1 = the existing entry 21 + 25 runs (val every 423
steps there). D has one epoch over its data (user's choice), so far fewer steps than B and C.

17 val reviews (content level 16), mean ± SD over 3 seeds, last checkpoint, abstract-level / content-level, percent:

| Setting | MAP | WSS@95% | TNR@95% |
|---|---|---|---|
| A: DTA only | 41.7±2.7 / 38.7±1.4 | 70.4 / 75.5 | 78.8 / 83.0 |
| D stage 1: SYNERGY+ | 47.6±4.3 / 49.2±3.3 | 72.5 / 78.6 | 80.8 / 85.9 |
| D: SYNERGY+ → DTA | 51.3±1.2 / 48.5±1.6 | 75.1 / 78.1 | 83.8 / 85.6 |
| B stage 1: Cochrane | 53.1±0.8 / 55.9±0.9 | 58.8 / 77.9 | 66.5 / 85.4 |
| **B: Cochrane → DTA** | **59.7±0.8 / 57.4±1.5** | **76.0 / 84.7** | **84.7 / 92.4** |
| C stage 1: SYNERGY+ + Cochrane | 55.5±2.6 / 56.7±2.3 | 64.5 / 81.2 | 72.4 / 88.7 |
| **C: SYNERGY+ + Cochrane → DTA** | **59.8±0.2 / 56.9±0.8** | **74.3 / 85.2** | **82.7 / 92.9** |

Per-seed MAP abs / content: A 39.4/38.1, 41.1/37.8, 44.7/40.3; D 50.2/49.9, 51.1/46.8, 52.5/49.0; B 59.5/59.1,
60.5/56.4, 59.0/56.7; C 59.6/57.4, 59.9/56.0, 60.0/57.2.

**Paired, per review (mean over seeds), A − B with 95% bootstrap CI over reviews:**

| Comparison | MAP abs | WSS@95% abs | MAP content | WSS@95% content |
|---|---|---|---|---|
| B − C (with DTA: does SYNERGY+ add anything?) | −0.1 [−2.0, +1.5] | +1.7 [−0.7, +4.3] | +0.5 [−1.8, +2.9] | −0.5 [−1.9, +0.6] |
| C − B, stage 1 only (without DTA) | +2.3 [−0.1, +5.3] | **+5.6 [+1.4, +10.1]** | +0.7 [−1.4, +3.2] | +3.3 [−0.5, +7.8] |

**Meaning:**
- **DTA alone is not enough:** A is about 18 MAP below B and C, far beyond seed noise.
- **The DTA stage 2 helps in every setting**, mostly at abstract level (+4 to +7 MAP abs, +3 to +17 WSS@95% abs);
  content-level gains only with Cochrane (WSS@95% content +4 to +7). It also stabilises runs (C: SD 2.6 → 0.2 MAP abs).
- **SYNERGY+ is redundant once Cochrane and DTA are used:** B = C on every metric, every CI includes 0 and is narrow
  (MAP abs within ±2). Without DTA it does help (+5.6 WSS@95% abs, CI above 0): its abstract-level labels do the job
  that DTA does, and DTA does it better (B vs C stage 1: +4.2 MAP abs, +11.5 WSS@95% abs) with a third of the rows.
- **Cochrane is the key data:** the public-only recipe D is about 8.5 MAP behind B/C at both levels and 7 points on
  content-level WSS@95%.
- **Consequence (decision 2026-11-24, paper/NOTES.md):** the recipe becomes Cochrane → DTA, without SYNERGY+.
  Shown for the 0.8B only; to be confirmed with the 9B (the new teacher).

## 30. Search without a Boolean query: dense MedCPT retrieval over all of PubMed, no model (2026-11-24)

Script: [scripts/expansion_dense.py](scripts/expansion_dense.py) (`hyde --gen`, `search`, `report`); embeddings of the
PubMed baseline 2026 from [scripts/embed_pubmed_medcpt.py](scripts/embed_pubmed_medcpt.py) (INFERENCE.md, "MedCPT
embeddings of PubMed"; 39,994,988 records). Hypothetical documents and raw responses in `data/raw/expansion_dense/<gen>/`,
ranked lists in `runs/expansion_dense/` (both not committed), per-review recall in `results/expansion_dense/recall.jsonl`.
**No model scores, labels used for metrics only.**

**Setup:** the 17 val reviews of entry 24, same date limit (PubMed Entrez date within the review's CLEF `ED=` range,
here from the baseline XML History; 7.6M–29.1M records in range per review) and same qrels. Exact dot product against
all article embeddings (fp16, one GPU, about 20 s per pass for all queries), top 1M kept. Three queries per review:
- **HyDE (Llama):** one hypothetical included-study title + abstract, written by Llama-3.3-70B-Instruct (OpenRouter,
  CoreWeave fp16, no fallbacks, temperature 0) from the review's **selection criteria only** (CLEF criteria XML: types
  of studies, participants, interventions, outcome measures; no title or objectives), encoded with the MedCPT Article
  Encoder (the corpus encoder). 237 words on average; $0.013 for 17.
- **HyDE (Opus):** the same prompt with Claude Opus 5.5 (`anthropic/claude-opus-5.5-20260921`, provider Anthropic,
  temperature 0). Longer documents (299 words on average) despite the same "about 250 words" instruction; $0.37.
  max_tokens 2048 for both (Llama outputs ≤ 505 tokens, so the cap only matters for Opus).
- **Title:** the review title through the MedCPT Query Encoder (revision `d83a36cc`). Differs from HyDE in input text
  and encoder, so HyDE vs title is not a one-factor comparison; Llama vs Opus is (generator only).
Recall at **each review's own budget from entry 24** (its number of date-valid LitSense seeds, + 1, 2, 3 hops), so
every method hands the same number of candidates to the model. Every include counts as gold, including the CD006715
include outside the date range (unreachable for dense search; the entry-24 3-hop number counts it as found, so the
graph column for 3 hops reads 96.4 / 93.6, not 95.9 / 92.9).

| Budget (mean K per review) | Graph: LitSense + similar articles (entry 24) | Dense: title | Dense: HyDE Llama | Dense: HyDE Opus |
|---|---|---|---|---|
| seeds (133) | 16.5 / 22.8 | 42.0 / 41.0 | 50.1 / 52.2 | **52.3 / 59.3** |
| + 1 hop (3,401) | 67.9 / 70.9 | 87.3 / 90.1 | 89.9 / 92.8 | **90.8 / 93.0** |
| + 2 hops (44,417) | 87.4 / 88.8 | 97.6 / 98.6 | 98.7 / 99.2 | **99.3 / 99.1** |
| + 3 hops (~448,000) | 96.4 / 93.6 | 99.5 / 99.3 | 99.5 / 99.3 | 99.5 / 99.3 |
| Reviews at 100% abs, 1-hop / 2-hop budget | 4 / 8 | 8 / 13 | 9 / 14 | 10 / 15 |

Count for the graph from `results/expansion_val/reach{,2}.jsonl` (entry 24's text says 9 at 2 hops; the file gives 8).

Macro recall abstract level / content level. Fixed K (abs / content): title 37.6 / 38.7 at 100, 73.5 / 76.7 at 1k,
90.8 / 94.1 at 10k; HyDE Llama 49.9 / 52.3, 78.1 / 82.3, 94.7 / 97.6; HyDE Opus 45.1 / 51.3, 82.7 / 85.6, 94.6 / 95.8.
All three reach 98.7–99.5 / 99.2–99.3 at 100k.

- **Dense retrieval beats the similar-articles graph at every budget, with any query:** about 90% at the 1-hop budget
  (graph 68%) and about 99% at the 2-hop budget (graph 87%); the graph needs about 13× more candidates for 87%.
- **HyDE from the selection criteria adds a little over the review title**, most at small budgets (seed budget +8 to
  +10 abs; 1-hop +3; 2-hop +1). Not a one-factor comparison (text and encoder differ).
- **Opus vs Llama is a small difference on 17 reviews:** Opus better at the seed budget on 10 reviews, worse on 4 (+2.2
  abs macro), nearly tied from the 1-hop budget on (4 better, 2 worse; then 1 / 1). At fixed K = 100 Llama is ahead
  (49.9 vs 45.1). Not enough to prefer the 30× more expensive generator; both are cheap at this scale.
- **The graph's hard cases are easy for dense search:** CD012521 (graph 0 of 2 after 2 hops) 2 of 2 within the 1-hop
  budget for every query; CD008170 89–99% at the 2-hop budget (graph 68%).
- **Left at the 2-hop budget (Opus):** CD006715 92% (the include outside the date range) and CD008170 97%.
- Caveats: (1) MedCPT was trained on PubMed search logs (query → clicked article), which may include searches for these
  reviews' studies. (2) The LLMs have read the literature: the Llama document for CD005139 resembles the MARINA trial,
  so part of HyDE's gain may be recall of real studies; no labels or records of the review are in the prompt. (3) The
  qrels only cover the Boolean set: this is recall of the Boolean includes, not of all relevant studies.

**Stopping: fixed K vs a MedCPT score threshold (2026-11-24; `stop`, output `results/expansion_dense/stopping.jsonl`).**
Rules: top K; absolute score ≥ t; score ≥ top-1 score − d. (a) Leave-one-review-out: each rule's setting is the
cheapest one reaching the target macro recall on the other 16 reviews, applied to the held-out review. (b) Equal budget,
in-sample: best macro recall at the same mean number of candidates per review (shape comparison only).

| Opus HyDE, target 95% (LOO) | Recall abs | Reviews at 100% | Candidates mean (min–max) | 0.8B screening per review (max) |
|---|---|---|---|---|
| Fixed K (≈10.8k) | 93.9 | 12 | 9,976 (4,407–10,779) | 0.6 min (1 min) |
| Absolute score | 95.3 | 12 | 12,593 (1,052–42,422) | 0.8 min (3 min) |
| Relative to top-1 | 93.7 | 10 | 9,562 (362–54,492) | 0.6 min (3 min) |

| Equal mean budget (Opus HyDE) | 2k | 5k | 10k | 20k | 50k |
|---|---|---|---|---|---|
| Fixed K | **87.2** | **93.4** | 94.6 | **97.9** | 99.3 |
| Absolute score | 77.4 | 88.8 | 92.1 | 96.8 | 99.3 |
| Relative to top-1 | 82.5 | 90.6 | **95.3** | 95.5 | 98.4 |

- **The MedCPT score is not a better stopping signal than rank.** At equal budget, fixed K beats the absolute threshold
  by 3–10 points up to 20k for both HyDE generators (Llama: 85.4 vs 76.5 at 2k, 97.7 vs 94.3 at 20k); for the title
  query the threshold is ahead by about 1–2 points from 10k on. Scores do not transfer across reviews (top-1 66.5–74.9,
  score at rank 10k 56.4–64.6). The LOO gain of the threshold (95.3 vs 93.9) comes from spending more candidates.
- **The 99% target is unstable on 17 reviews:** for Llama HyDE every rule ends at 575k–737k candidates per review
  (CD006715's include outside the date range caps that review at 92%, so some folds need nearly perfect recall elsewhere),
  for Opus at 29k–65k.
- **Screening cost is small at these budgets** (0.8B slot model, 256 / 690 rec/s with abstract / title only, measured
  on the old server's 600 W card; this server's cards are 300 W Max-Q, and vLLM is not yet installed here): 10–30k
  candidates are 1–2 min per review, all 17 reviews in 10–30 min; the 4B (26 / 39 rec/s, no slot model or prefix cache
  measured) takes about 10× longer. A whole 1M list is about 1 h per review on the 0.8B.
- Next: stop on the **decision model's** scores instead (screen in rank order, stop when no include is predicted for a
  window); that signal is calibrated across reviews, the retrieval score is not.

**Are the includes dense retrieval ranks lowest also hard for the decision model? (2026-11-24; `hard`, output
`results/expansion_dense/hard_includes.csv`).** Per abstract-level include (416): rank in the Opus-HyDE list vs the
0.8B slot model's saved val score (step 2114, scored on the Boolean candidate set; entry 21) against its leave-one-
review-out threshold for 95% sensitivity (scripts/expansion_val.py `loo_thresholds`).

| Dense rank of the include | Includes | Kept by the model | Median P(include) |
|---|---|---|---|
| ≤ 1k | 268 | 95.9% | 0.848 |
| 1k–10k | 113 | 90.3% | 0.731 |
| 10k–100k | 33 | 93.9% | 0.693 |
| > 100k or not found | 2 | 2 of 2 | 0.684 |

- **Mostly different errors.** Spearman(dense rank, P) = −0.34 pooled, −0.36 to +0.12 within reviews with ≥ 8
  includes. Of each review's lowest-ranked include, the model keeps 16 of 17 (CD008170's at dense rank 195,778 with
  P 0.50; CD006715's include outside the date range with P 0.87). Only CD005139's two lowest (dense 16k–18k, P 0.05,
  threshold 0.076) are hard for both. So a larger retrieval budget is not wasted: the model would keep most of the
  includes found deep in the list.
- Caveat: "kept" is measured within the Boolean set; screening 10k–30k dense candidates per review with the same
  threshold passes more false positives (not measured, unjudged records).

## 31. Dense search + 0.8B screening on one val review (CD005139) vs the Boolean benchmark setting (2026-11-24)

Scripts: [scripts/expansion_dense_texts.py](scripts/expansion_dense_texts.py) (texts of the top 40k from the local
baseline XML), [scripts/expansion_dense_screen.py](scripts/expansion_dense_screen.py) (PyTorch scoring, OneJev's
`collect_slot_logits`), [scripts/expansion_dense_compare.py](scripts/expansion_dense_compare.py). Outputs
`results/expansion_dense/screen_CD005139.json`, `compare_CD005139.json`, `unjudged_top_CD005139.csv`; scores in
`runs/expansion_dense/screen/` (not committed). **One review, one seed: a pilot, not a result.**

**Setup:** CD005139 (anti-VEGF for neovascular AMD; 5,392 Boolean records, 112 abstract-level / 68 content-level
includes). Candidates: top 40,000 of the Opus-HyDE dense list (entry 30), date-limited; they contain all 112
includes and 4,707 of the 5,392 Boolean records. Model: **Cochrane → DTA stage 2, 0.8B, seed 1, last checkpoint**
(stage-1 adapter merged locally, stage-2 LoRA on top; the recipe of paper/NOTES.md 2026-11-24; val MAP 59.5 / 59.1).
Not vLLM (not installed on this server): PyTorch bf16 on GPU 0, **79.7 rec/s** (40k in 8.4 min; 85% with abstract).
Checks: 4,646 of 4,707 Boolean records get byte-identical text (61 differ only in PubMed's newer section-label casing);
scores vs the saved val scores Spearman 0.9995. Threshold: leave-one-review-out 95% abstract-level sensitivity of the
same model (0.257).

Abstract-level recall after reading the first N records in model order. "Boolean" = the standard benchmark setting
(model ranks the Boolean candidate set); "dense" = model ranks the 40k dense candidates, records outside the Boolean
set unjudged and counted as not relevant (lower bound):

| N read | 250 | 500 | 1,000 | 2,000 | 5,000 | read for 95% | read for 100% |
|---|---|---|---|---|---|---|---|
| Boolean + model | 71.4 | 84.8 | 95.5 | 99.1 | 100 | 997 | 3,385 |
| Dense 40k + model | 64.3 | 79.5 | 88.4 | 95.5 | 98.2 | 1,878 | 18,254 |
| Dense 40k + model, judged records only | 72.3 | 83.9 | 95.5 | 99.1 | 100 | 917 | 2,840 |
| Dense 40k, retrieval order (no model) | 25.0 | 30.4 | 48.2 | 63.4 | 90.2 | 8,810 | 17,522 |

Content level: Boolean + model 95% after 469 reads, dense + model after 652. Percentage metrics are not comparable
across the two lists (same includes, 7× more easy negatives): dense WSS@95% 90.3 vs 76.5, R@10% 98.2 vs 84.8,
MAP 42.2 vs 49.3. At the threshold: Boolean set 515 kept, 95 of 112 includes; dense 733 kept, 94 of 112, 243 of them
outside the Boolean set.

- **Without a Boolean query the reading cost for 95% recall roughly doubles on this review (about 1.9k vs 1.0k
  records), if every unjudged record is irrelevant.** On the judged records alone the model ranks as well as in the
  Boolean setting (917 vs 997 for 95%), so the whole difference is unjudged records ranked between the includes.
- **The last includes are the problem:** 100% needs 18k reads (Boolean 3.4k), because the 2 lowest includes have low
  model scores (entry 30: hard for both retrieval and model).
- **Unjudged records ranked high are mostly near-misses, not obvious errors:** top of the list are verteporfin PDT
  RCTs without anti-VEGF (TAP, VIP), anti-VEGF trials in non-AMD CNV (MINERVA, RADIANCE), dosing-schedule trials (TREND,
  TREX), aflibercept (VIEW subgroups), secondary analyses and letters on included trials (CATT, AURA); some may pass
  title/abstract screening, e.g. LAPTOP (ranibizumab vs PDT in polypoidal choroidal vasculopathy, rank 104 / 173).
- **Studies the Boolean search missed:** 4 unjudged records in the 40k are in the review's Cochrane reference lists
  (pub4, by PMID): a report of the included study VISION 2004 (PMID 24045343, dense rank 1,839, P 0.61, kept) and
  excluded-after-full-text studies Cohen 2008 (kept) and MIRA-1 2005 (2 reports, P 0.04, not kept). So at least 2
  title/abstract-relevant records were found and kept that the benchmark labels count as irrelevant.
  Availability check (2026-11-24): all 4 were in PubMed and MEDLINE-indexed long before the CLEF search limit
  (ED ≤ 2018-01-31; Entrez dates 2003-01-28, 2005-06-11, 2008-07-22, 2013-09-19; the dense search applies the ED range
  anyway). The Boolean query's structure is the likely reason they were missed (term check on 2026 baseline title,
  abstract and MeSH; Ovid not rerun):
  - VISION report: passes the RCT filter and the disease block, but has no anti-VEGF term and no angiogenesis-inhibitor
    MeSH, so it fails the intervention block.
  - Cohen 2008: a cost-effectiveness model; it names ranibizumab but has none of the RCT-filter text words and is not
    an RCT by publication type.
  - MIRA-1: rheopheresis, no anti-VEGF term.

  CLEF's own labels follow the Cochrane excluded list. All 37 excluded-list reports of pub4 that are in the Boolean set
  are labelled abstract-level include (and content-level exclude). By that rule all 4 records are missing
  abstract-level includes: 1 included report (VISION) and 3 excluded-after-full-text reports (Cohen 2008, MIRA-1 ×2).
  The model kept 2 of the 4 and missed both MIRA-1 reports (P 0.04; rheopheresis, not anti-VEGF).
  VISION as a study is not missing from CLEF: 5 of its other reports (PMIDs 16138974, 16138964, 17419956, 17509689,
  17585313) are in the Boolean set and labelled include at both levels. Only the 2013 secondary report 24045343 is
  absent. So the dense search found a missing include report, not a missing included study; CLEF counts recall per
  report.
- Next: judge the top unjudged records (e.g. the 243 kept outside the Boolean set) against the criteria (person or LLM
  judge, paper/NOTES.md "Labels outside the Boolean candidate set"); repeat on more reviews; vLLM for throughput.

## 32. Selection criteria for a review without fixed criteria, optimized with GEPA (pilot, 2026-11-24)

**Question:** for a review that has no proper selection criteria yet (interventions in schizophrenia and other
psychotic disorders; reviewers' include/exclude decisions from its search updates), can automatic prompt
optimization find criteria that make our decision model reproduce the reviewers' title/abstract decisions? Only the
criteria text is optimized; the model is fixed.

**Setup** ([scripts/gepa_criteria.py](scripts/gepa_criteria.py), [runs/gepa-criteria.sh](runs/gepa-criteria.sh),
criteria in [gepa/](gepa/README.md)):

- Data (`external/dspy/`, not committed; cleaned labels): train = 70% of `pure_dataset_u6.csv` (5,101 records, 433
  includes), val = 30% (2,187, 187), split stratified by label with same-title records kept together; test = u7,
  `pure_dataset_splits.csv` (both of its splits) without the 480 records (102 includes) that are the same paper as a
  u6 record (title or DOI): 5,267 records, 430 includes. The raw export `dataset_u7.csv` has the same records but
  134 differing labels on records not in u6 and marks re-found u6 papers as exclude; only its DOIs are used. The
  u6/u7 overlap is papers found again by the update search in another version (author format, abstract, DOI
  differ; only 28% identical abstracts), missed by exact deduplication.
- Scorer: OneJev-0.8B slot model distilled from the 9B + DTA teacher (entry 28, last checkpoint), training layout,
  PyTorch path. Records without abstract scored on the title; no record dropped.
- Seed: Cochrane-style criteria ("Types of studies / participants / interventions") written from all of the
  reviewers' I/E screening questions.
- GEPA 0.1.4 `optimize_anything`, one record per example, score = P(include) for an include and 1 − P(include) for
  an exclude; GEPA's train and val example sets class-balanced (every include + equal sample of excludes: 866 /
  374). Reflection LM sees 8 records per step: title, full abstract, predicted and expected probability. Reflection
  LM `anthropic/claude-sonnet-5.5` (OpenRouter), 10 proposals. Raw responses cached in the run dir.
- Cost: 10 calls, 90.6k input + 15.0k output tokens, **$0.33**; GPU about 10 min.

**Result** (all records, not balanced; sensitivity/specificity at P ≥ 0.5; ranking metrics over the whole set):

| Criteria | Set | Sens. | Spec. | MAP | WSS@95% | TNR@95% | R@20% |
|---|---|---|---|---|---|---|---|
| Seed | u6 val | 27.3 | 99.8 | 73.8 | 58.8 | 69.4 | 89.8 |
| GEPA pilot best | u6 val | **84.5** | 96.5 | **81.1** | **81.0** | **93.6** | **99.5** |
| Seed | **u7 test** | 29.5 | 99.5 | 70.2 | 63.8 | 74.5 | 90.7 |
| GEPA pilot best | **u7 test** | **86.3** | 97.2 | **85.6** | **81.7** | **93.9** | **99.1** |

GEPA val score (mean P of the right decision, balanced): seed 0.652, best 0.836 (proposal 4 of 10; proposal 1
already 0.828). u7 including the overlap records: best 86.5 / 97.0, MAP 87.2 (seed 28.6 / 99.5, 72.2). Test scored
once with the frozen seed and best criteria (`test_metrics.json`).

**Meaning:**
- The seed was far too narrow: it gave only about 30% of the reviewers' includes P ≥ 0.5. The optimized criteria
  admit registry records, protocols, post hoc / pooled / qualitative reports of trials, mixed severe-mental-illness
  samples with psychosis, and early-phase drug studies for schizophrenia, and exclude non-psychosis populations and
  studies without an intervention. Sensitivity +57 points for −2.3 specificity on u7.
- The ranking metrics, which were not optimized, improve as much (u7 TNR@95% 74.5 → 93.9, MAP +15), and u7 confirms
  the val numbers: no sign of overfitting to u6.
- One short run (10 proposals, 1 seed). Some statements look fitted to single records ("priming or vignette
  experiments", "Dutch trial register", "healthy volunteers" for schizophrenia drugs); a person who knows the review
  should check them. A longer run or a second seed would show which statements are stable.

## 33. Stage-2 negative ratio: 1 exclude per include instead of 3 (0.8B, 3 seeds, 2026-11-25)

**Question:** does the DTA stage 2 work as well with 1:1 rows (as in stage 1) as with the 1:3 rows of the release recipe?

**Run:** [runs/neg-ratio-check.sh](runs/neg-ratio-check.sh), release code. One factor: the stage-2 rows are a nested
1:1 subset of the 1:3 release rows (`data/dev/rows/dta_1to1`, 4,390 rows, all 2,195 includes;
`scripts/subsample_negatives.py --ratio 1 --seed 0`). Same start models (`runs/0.8B_cochrane_seed{1,2,3}`, OneJev-0.8B
`c02e305`), lr 1e-4, warmup 10%, 1 epoch, same seeds; fewer rows, so 63 instead of ~121 steps. Compared against the
release runs `0.8B_cochrane_dta_seed{1,2,3}`. Val = 17 CLEF TAR 2019 Intervention reviews, 27,870 records, last
checkpoint, fp32 readout. Outputs `runs/dev/0.8B_cochrane_dta1to1_seed{s}/`, comparison
`runs/neg-ratio-check.compare.txt`.

**Ranking** (paired per review, mean over 3 seeds, 95% bootstrap CI over reviews; A = 1:1, B = 1:3):

| Labels | Metric | 1:1 | 1:3 | A − B [CI] | A > B |
|---|---|---|---|---|---|
| abstract | MAP | 59.7 | 59.4 | +0.3 [−1.4, +2.8] | 10/17 |
| abstract | WSS@95% | 74.6 | 75.6 | −1.0 [−2.5, +0.2] | 7/17 |
| abstract | TNR@95% | 83.1 | 84.3 | −1.1 [−2.8, +0.2] | 7/17 |
| content | MAP | 58.6 | 56.8 | +1.7 [−0.3, +4.4] | 11/16 |
| content | WSS@95% | 84.1 | 84.5 | −0.4 [−0.9, −0.0] | 5/16 |
| content | TNR@95% | 91.8 | 92.2 | −0.4 [−0.9, −0.0] | 5/16 |

**Calibration** (`scripts/calibration.py`, abstract-level labels, all val records pooled; include rate 1.5%):

| Run | Mean P | ECE | Brier | Slope | Share P > 0.5 | Recall at P > 0.5 |
|---|---|---|---|---|---|---|
| 1:1, seeds 1/2/3 | 0.155 / 0.159 / 0.169 | 0.140 / 0.144 / 0.154 | 0.078 / 0.079 / 0.084 | 0.97 / 0.97 / 1.08 | 11.8–13.3% | 89–92% |
| 1:3, seeds 1/2/3 | 0.114 / 0.108 / 0.105 | 0.099 / 0.093 / 0.090 | 0.054 / 0.050 / 0.046 | 0.95 / 0.96 / 1.11 | 7.8–8.7% | 82–85% |
| either, prior-corrected (simulated) | 0.012–0.018 | 0.002–0.003 | 0.011–0.012 | unchanged | 0.2–0.5% | 8–23% |

Prior correction: each logit shifted by log(odds of the natural stage-2 include share / odds of the training ratio),
natural share = 2,195 / 147,988 = 1.48% (`data/dev/natural/rows/dta_natural`, built by
[runs/dta-natural-rows.sh](runs/dta-natural-rows.sh)), i.e. −3.10 for 1:3 and −4.20 for 1:1. Uses no val labels.
Simulated on the cached scores, not trained.

**Meaning:**
- 1:1 ranks as well as 1:3 (MAP within noise, WSS@95% about 1 point lower at abstract level, CI includes 0). It saves
  about 6 minutes per 0.8B run.
- The ratio moves the calibration level, not the slope: 1:1 raises every logit by about 0.7 (expected up to log 3 =
  1.1), so at a fixed 0.5 threshold it flags 12–13% of records instead of 8%. Both ratios overpredict at a 1.5% base
  rate.
- A constant prior correction from the training ratio brings both to the base rate (ECE 0.09–0.15 → 0.003). After it,
  a 0.5 threshold catches few includes; thresholds or stopping rules must be set on the corrected scale.
- Keep 1:3 (release recipe). Whether training at the natural ratio (148k rows, ~17× the steps) also changes ranking is
  open; its calibration level is expected to be close to the corrected scores.
- Update 2026-11-26 (entries 35, 36): the natural rows hold 2,160 includes after the extended leakage guard (1.46%,
  offsets 3.17 / 4.21); natural training is not better ranked, and stays 2–3× too high where the corrected 1:3 is
  calibrated.

## 34. OneJev 1.6 instead of OneJev 1.0 as start weights (0.8B, 3 seeds, 2026-11-25/26)

**Question:** does the newer OneJev release (OmniJev/OneJev1.6-0.8B `bcd88a38`) give a better screener than OneJev 1.0
(`c02e305`) once trained with our recipe? Information only: the decision to stay on 1.0 was taken before the result
(paper/NOTES.md 2026-11-25; 1.6 adds unreleased training data, so contamination with CLEF/Cochrane cannot be audited).

**Run:** [runs/onejev16-check.sh](runs/onejev16-check.sh), release code. One factor: the start weights (same
architecture, tokenizer, chat template and config, checked byte for byte). Same rows (`data/release/rows`: Cochrane,
DTA 1:3), hyperparameters and seeds as the release runs `0.8B_cochrane{,_dta}_seed{1,2,3}`, which are the comparison.
Zero-shot: both untuned models score the 17 val reviews. Val = 17 CLEF TAR 2019 Intervention reviews, 27,870 records,
last checkpoint, fp32 readout. Outputs `runs/dev/0.8B-oj16_*`, `runs/dev/0.8B_zeroshot_onejev{10,16}`; comparison
`runs/onejev16-check.compare.txt`. GPU 0, 22:23–05:46 (about 2.4 h per seed).

**Result** (paired per review, mean over 3 seeds, 95% bootstrap CI over reviews; A = 1.6, B = 1.0):

| Model | Labels | MAP A / B | A − B [CI] | WSS@95% A / B | A − B [CI] |
|---|---|---|---|---|---|
| untuned (zero-shot) | abstract | 24.1 / 20.2 | +3.8 [−1.1, +9.1] | 59.4 / 53.3 | +6.0 [+1.8, +10.6] |
| untuned (zero-shot) | content | 24.0 / 19.7 | +4.3 [−2.5, +11.6] | 66.0 / 55.9 | +10.1 [+4.2, +16.5] |
| Cochrane stage | abstract | 52.5 / 52.8 | −0.3 [−4.0, +4.9] | 57.0 / 60.1 | −3.0 [−7.7, +0.9] |
| Cochrane stage | content | 56.3 / 56.2 | +0.1 [−5.5, +6.0] | 76.3 / 78.6 | −2.3 [−6.9, +0.9] |
| Cochrane → DTA | abstract | 59.9 / 59.4 | +0.5 [−1.4, +3.0] | 74.8 / 75.6 | −0.8 [−2.4, +0.6] |
| Cochrane → DTA | content | 57.8 / 56.8 | +0.9 [−1.6, +3.8] | 84.4 / 84.5 | −0.1 [−0.7, +0.4] |

TNR@95% follows WSS@95% (final models: −0.9 abstract, −0.1 content).

**Meaning:**
- Untuned, 1.6 is the better screener (WSS/TNR@95% +6 to +11, CIs exclude 0). After our training the lead is gone:
  every difference of the final models is within ±1 and every CI includes 0.
- The training data, not the base release, sets the quality of the fine-tuned model. Staying on 1.0 costs nothing
  measurable; the paper's results do not hinge on one base checkpoint. A footnote at most.
- The 1.6 weights of all sizes (0.8B, 4B, 9B, 27B; checksums verified) are in the HF cache; not needed for the main line.

## 35. Stage 2 at the natural include share instead of 1:3 (0.8B, 3 seeds, 2026-11-25/26)

**Question:** does DTA stage 2 on every candidate of the 36 CLEF TAR 2018 DTA training topics (natural include share)
rank or calibrate better than 3 sampled excludes per include?

**Run:** [runs/dta-natural.sh](runs/dta-natural.sh), release code. Rows `data/dev/natural/rows/dta_natural`
([runs/dta-natural-rows.sh](runs/dta-natural-rows.sh)): 147,988 rows, 2,160 includes (1.46%). Start: the release
stage-1 models `runs/0.8B_cochrane_seed{1,2,3}` (OneJev 1.0), lr 1e-4, warmup 10%, 1 epoch, seeds 1–3. **Not one
factor:** 1 epoch is about 2,128 steps instead of about 121, and the rows follow the extended leakage guard (val,
test, test_other), which removes 92 rows (35 includes) that the release 1:3 rows still contain (paper/NOTES.md
"Leakage gap"). Val scored at step 120 (still in warmup) and at the last step. GPU 1, 23:30–06:41 (about 2.4 h per
seed, 1:3: about 12 min). Outputs `runs/dev/0.8B_cochrane_dtanatural_seed{s}/`; comparison
`runs/dta-natural.compare.txt`.

**Ranking** (paired per review, mean over 3 seeds; B = release 1:3, last checkpoint):

| Natural, checkpoint | Labels | MAP A / B | A − B [CI] | WSS@95% A / B | A − B [CI] |
|---|---|---|---|---|---|
| last | abstract | 59.1 / 59.4 | −0.3 [−2.3, +1.8] | 77.2 / 75.6 | +1.6 [−1.6, +5.0] |
| last | content | 53.8 / 56.8 | **−3.0 [−6.0, −0.3]** | 84.3 / 84.5 | −0.3 [−2.3, +1.7] |
| step 120 | abstract | 51.9 / 59.4 | −7.5 [−12.0, −3.7] | 71.7 / 75.6 | −3.9 [−6.4, −1.7] |
| step 120 | content | 51.5 / 56.8 | −5.3 [−8.7, −2.3] | 81.8 / 84.5 | −2.8 [−5.2, −0.9] |

Against 1:1 (entry 33), last checkpoint: MAP abs −0.6, content −4.8 [−9.2, −0.8]; WSS@95% abs +2.6, content +0.2.

**Calibration:** entry 36.

**Meaning:**
- Over the three ratios the trade-off is monotonic but small: more excludes per include lower content-level MAP
  (1:1 58.6, 1:3 56.8, natural 53.8) and raise abstract-level WSS@95% (74.6, 75.6, 77.2). Only natural vs 1:3 on
  content-level MAP has a CI that excludes 0.
- The natural share costs about 19× the steps and is not better calibrated than a prior-corrected 1:3 model (entry
  36). Nothing argues for it. Step 120 is no fair comparison (in warmup, lr not decayed).

## 36. Calibration of the stage-2 ratios: prior-shift correction, per-review correction, independence (2026-11-26)

**Question:** how well calibrated are the probabilities of the 0.8B Cochrane → DTA models trained at 1:1 (entry 33),
1:3 (release) and the natural share (entry 35); does a correction from the training prior fix them; can a per-review
correction help; can the decisions be treated as independent Bernoulli draws?

**Data:** the cached val score files (17 reviews, 27,870 records, last checkpoint, 3 seeds), nothing retrained.
Abstract-level include share 1.5%, content-level 1.0%. Scripts: [scripts/calibration.py](scripts/calibration.py),
[scripts/plot_reliability.py](scripts/plot_reliability.py) (also writes the corrected score files to
`runs/dev/priorshift/`), [scripts/threshold_metrics.py](scripts/threshold_metrics.py),
[scripts/review_prior.py](scripts/review_prior.py). Outputs in `results/calibration/`.

**Prior-shift correction:** p' = sigmoid(logit p − logit π_train + logit π_target), with π_train the include share of
the model's stage-2 rows (1:1: 50.0%; 1:3: 26.1%, 2,195 / 8,420, some topics have fewer than 3 excludes per include;
natural: 1.46%) and π_target the natural DTA share (2,160 / 147,988 = 1.46%). Offsets 4.21 / 3.17 / 0. Training data
only; no val label. Monotonic within a model, so every ranking metric is unchanged (checked: MAP, WSS@95%, TNR@95%
identical per review).

**Pooled calibration** (abstract level, mean over 3 seeds; CITL = calibration-in-the-large, intercept with slope 1):

| Run | Mean P | O/E | CITL | Slope | Brier | NLL | ECE | Share P > 0.5 | Recall at P > 0.5 |
|---|---|---|---|---|---|---|---|---|---|
| Cochrane stage only | 0.116 | 0.13 | −3.19 | 0.88 | 0.049 | 0.170 | 0.101 | 7.1% | 72% |
| 1:1 raw | 0.161 | 0.09 | −4.00 | 1.01 | 0.080 | 0.256 | 0.146 | 12.4% | 90% |
| 1:3 raw | 0.109 | 0.14 | −3.22 | 1.01 | 0.050 | 0.160 | 0.094 | 8.2% | 83% |
| natural, step 120 | 0.032 | 0.47 | −1.00 | 0.90 | 0.015 | 0.058 | 0.017 | 0.9% | 24% |
| natural, last | 0.038 | 0.40 | −1.15 | 1.23 | 0.014 | 0.057 | 0.023 | 0.9% | 28% |
| 1:1 corrected | 0.013 | 1.18 | +0.22 | 1.01 | 0.012 | 0.045 | 0.003 | 0.3% | 12% |
| **1:3 corrected** | 0.015 | **0.97** | **−0.05** | 1.01 | **0.011** | **0.044** | **0.002** | 0.4% | 17% |

Content level after correction: O/E 1:1 0.77, 1:3 0.63, natural 0.26.

Reliability diagram (log-log, log-spaced bins, raw and corrected): `results/calibration/reliability_dta_ratio.png`
(bin values in the `.csv`). Raw, every curve lies below the diagonal and the three run roughly parallel; corrected,
1:1 and 1:3 follow the diagonal from about 1e-4 to 0.6, natural stays 2–3× too high.

**Threshold metrics** (1:3, abstract level, records pooled; `results/calibration/threshold_metrics.txt`):

| Cutoff | Version | Precision | Recall | F1 | Records flagged | F1, mean over reviews |
|---|---|---|---|---|---|---|
| 0.5 | raw | 15.2 | 83.3 | 25.7 | 8.2% | 44.4 |
| 0.5 | corrected | 64.7 | 16.8 | 26.3 | 0.4% | 33.7 |
| 0.1 | raw | 6.1 | 97.0 | 11.5 | 23.6% | 28.1 |
| 0.1 | corrected | 23.9 | 65.1 | 34.9 | 4.1% | 50.3 |

Best F1 over all cutoffs (chosen on val, oracle) 41.4 for both: the correction moves the cutoff, not the ranking.

**Per-review correction** (`results/calibration/review_prior.txt`; per review, mean over reviews then seeds; 1:3,
abstract level):

| Correction | Median O/E | Spread of O/E across reviews | Brier ×100 | F1@0.5 | F1@0.2 | F1@0.1 |
|---|---|---|---|---|---|---|
| global (above) | 1.36 | ×2.1 | 2.82 | 33.7 | 53.1 | 50.3 |
| EM prior estimate per review (Saerens et al. 2002; no labels) | 1.79 | ×670 | 4.06 | 26.9 | 23.5 | 23.2 |
| true include share per review (oracle, uses labels) | 1.31 | ×1.8 | 2.69 | 34.1 | 49.0 | 54.0 |

EM collapses to 0 includes in 7 of 17 reviews and overshoots in others (CD008170: 823 estimated, 88 true, global 262).
1:1 and natural show the same pattern.

**Independence test** (1:3 corrected, abstract level): if records were independent Bernoulli draws with the corrected
P, a review's include count would have mean ΣP and SD √ΣP(1−P). z = (true − ΣP) / SD over 17 reviews × 3 seeds: mean
1.59, SD **4.55** (expected 1), |z| > 2 in **59%** (expected 5%). Examples (seed 1): CD005139 112 true vs ΣP 44
(z +11.5), CD008170 88 vs 262 (z −11.9), CD010526 21 vs 5 (z +8.3). Total over 17 reviews: 416 true vs ΣP 372–479 by
seed (2–3 SD off).

**Meaning:**
- The training ratio sets the calibration level, not the slope (≈ 1.0 for all). The raw offset matches the prior
  shift predicted from the training include share (1:3: CITL −3.22 vs 3.17 expected; 1:1: −4.00 vs 4.21).
- One constant from the training data makes 1:3 (and 1:1) well calibrated pooled at abstract level (O/E 0.97, ECE
  0.002), better than training at the natural share (O/E 0.40), at no training cost and with the ranking unchanged.
  This corrects entry 33's expectation that natural training would land close to the corrected scores: it stays 2–3×
  too high, and the gap grows with training (O/E 0.47 at step 120, 0.40 at the end). The cause is not tested.
- Content-level probabilities stay too high after the correction (O/E 0.63): the model learns abstract-level
  inclusion.
- Calibrated across reviews, not within one. Per review the include rate is off by about 2× either way; a per-review
  prior correction cannot fix it, even with the true share (spread ×2.1 → ×1.8), and the label-free EM estimate fails.
  Most of the per-review error is a different score shape per review, not a different prior.
- The decisions are not independent: per-review include counts are about 20× over-dispersed (4.55²) against
  independent Bernoulli draws; errors share a review-level shift (logit P(include | record, review r) = logit p + u_r,
  SD of u_r roughly 0.7). ΣP is no reliable per-review estimate of the includes, and intervals or stopping rules that
  assume independence are about 4.5× too narrow. Ranking metrics, WSS/TNR and a global fixed threshold do not depend
  on independence.
- F1 at a fixed cutoff mostly shows where the cutoff sits on the probability scale; for screening (recall near 95%)
  the correction changes nothing. Its use is interpretable probabilities, not better decisions.
- For the paper: report the corrected probabilities with pooled calibration (Brier, O/E, CITL, slope, reliability
  diagram) at abstract level, and state the per-review spread and the over-dispersion as limits; no per-review
  calibration claim, no ΣP-based stopping.

## 37. Stage 2 on the cleaned DTA part of the official CLEF TAR 2019 development set: 1:1 vs 1:3 (0.8B, 3 seeds, 2026-11-26)

**Question (user):** with 3× the stage-2 data, is 1:1 now as good as 1:3 at a comparable number of steps? And how do
the new rows compare with the old 36-topic release rows?

**Data** ([scripts/build_dta71.py](scripts/build_dta71.py), `data/dev/dta71/`; paper/NOTES.md "Data", rules of
2026-11-26): the 72 DTA topics of the 2019 development set (2018 Task 2 Training + Testing, "full" abstract-level
qrels) minus CD011686 (a test review) = 71 topics; criteria from the Cochrane pages with tables removed (CLEF format),
11 topics fetched on 2026-11-26 (5 with full criteria from PMC); strict leakage guard (6,510 pool records left out by
PMID, 8 fetched records by title); records without abstract dropped. Nested sampling: one fixed random exclude order
per topic (seed 0); 1:3 takes the first 3 valid excludes per include, 1:1 the first one (1:1 ⊂ 1:3). Rows: 1:1
14,238, 1:3 28,473 (one topic 3 excludes short), 7,119 includes (old release: 2,160 includes, 36 topics, 1:2.84).

**Runs** ([runs/dta71-ratio.sh](runs/dta71-ratio.sh); `runs/dev/0.8B_cochrane_dta71_{1to1,1to3}_seed{1,2,3}`): start
= release stage-1 models `runs/0.8B_cochrane_seed{s}` (old stage-1 rows; val unaffected), release code, lr 1e-4,
warmup 10%, 1 epoch (1:1 ~205 steps, 20 min; 1:3 408 steps, 31 min per seed), last checkpoint. One factor in A vs
B: the ratio (and with it the steps). Output: `runs/dta71-ratio.compare.txt`.

17 val reviews (content level 16), mean over 3 seeds per review, then over reviews; paired 95% bootstrap CI:

| | MAP abs | WSS@95% abs | TNR@95% abs | MAP content | WSS@95% content |
|---|---|---|---|---|---|
| 1:1 (71 topics) | 61.0 | 78.2 | 87.0 | 56.9 | 84.2 |
| 1:3 (71 topics) | 61.2 | 78.1 | 87.0 | 56.4 | 84.7 |
| old release 1:3 (36 topics) | 59.4 | 75.6 | 84.3 | 56.8 | 84.5 |
| 1:1 − 1:3 | −0.2 [−1.1, +0.7] | +0.0 [−1.1, +1.0] | −0.0 [−1.2, +1.1] | +0.6 [−0.3, +1.6] | −0.5 [−1.2, +0.0] |
| 1:1 − old | +1.6 [−0.2, +3.4] | +2.5 [−0.0, +5.4] | +2.7 [−0.1, +5.8] | +0.1 [−2.1, +2.3] | −0.3 [−2.2, +2.0] |
| 1:3 − old | **+1.8 [+0.3, +3.5]** | +2.5 [−0.1, +5.6] | +2.7 [−0.2, +6.2] | −0.5 [−2.7, +1.7] | +0.2 [−1.4, +2.3] |

Per-seed MAP abs / content: 1:1 61.6/59.2, 61.3/56.2, 60.2/55.4; 1:3 61.5/58.7, 61.7/55.7, 60.4/54.8.

**Calibration** (val, prior-shift corrected from 0.5 / 0.25 to the natural include share of the 71 topics, 1.75%;
mean over seeds): abstract level O/E 1.09 (1:1) vs 0.87 (1:3), CITL +0.08 vs −0.19, slope 1.17 vs 1.08, Brier 0.011
both, ECE 0.003 both; content level O/E 0.70 vs 0.56. Raw O/E 0.09 (1:1) vs 0.14 (1:3). 1:1 varies more across seeds
after correction (abs O/E 0.84–1.23 vs 0.77–0.93).

**Meaning:**
- With 3× the data the ratio does not matter for ranking: all 1:1 − 1:3 CIs include 0 and are narrow (within ±1.6).
  1:1 costs half the steps. Entry 33 (old data) found the same direction.
- The cleaned official dev data is at least as good as the old 36-topic rows: +1.6 to +1.8 MAP abs, +2.5 WSS@95% abs,
  content level unchanged. Several factors changed at once (topics, criteria tables, guard, ratio rule), so this shows
  the cleaning costs nothing, not which change helps.
- Both ratios are calibrated at abstract level after the one-constant correction (entry 36 confirmed on new data).
- **Decision (user, 2026-11-26): stage 2 = 71 topics at 1:1** (balanced, the common default; 1:3 is no better at
  twice the steps; paper/NOTES.md). Open: does Cochrane pretraining still
  add value with the larger stage 2? Yes: entry 38 (−15.0 MAP abs without it, 1:3 rows).

## 38. Is Cochrane pretraining still needed with the larger stage 2? (0.8B, 3 seeds, 2026-11-26)

**Question (user):** with 3× the stage-2 data (entry 37), does stage 1 still add value?

**Runs** ([runs/dta71-nopretrain.sh](runs/dta71-nopretrain.sh); `runs/dev/0.8B_base_dta71_1to3_seed{1,2,3}`): stage 2
on the dta71 1:3 rows of entry 37, started from the OneJev-0.8B base (pinned revision) instead of the stage-1 model;
everything else as entry 37 (lr 1e-4, warmup 10%, 1 epoch, 408 steps, last checkpoint). One factor: the start model.
Compared with `runs/dev/0.8B_cochrane_dta71_1to3_seed{s}`. Run on the 1:3 rows only; not repeated at 1:1, the final
ratio (user, 2026-11-26; 1:1 and 1:3 rank the same, entry 37). Output: `runs/dta71-nopretrain.compare.txt`.

17 val reviews (content level 16), mean over 3 seeds per review, then over reviews; paired 95% bootstrap CI:

| | MAP abs | WSS@95% abs | TNR@95% abs | MAP content | WSS@95% content | TNR@95% content |
|---|---|---|---|---|---|---|
| no pretraining → DTA 71 | 46.2 | 71.2 | 79.7 | 39.7 | 74.7 | 82.1 |
| Cochrane → DTA 71 | 61.2 | 78.1 | 87.0 | 56.4 | 84.7 | 92.4 |
| difference | **−15.0 [−21.9, −7.9]** | **−6.9 [−12.3, −1.9]** | **−7.2 [−13.0, −1.8]** | **−16.7 [−24.8, −8.6]** | **−10.0 [−16.7, −4.4]** | **−10.3 [−17.0, −4.5]** |

Per-seed MAP abs / content without pretraining: 47.3/40.7, 45.7/38.3, 45.6/39.9. Better without pretraining in 2 of 17
reviews (MAP abs) and 1 of 16 (WSS@95% content).

**Meaning:**
- Cochrane pretraining stays: every metric is worse without it, every CI excludes 0, at both label levels.
- More stage-2 data narrows the gap only a little: entry 29 (36 topics) had DTA only 41.7 vs 59.7 MAP abs (−18); now
  46.2 vs 61.2 (−15). At content level the model without pretraining stays near 39–40 MAP: the final-decision
  knowledge comes from the Cochrane data, as the paper's framing says (scarce title/abstract labels, plentiful final
  decisions).
- Training loss on the DTA rows was only 4–6% higher without pretraining (step 180), so the gain is in transfer to
  new reviews, not in fitting the stage-2 data.

## 39. Jev: several records per call, and call-to-call noise (pilot on one test review, 2026-11-28)

**Question (user):** the Decisions API bills the state (the review's criteria) once per call. Asking several
records as separate questions in one call would cut a Jev test run from about $4.3 to $1.5 (8 records per call). Does
it change the scores?

**Run** ([scripts/jev_batch_check.py](scripts/jev_batch_check.py); cache `results/jev_batch_check/CD011977/`): the
release request of our final models (`data/release/rows/benchmark/test.jsonl`: full-text criteria as state, record
in the question), `typesafe/jev-1.14` (every response: `-20261014`), test review CD011977 (195 records, 49
abstract-level includes). Four runs over the same records: one record per call (question `include`) twice, and 8
records per call (questions `q0`..`q7`) in file order and after a seeded shuffle. Labels are never sent. 0 failed
calls; $0.012 per single run, $0.005 per batched run, $0.034 in total. **Test review used:** no choice is made on
its scores (only whether the batched scores equal the single ones); `single_a` is the one-record-per-call release
request and can be reused for this review in the full Jev test run.

| vs `single_a` | identical scores | mean abs diff | max abs diff | Spearman | AP abs |
|---|---|---|---|---|---|
| `single_a` | – | – | – | – | 80.5 |
| `single_b` (same requests again) | 62.6% | 0.0090 | 0.09 | 0.982 | 80.9 |
| `batch8_order` | 64.6% | 0.0079 | 0.11 | 0.985 | 79.8 |
| `batch8_shuffled` | 60.5% | 0.0089 | 0.07 | 0.984 | 80.6 |

AP: mean over 200 random tie-breaks (Jev returns two decimals).

**Meaning:**
- **Jev is not deterministic:** the same request twice gives a different score for 37% of the records (up to 0.09).
  So a single Jev run has noise of its own; small MAP differences between Jev inputs (entries 1–8) can be within it.
- **Batching adds no difference beyond that noise:** batched vs single differs as much as single vs single, in either
  grouping, and AP stays within 79.8–80.9. One review and 195 records cannot rule out a small systematic effect.

## 40. Zero-shot Jev on the 20 test reviews with our models' request (2026-11-28)

**Run** ([scripts/jev_release.py](scripts/jev_release.py); cache `results/jev_release/test/typesafe_jev-1.14/`, scores
`results/jev_release/test/scores.csv`, `per_review.csv`): `typesafe/jev-1.14` (every response `-20261014`) gets exactly
the release request of our final models (`data/release/rows/benchmark/test.jsonl`: full-text selection criteria as
state, the `include` question with the record), one record per call, label removed. All 20 test reviews, 41,996
records; CD011977 reused from entry 39 (`single_a`, the same request). 0 failed calls, $3.19. **Test touched once**
for this configuration; Jev is a pinned, frozen model and nothing was chosen. One run: Jev is not deterministic (entry 39).
Metrics: [release/screener/metrics.py](release/screener/metrics.py), the scorer of our models (ties by record id;
mean over 20 random tie-breaks differs by ≤ 0.4).

| Jev, release request | Labels | MAP | WSS@95% | TNR@95% | R@10% |
|---|---|---|---|---|---|
| | abs (20) | 53.8 | 64.5 | 72.9 | 74.7 |
| | content (18) | 62.0 | 82.2 | 89.7 | 91.4 |

Final models (last checkpoint, vLLM scores from `runs/test-final.sh`) minus Jev, same records, per review, paired 95%
bootstrap CI over reviews (0.8B: mean of 3 seeds per review):

| Model − Jev | MAP abs | WSS@95% abs | MAP content | WSS@95% content |
|---|---|---|---|---|
| 0.8B | +5.3 [−0.4, +11.6] (15/20) | **+7.8 [+1.9, +13.8]** (16/20) | −3.9 [−10.5, +3.0] (6/18) | −0.3 [−3.9, +4.3] (8/18) |
| 4B | **+11.6 [+7.2, +16.5]** (17/20) | **+12.1 [+6.6, +18.1]** (19/20) | **+8.2 [+3.1, +13.7]** (11/18) | +3.4 [−0.2, +8.8] (13/18) |
| 9B | **+14.4 [+8.6, +20.9]** (17/20) | **+12.8 [+6.6, +19.3]** (16/20) | **+8.8 [+3.5, +15.1]** (12/18) | **+4.1 [+0.4, +10.0]** (11/18) |

**Meaning:**
- With the same request, the 4B and 9B models beat zero-shot Jev on MAP at both label levels; the 0.8B beats it on
  abstract-level WSS@95% and is level at content level.
- Jev with our request is below its earlier test runs with the LGAR input (57.9 MAP abs, entry 1) and the review
  abstract (61.2, entry 3); those used BM25 tie-breaking and other inputs (entry 3 chosen on test), so they are not
  the comparison for the paper.

## 41. Untrained base models vs the final fine-tuned models, val + all 31 test reviews (2026-11-28)

**Run** ([runs/score-base.sh](runs/score-base.sh), [scripts/base_report.py](scripts/base_report.py); scores
`runs/final/base_<size>_seed0/vllm/`, report `results/base/report.md`): OneJev 1.0 at 0.8B, 4B and 9B (pinned
revisions in `release/screener/model.py`), no adapter, exported like `model.merge` and scored with the same vLLM
scorer, release input and fp32 readout as the final models (`scripts/score_vllm.py`; GPU 0: 9B, GPU 1: 4B then 0.8B).
Val (17), test (20 Intervention) and test_other (11). **Test and test_other scored once (frozen published models,
no choice made).** Compared with the final models of entries 37/38 (last checkpoint; 0.8B mean of seeds 1-3, 4B and
9B seed 1) on the same records. MAP / TNR@95%, macro over reviews, abstract / content level; paired difference with
95% bootstrap CI over reviews.

| test (20) | MAP abs | MAP content | TNR@95% abs | TNR@95% content | rec/s |
|---|---|---|---|---|---|
| untrained 0.8B | 20.7 | 15.9 | 52.4 | 58.8 | 276 |
| untrained 4B | 45.9 | 49.9 | 66.2 | 82.7 | 55 |
| untrained 9B | 54.1 | 58.6 | 74.2 | 90.2 | 29 |
| fine-tuned 0.8B | 59.1 | 58.1 | 81.0 | 89.1 | 271 |
| fine-tuned 4B | 65.4 | 70.2 | 85.7 | 93.0 | 55 |
| fine-tuned 9B | 68.2 | 70.8 | 86.3 | 93.8 | 29 |

Gain from fine-tuning, MAP abs (CI; reviews better): test 0.8B +38.4 (27.7 to 49.6; 19/20), 4B +19.5 (15.2 to 24.0;
20/20), 9B +14.1 (8.9 to 20.1; 19/20). Val: +40.0, +24.4, +14.6 (untrained 20.2 / 42.8 / 54.7). test_other (11):
+23.5 (15.1 to 31.2), +8.3 (2.0 to 15.2), +4.7 (-0.1 to 9.0) (untrained 18.9 / 36.5 / 41.0).

**Meaning:**
- Fine-tuning helps at every size, most for the smallest model; the untrained 0.8B is close to BM25 on MAP. The
  fine-tuned 0.8B beats the untrained 9B at the abstract level (59.1 vs 54.1) at nine times the speed; at the
  content level they are on par.
- Unlike Dinzinger et al. (decision fine-tuning adding nothing over the untuned model on TREC DL/BEIR), screening
  needs the fine-tuning. The old-recipe oddity (9B untuned WSS@95 abs above fine-tuned, entry 22) does not hold for
  the final recipe (val WSS@95 abs 75.3 untrained vs 83.3).
- On the 11 other review types the gain shrinks with size; for the 9B it is not clearly above zero at the abstract
  level. The stage-2 training (DTA topics) helps less there than on Intervention.
- Untrained and fine-tuned speeds agree (same architecture and input); differences are run-to-run noise.

## 42. Jev and LGAR on the other 11 CLEF TAR 2019 test reviews; all systems by review type (2026-11-28)

**Runs** (user: complete the test scoring of both baselines on all 31 CLEF TAR 2019 Task 2 test reviews):
- **Jev:** [scripts/jev_release.py](scripts/jev_release.py) `--split test_other`, as entry 40 (release request, one
  record per call). 11 reviews (DTA 8, qualitative 2, prognosis 1), 40,425 records, 0 failed calls, $2.12, every
  response `jev-1.14-20261014`. Cache `results/jev_release/test_other/`.
- **LGAR:** as the Intervention re-run (LGAR's prompt code at the pinned commit, Llama-3.3-70B via OpenRouter, CoreWeave
  fp16, no fallbacks; monoT5-3B ties), with LGAR's own `info.json` of each type (`dta`, `qualitative`, `prognosis`;
  same prompt and configuration as for Intervention). [scripts/lgar_openrouter.py](scripts/lgar_openrouter.py) and
  [scripts/lgar_rerank.py](scripts/lgar_rerank.py) `--split test_other` (records: release `data.clef2019("test_other")`,
  the same 40,425 pairs). 40,425 ok, 0 parse or API failures, $25.69; monoT5 on GPU 0. Outputs
  `results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq/{scores,final_ranking,per_review}_test_other.csv`.
- Test touched once for each of these frozen configurations. Our models: the frozen final models of entry 40
  (`runs/test-final.sh`, last checkpoint; 0.8B mean of 3 seeds per review).

All systems scored with [release/screener/metrics.py](release/screener/metrics.py) on the same records (LGAR: its
final rank, so no ties; LGAR Intervention MAP abs 56.8, as published and as entry 28). Per review:
`results/jev_release/per_review_all_systems_by_type.csv`. Macro mean over the reviews of each type:

| Type | Labels | n | MAP LGAR / Jev / 0.8B / 4B / 9B | WSS@95% LGAR / Jev / 0.8B / 4B / 9B |
|---|---|---|---|---|
| Intervention | abs | 20 | 56.8 / 53.8 / 59.1 / 65.4 / 68.2 | 68.6 / 64.5 / 72.3 / 76.6 / 77.3 |
| Intervention | content | 18 | 50.8 / 62.0 / 58.1 / 70.2 / 70.8 | 82.7 / 82.2 / 81.9 / 85.6 / 86.3 |
| DTA | abs | 8 | 35.0 / 44.6 / 44.7 / 46.4 / 47.1 | 66.2 / 65.7 / 73.7 / 75.5 / 75.4 |
| DTA | content | 8 | 30.5 / 38.8 / 37.2 / 34.9 / 33.9 | 75.3 / 76.8 / 80.3 / 81.4 / 80.3 |
| qualitative | abs | 2 | 28.2 / 29.7 / 25.5 / 30.9 / 29.9 | 79.4 / 76.8 / 75.8 / 84.2 / 85.1 |
| qualitative | content | 1 | 37.7 / 42.3 / 38.4 / 46.3 / 55.5 | 91.6 / 91.2 / 89.6 / 90.9 / 91.6 |
| prognosis | abs | 1 | 67.9 / 60.1 / 57.8 / 60.1 / 65.6 | 73.4 / 62.0 / 67.3 / 70.6 / 72.3 |
| prognosis | content | 1 | 52.6 / 50.5 / 43.5 / 47.7 / 51.1 | 82.6 / 72.6 / 79.2 / 78.1 / 80.7 |
| all 31 | abs | 31 | 49.7 / 50.1 / 53.2 / 58.1 / 60.2 | 68.9 / 65.5 / 72.7 / 76.6 / 77.2 |
| all 31 | content | 28 | 44.6 / 54.2 / 50.9 / 58.4 / 59.0 | 80.9 / 80.6 / 81.6 / 84.3 / 84.6 |

DTA, paired 95% bootstrap CI over the 8 reviews (model − baseline; reviews where the model is better):

| | MAP abs | WSS@95% abs | MAP content | WSS@95% content |
|---|---|---|---|---|
| 9B − Jev | +2.6 [−6.8, +11.5] 5/8 | **+9.7 [+2.9, +17.1]** 7/8 | −4.9 [−13.9, +2.3] 4/8 | **+3.5 [+0.9, +6.9]** 7/8 |
| 4B − Jev | +1.8 [−7.0, +11.0] 4/8 | **+9.8 [+2.3, +17.2]** 7/8 | −3.8 [−10.6, +2.1] 3/8 | **+4.6 [+1.4, +8.3]** 6/8 |
| 0.8B − Jev | +0.1 [−8.3, +8.6] 5/8 | **+8.0 [+1.2, +15.2]** 6/8 | −1.5 [−15.7, +12.8] 4/8 | **+3.4 [+0.4, +6.7]** 5/8 |
| 9B − LGAR | **+12.1 [+5.8, +19.0]** 8/8 | **+9.2 [+2.9, +18.4]** 8/8 | +3.4 [−6.4, +12.6] 5/8 | **+5.1 [+0.7, +10.6]** 6/8 |
| 4B − LGAR | **+11.4 [+6.1, +17.8]** 8/8 | **+9.3 [+2.9, +18.1]** 8/8 | +4.4 [−1.3, +10.2] 5/8 | **+6.2 [+1.3, +12.4]** 6/8 |
| 0.8B − LGAR | **+9.7 [+5.3, +15.2]** 8/8 | **+7.5 [+1.2, +17.1]** 8/8 | +6.7 [−7.8, +19.6] 5/8 | **+5.0 [+0.5, +11.0]** 6/8 |

**Meaning:**
- **DTA is not zero-shot by review type for our models:** stage 2 trains on the 71 DTA topics of the CLEF TAR 2019
  development set (other reviews; the leakage guard holds). Jev and LGAR have no screening training. Say so wherever
  DTA is compared.
- On DTA our models beat both baselines on WSS@95% at both label levels and LGAR on abstract-level MAP (8/8 reviews);
  MAP against Jev is level (CIs include 0), and at content level the larger models are slightly below Jev (CI
  includes 0). Model size does not help on DTA (MAP 44.7 / 46.4 / 47.1 abs).
- Qualitative (2 reviews) and prognosis (1) are examples, not category means; on prognosis LGAR is best.
- Over all 31 reviews the order is the same as on Intervention: 9B ≥ 4B > 0.8B > Jev ≈ LGAR (abstract-level MAP);
  at content level Jev is ahead of the 0.8B.

## 43. Search without a Boolean query: Llama HyDE → MedCPT top 50k → final 0.8B, val + test (2026-11-28)

Scripts: [scripts/dense_search.py](scripts/dense_search.py) (`hyde`, `search`, `rows`, `report`),
[runs/dense-search.sh](runs/dense-search.sh) (scoring, [scripts/score_vllm.py](scripts/score_vllm.py) unchanged).
Outputs `results/dense_search/report.md`, `per_review.csv`, `rows.log`; scores in
`runs/final/0.8B_cochrane_lr0.0001_dta_seed{1,2,3}/vllm_dense/` (not committed). **Setting frozen 2026-11-28 (user)
before scoring; test touched once with it.**

**Setup** (paper/NOTES.md, "Experiment: search without a Boolean query"): the 17 val + 20 test CLEF TAR 2019
Intervention reviews. Query: one hypothetical included-study abstract written by Llama-3.3-70B from the selection
criteria only (HyDE, entry 30), MedCPT Article Encoder, exact search over our MedCPT embeddings of the PubMed baseline
2026 (40M records), limited to the review's CLEF Entrez-date range. Candidates: **top K = 50,000 per review**
(1.85M records per seed; 0 dropped, records without abstract scored on the title). Model: the **final 0.8B**
(Cochrane → DTA, `0.8B_cochrane_lr0.0001_dta`, seeds 1–3, last checkpoint) in vLLM 0.34.0, served as trained.
Reference: the same model on the Boolean set (the benchmark records; scores of the frozen final run).
- Labels: CLEF qrels, abstract- and content-level. **They judge only the Boolean set: a retrieved record outside it is
  counted as irrelevant**, so every dense number below is a lower bound on precision and workload efficiency (entry 31
  found title/abstract-relevant records among them).
- Threshold: highest P with pooled abstract-level sensitivity ≥ target on val (leave-one-review-out on val; all 17
  val reviews for test), fitted separately for the dense and the Boolean setting. Targets 90% and 95%.
- Record text comes from the local baseline XML, not E-utilities: of the Boolean records inside the top 50k, 39,984
  prompts are identical to the benchmark rows and 415 differ (text updates between the baseline and the benchmark
  fetch).
- Speed: 304 rec/s mean over the 111 review runs (239–507), 101 min per seed for all 37 reviews on one GPU.

Macro over reviews (all 37 have an abstract-level include), mean over 3 seeds:

| | Split | Dense (top 50k) | Boolean set |
|---|---|---|---|
| Includes retrieved, abs / content | test | 98.3 / 99.9 | 100 / 100 |
| | val | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at the 95% threshold, abs / content | test | **91.4 / 96.9** | 91.0 / 96.8 |
| | val (LORO) | 92.9 / 98.9 | 93.7 / 99.6 |
| Records kept per review at the 95% threshold | test | 1,437 (1,144 unjudged) | 308 of 2,100 |
| | val | 1,559 (1,224 unjudged) | 350 of 1,639 |
| Sensitivity at the 90% threshold, abs / content | test | 85.2 / 95.2 | 84.3 / 95.1 |
| Records kept per review at the 90% threshold | test | 651 (445 unjudged) | 209 of 2,100 |
| Reads for 95% abs recall in model order, median | test (18) | 1,053 (judged only 167) | 172 |
| | val (15) | 412 (judged only 79) | 80 |

- Seed spread, test, 95% target: dense sensitivity abs 89.9–92.9, Boolean 89.9–91.9; kept dense 1,265–1,689.
- Per review, test (sensitivity abs at 95%, seed mean, dense − Boolean): 7 better, 2 worse, 11 equal; mean +0.4 points
  (range −4.4 to +4.8). Val: 2 / 3 / 12, mean −0.8.
- Reads for 95%: medians over the reviews where the top 50k hold ≥ 95% of the includes (test 18 of 20; not CD011571,
  13 of 15 retrieved, and CD012551, 62 of 68; val 15 of 17, not CD006715 and CD011380), the same reviews for both
  columns.
- Missed by retrieval (seed independent): test 6 reviews lose 1–7 abs includes (CD011571 2 of 15, CD012551 6 of 68,
  CD012069 7 of 320); content-level, only CD012069 loses 4 of 245.

**Meaning:**
- **Without a Boolean query, the 0.8B finds as many of the CLEF includes as with one:** at the val-fitted threshold,
  sensitivity on test is 91.4 vs 91.0 (abs) and 96.9 vs 96.8 (content). The 1.7% of abstract-level includes the
  search misses are offset by model ranking; content-level includes are almost all retrieved (99.9%).
- **The price is reading volume, as far as the qrels can tell:** 1,437 vs 308 records kept per review, and 80% of the
  kept dense records are outside the Boolean set, i.e. unjudged. On judged records the model ranks the same in both
  settings (reads for 95%: 167 vs 172), so the extra reading is entirely unjudged records. How many of them are
  relevant is unknown; without that the workload comparison is a worst case for dense search. Still, 1,437 records
  to read is fewer than the 2,100-record Boolean set a reviewer screens without a model, and no query is needed.
- Neither setting reaches the 95% target on test (91%): the val threshold transfers equally badly in both, so this is
  the threshold rule, not the search.
- Screening 50k records costs about 3 min per review on one GPU, so the candidate cut, not compute, limits recall.
- **Not measured yet:** relevance of the top unjudged records (an LLM or human judgment of a sample), and the
  model-score stopping rule (NOTES step 4).

**Unjudged records in the Cochrane reference lists (2026-11-29, no model, no API).**
[scripts/dense_unjudged_cochrane.py](scripts/dense_unjudged_cochrane.py); outputs `results/dense_search/unjudged_cochrane*.{csv,log}`.
Matching as entry 31 (PMID, else exact normalized title), stricter: title only for Cochrane reports without PMID, the
title unique in the review's top 50k and ≥ 4 words (generic titles such as "Chronic prostatitis." matched 25 records).
The lists are those of the latest Cochrane version; it matches CLEF's labels (80–100% of each review's content-level
includes are in its included list), and every missing report with a PubMed date lies in the review's CLEF date range.
- Test: 294 unjudged records in the top 50k are in the lists (106 reports of included studies, 179 excluded after full
  text, 9 awaiting/ongoing; 18 of 20 reviews). By CLEF's own rule all are abstract-level includes. The 0.8B keeps 247
  of them at the 95% cut (seed mean; 95 of the 106 included reports), **1.1% of the 22,884 unjudged records kept**
  (val 1.0%).
- Val CD007868 (fluoride toothpastes): the CLEF Boolean set holds 300 records and 5 of the review's references (an
  update search); the dense search finds 176 further references. A benchmark artefact, report separately.
- Many matches are further reports of studies CLEF already has (as VISION in entry 31): missing include reports,
  not new studies.
- Meaning: a hard floor only. The reference lists hold only records that reached full text, so they cannot say how
  many of the other 99% of kept unjudged records are relevant; that needs the LLM judge.
- **Are the matches true includes?** ([scripts/dense_unjudged_verify.py](scripts/dense_unjudged_verify.py),
  `results/dense_search/unjudged_verify.{csv,log}`; first author and year from the local baseline XML.)
  (1) Match: 504 of 532 (val + test) pass an automatic first-author check; of the 28 failures 26 are spelling only
  (Unicode hyphens, "El Shora", name order, a co-author as study label). Doubtful: CD004414 Brüning 2008 → PMID 16842553
  (Madan 2006, P 0.03, not kept; probably a wrong PubMed link on the Cochrane page) and CD010558 Omidi 2013 → Hamidian
  2013 (title match). So the matching is about 99% right. (2) Label rule: of the Cochrane reports inside the Boolean
  set, CLEF labels 92.8% of the excluded-study reports (333 / 359) and 83.1% of the included-study reports abstract-level
  include; without CD009069 (8 of 53 included reports labelled) 92.8% too. So a matched record would carry CLEF's
  abstract-level include about 93% of the time. (3) New or known: on test, 227 of the 294 belong to studies with no
  report in the Boolean set (55 included studies, 159 excluded, 7 awaiting/ongoing); 67 are further reports of studies
  already there. **55 included studies in 13 test reviews are absent from CLEF's Boolean set; the 0.8B keeps 52 of
  their 57 reports with all 3 seeds.**
  - Review versions (corrected 2026-12-03): our reference lists come from the version of each review that was current
    for CLEF TAR 2019, and none of the 20 test reviews has a later update. The parsed pages
    (`data/raw/cochrane_html/html/`) went online 2018-04-30 to 2018-06-04 (18 reviews) and 2019-03-03/05 (CD012164,
    CD011571), and none links to a later version; Crossref has no DOI pubN+1 for any of them (checked 2026-12-03; the
    lookup finds our own versions). The earlier caveat here (CD012069 2021, CD009642 2020, CD012551 2024 as later
    updates; "robust count about 20 studies in 10 reviews") was wrong: those three are CD012069.pub2 (2018-05-10),
    CD009642.pub3 (2018-06-04) and CD012551.pub3 (2018-05-12). So all 55 included studies in 13 reviews stand.

**9B robustness row (pre-declared 2026-11-29 before scoring, paper/NOTES.md; test touched once).** Final 9B
(`9B_cochrane_lr0.0001_dta_seed1`, one seed, last checkpoint) on the top **100k** of the 20 test reviews
([runs/dense-9b-100k.sh](runs/dense-9b-100k.sh); 2M records, 0 failed, 35 rec/s per GPU, ~9.5 h on 2 GPUs). K = 50k
is the first 50k by dense rank of the same scores. Cut: the 9B has no val dense scores, so its 95% cut is fitted on its
val **Boolean-set** scores (0.248); the 0.8B gets the same kind of cut for comparison (its entry-43 dense-fitted cut in
brackets). [scripts/dense_9b_report.py](scripts/dense_9b_report.py); `results/dense_search/9b_report.md`,
`9b_per_review.csv`. Macro over 20 test reviews (0.8B: mean of 3 seeds), CLEF qrels, unjudged = irrelevant:

| | 0.8B, 50k | 9B, 50k | 9B, 100k |
|---|---|---|---|
| Includes retrieved, abs / content | 98.3 / 99.9 | 98.3 / 99.9 | 99.0 / 100 |
| Sensitivity at the cut, abs / content | 90.4 / 96.8 [91.4 / 96.9] | 92.6 / 98.4 | 93.3 / 98.4 |
| Records kept per review (unjudged) | 1,283 (1,003) [1,437] | 999 (765) | 1,253 (1,012) |
| Same model on the Boolean set: sensitivity abs / content, kept | 91.0 / 96.8, 308 | 93.5 / 98.4, 248 | |
| Reads for 95% abs, median, 18 reviews (judged only) [Boolean set] | 1,053 (167) [172] | 366 (116) [118] | 385 (116) [118] |

- 9B vs 0.8B at 50k, per review: reads for 95% lower in 14 of 18 (median ratio 0.54); sensitivity at the cut better /
  worse / equal in 8 / 4 / 8, mean +2.2 points (95% bootstrap CI −0.7 to +5.7).
- 100k vs 50k (9B): 8 more abs includes retrieved, in 4 reviews (CD010038, CD011571, CD012069, CD012551); about 6 of
  them kept, for 5,073 more kept records in total (+254 per review). Reads for 95% rise from 366 to 385.

**Meaning:**
- **The 9B cuts the reading volume of search without a query by about a third to a half:** 95% recall after a median
  366 reads vs 1,053 for the 0.8B, and 999 vs ~1,300 records kept at a higher sensitivity (92.6 vs 90.4 abs). The gain
  is mostly on the unjudged records: on judged records alone it is 116 vs 167, the same ratio as in the Boolean setting
  (118 vs 172). So the larger model mainly ranks the near-miss records outside the Boolean set lower.
- **Again level with its own Boolean setting on recall** (92.6 / 98.4 vs 93.5 / 98.4), at about 4× the records kept.
- **100k does not pay:** +0.7 points sensitivity (abs) for +25% records kept; content-level unchanged. K = 50k stays,
  as pre-declared.
- One 9B seed; single 0.8B checkpoints vary by ~4 MAP, the 9B less is assumed but not measured. The 9B's cut is fitted
  on Boolean-set scores; for the 0.8B that cut keeps fewer records than the dense-fitted one (1,283 vs 1,437) at 1 point
  lower sensitivity, so the cut type matters by about that much.

**Addendum (2026-11-29): overlap with the Boolean set** (`scripts/dense_boolean_overlap.py`, from the same frozen test
score files, no new scoring; `results/dense_search/boolean_overlap.csv`). Macro over the 20 test reviews, 0.8B mean over
3 seeds with its dense-fitted cut, 9B with its Boolean-fitted cut (as in the table above):

| | 0.8B | 9B |
|:--|--:|--:|
| Boolean records among the top 50k (%) | 64.9 (median 76.3, range 22.7–92.0) | same |
| Boolean abs includes among the top 50k (%) | 98.3 | 98.3 |
| Records passed per review | 1,437 | 999 |
| of which in the Boolean set | 293 | 235 |
| Same model on the Boolean set: records passed | 308 | 248 |

- The dense candidates hold two thirds of the Boolean records (1,003 of 2,100 per review; pooled 47.8%) but 98.3% of
  their includes: what the dense search misses of the Boolean set is almost all excludes.
- Of the Boolean records, the model passes about as many from the dense candidates as when it ranks the Boolean set
  (293 vs 308; 235 vs 248): the extra reading is the ~1,100 (0.8B) / ~765 (9B) unjudged records, not Boolean ones.
- Same records, not just as many (`scripts/dense_boolean_venn.py`, `results/dense_search/venn.csv`; mean counts per
  review): found by Boolean only 1,097 (0.9 abs includes), by both 1,003 (46.0), by the dense search only 48,997. Read
  behind the 0.8B: Boolean setting only 28 (0.2 includes), both 280 (41.2), no-query setting only 1,157 (0.7; 1,144 of
  them outside the Boolean set). 9B: 14 / 234 / 765.
- By the region of the search that found the record (paper Figure, totals over the 20 reviews, 0.8B mean over seeds):
  found by Boolean only 21,940 (18 includes), both 20,056 (919), dense only 979,944. Read with the Boolean search:
  0.8B 560 (4) + 5,601 (825); 9B 273 (9) + 4,693 (822). Read with the dense search: 0.8B 5,860 (838) + 22,884; 9B
  4,695 (823) + 15,294. In every 0.8B seed each overlap record read with the Boolean search is also read with the dense
  search (its dense threshold is lower: 0.262 vs 0.279 in seed 1); the "includes read only with the dense search" of
  the previous bullet are such overlap records near the threshold, not records found only by the dense search.
- Areas of the paper figure (`scripts/dense_search_regions.py`, `results/dense_search/regions.csv`; records (includes),
  totals over the 20 reviews, 0.8B mean over seeds): Boolean only 21,940 (18). Both searches: read by neither model
  13,440 (42), 0.8B only 1,921 (54), 9B only 756 (40), both models 3,939 (783). Dense only: neither 950,520, 0.8B only
  14,130, 9B only 6,540, both 8,754.
- Cochrane-listed unjudged records (the 294 above) by area: selected by neither model 31 (10 included-study reports),
  0.8B only 13 (3), 9B only 15 (1), both 235 (92). The 9B selects 250 of the 294 (0.8B 247, seeds 246/254/242).

**Addendum 2 (2026-11-29): one threshold rule for both models** (paper/NOTES.md decision of the same date;
`scripts/dense_threshold_rule.py`, `results/dense_search/threshold_rule.json`, `9b_rule_per_review.csv`). The 9B's dense
row above used its Boolean-fitted threshold (0.248), the 0.8B a dense-fitted one, so the two were cut differently.
Rule: the score that keeps 95% of the 416 val abstract-level includes, where includes the dense search misses count as
missed. It needs only each model's val scores of the includes (a record's score does not depend on the search), so no
new scoring. The 3 val includes the top 50k misses are scored high by both models (0.8B ranks 190, 319, 361 of 416; 9B
162, 275, 339), which is why the dense threshold is lower than the Boolean one.
- Check on the 0.8B: from its val Boolean-set scores the rule gives 0.263 / 0.234 / 0.266 vs its frozen 0.262 / 0.225 /
  0.270 from its val dense scores (difference = vLLM score noise between the two runs). 0.8B numbers kept as frozen.
- 9B: 0.217 at K = 50k (0.231 at 100k), applied once to its existing test scores. Per review: 1,124 records selected
  (was 999), 248 of them Boolean, 876 unjudged; abs recall 93.2% (was 92.6; Boolean setting 93.5: better 3, worse 3,
  equal 14 reviews), content 98.8%. 100k: 1,347 records, 93.5% abs. Reads to 95% (366) unchanged (no threshold).
- Figure areas with this 9B threshold (records (includes); dense-only: Cochrane-listed): both searches: neither model
  13,329 (37), 0.8B only 1,763 (46), 9B only 867 (44), both 4,097 (792); dense only: neither 949,022 (31), 0.8B only
  13,397 (12), 9B only 8,038 (15), both 9,487 (236). Totals: 0.8B 28,744 records, 838 includes, 247 listed; 9B 22,489,
  836, 251. The earlier gap 838 vs 823 was the threshold, not the model.
- The 9B numbers of `dense_boolean_overlap.py` / `dense_boolean_venn.py` above still use the 0.248 threshold.

## 44. Zero-shot Qwen baselines: Qwen3-Reranker 0.6B and Qwen3.5-0.8B prompted, val + all 31 test reviews (2026-11-29)

**Runs** (user, 2026-11-29: run the planned "must" baselines without training): [scripts/score_baseline_vllm.py](scripts/score_baseline_vllm.py),
[runs/baselines-qwen.sh](runs/baselines-qwen.sh) (small models downloaded by day with the user's OK, 2 MB/s; 4B and 9B
at night). No training; no label of any review used; prompts fixed before scoring, same for every review. Same
records and criteria text as our models (data/release/rows/benchmark), records without abstract on the title, none
truncated (longest prompt about 3,800 tokens). vLLM 0.34 pooling runner, fp32 readout of the answer tokens, prefix
cache, timed per review (as our models). Test touched once per model.
- **Qwen3-Reranker-0.6B** (`Qwen/Qwen3-Reranker-0.6B` @ e61197ed): model-card format (transformers example) with a task
  instruction written once from our question; P = softmax(no, yes)[yes].
- **Qwen3.5-0.8B prompted** (`Qwen/Qwen3.5-0.8B` @ 2fc06364, the base of OneJev-0.8B): chat template, non-thinking, one
  user message (criteria, record, "Should the record be included ...? Answer with yes or no."); P = p(yes+Yes) over
  yes/Yes/no/No.
- Pilot 2,000 val records each (1,990 distinct scores), then val (17), test (20), test_other (11).

Metrics: [scripts/baseline_report.py](scripts/baseline_report.py) → `results/baselines_qwen/report.md` (release
metrics, ties by record_id). Macro over reviews; test = all 31 (content: 28).

| System | split | MAP abs | TNR@95% abs | WSS@95% abs | MAP content | TNR@95% content | rec/s |
|---|---|---|---|---|---|---|---|
| Qwen3-Reranker-0.6B | val | 32.3 | 68.5 | 61.0 | 29.3 | 73.0 | 403 |
| Qwen3.5-0.8B prompted | val | 16.1 | 37.6 | 31.4 | 14.5 | 36.7 | 275 |
| untrained OneJev 0.8B | val | 20.2 | 60.7 | 53.4 | 19.6 | 62.4 | 259 |
| fine-tuned 0.8B | val | 60.2 | 84.7 | 76.1 | 57.2 | 92.2 | 258 |
| Qwen3-Reranker-0.6B | test 31 | 28.0 | 66.3 | 58.8 | 21.8 | 73.8 | 418 |
| Qwen3.5-0.8B prompted | test 31 | 16.9 | 36.5 | 30.3 | 13.2 | 43.4 | 281 |
| untrained OneJev 0.8B | test 31 | 20.1 | 52.5 | 45.5 | 14.7 | 60.3 | 287 |
| fine-tuned 0.8B | test 31 | 53.2 | 81.4 | 72.7 | 50.9 | 88.8 | 283 |

Fine-tuned 0.8B minus baseline, test 31 (95% bootstrap CI; reviews better): vs reranker MAP abs +25.2 [+20.3, +30.1]
31/31, content +29.1 [+21.7, +36.9]; vs Qwen3.5-0.8B prompted MAP abs +36.3 [+29.0, +44.2] 31/31, content +37.7
[+28.9, +46.8].

Sanity checks (val): Qwen3.5-0.8B prompted gives P > 0.5 to 93.6% of records (median 0.75) but ranks above chance
(mean per-review AUC 0.75, 1 of 17 below 0.5): a yes-bias, not a readout error. Reranker: AUC 0.88, 17.4% above 0.5.

**Meaning:**
- At the smallest size, general relevance training (reranker) gets about half of our MAP; prompting the base model
  is below BM25 on MAP and TNR@95% (BM25 18.4 / 38.3 on test 31). The screening training, not the backbone or the
  answer format, makes the 0.8B useful.
- The reranker is better than the untrained OneJev 0.8B (28.0 vs 20.1 MAP abs) and 1.5x faster (418 vs 287
  rec/s, same vLLM settings; not analysed why), but far below the fine-tuned model.
- Timing note: during the first minute of the full scoring an idle duplicate engine (stopped manual run) held memory
  on GPU 1; it ran no requests. Pilot timings are not reported.
- Pending: Qwen3-Reranker-4B zero-shot (`runs/baselines/qwen.log`). Qwen3.5-4B/9B prompted dropped (user, 2026-11-29: no
  prompted-LLM baselines in the paper).

## 45. Stage 2: continued stage-1 adapter vs merged + new adapter, 0.8B, val (2026-11-29)

**Question** (user, 2026-11-29): the recipe merges the stage-1 LoRA into the weights and trains a new LoRA in stage 2
(since entry 23, never justified). Does continuing the stage-1 adapter work as well? It would be simpler to describe.
**Run:** [scripts/stage2_continued.py](scripts/stage2_continued.py) via [runs/stage2-continued.sh](runs/stage2-continued.sh):
`release/screener/model.train` unchanged, except that the LoRA is the stage-1 adapter of
`0.8B_cochrane_lr0.0001_seed<s>` loaded as trainable on OneJev-0.8B (same rank, alpha, 186 target modules; checked)
instead of a new one on the merged model. One factor changed against the final 0.8B
(`0.8B_cochrane_lr0.0001_dta_seed<s>`): same stage-1 runs, data (dta), seeds (same row order), lr 1e-4, warmup 10%,
cosine to 0, last step; optimizer state fresh in both. Step-1 loss equal (0.968 vs 0.970, seed 1), as expected.
Outputs `runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}/` (not committed); numbers in
`runs/final/stage2-continued.compare.txt`. Val only; test not scored.

A = continued adapter, B = final 0.8B, 17 val reviews (content level: 16), mean over 3 seeds, 95% bootstrap CI over
reviews:

| Level | Metric | A | B | A − B | A better |
|---|---|---|---|---|---|
| abstract | MAP | 60.2 | 60.2 | −0.1 [−1.1, +1.0] | 7/17 |
| abstract | WSS@95% | 76.8 | 76.2 | +0.6 [−0.4, +1.8] | 10/17 |
| abstract | TNR@95% | 85.5 | 84.8 | +0.7 [−0.5, +2.0] | 10/17 |
| content | MAP | 56.2 | 57.3 | −1.2 [−2.5, +0.0] | 2/16 |
| content | WSS@95% | 84.0 | 84.5 | −0.5 [−0.9, −0.1] | 2/16 |
| content | TNR@95% | 91.6 | 92.2 | −0.5 [−0.9, −0.2] | 2/16 |

PyTorch val scores at the end of training (as the appendix tables). vLLM scores of the merged models give the same
picture (content MAP −1.2 [−2.3, −0.1], WSS@95% −0.5 [−0.9, −0.1]; abstract level within ±0.6).

**Meaning:** no gain from the simpler variant; at the content level it is slightly but consistently worse (14 of 16
reviews), at the abstract level level. A possible reason, not tested: the continued adapter fits the stage-2 rows
faster (lower train loss from step 4 on) and moves further from the Cochrane stage, whose labels are final decisions.
The recipe stays (merge + new adapter); the paper can state that continuing the adapter was checked and is not better.

**Update 2026-11-29 (user):** the continued adapter becomes the recipe anyway, because it is cleaner to describe;
the content-level cost above is accepted and stated. All stage-2 models are retrained (paper/NOTES.md decision log).

## 46. Continued-adapter recipe on test; Qwen3-Reranker-0.6B fine-tuned with it; Reranker-4B zero-shot (2026-11-30)

**Runs** (user, 2026-11-29: continued adapter as the recipe, retrain stage 2, train the reranker the same way, test
everything once, no PubMed scoring): stage 2 of the 4B and 9B with the continued stage-1 adapter
(`scripts/stage2_continued.py`, `runs/retrain-continued.sh`); Qwen3-Reranker-0.6B fine-tuned with the same recipe
(`scripts/train_reranker.py`: stage 1 Cochrane, stage 2 DTA with the same adapter continued; seeds 1–2 reuse the
stage-1 adapters of 2026-11-29, seed 3 trained in full); zero-shot Qwen3-Reranker-4B (`runs/baselines-qwen.sh`).
Val in vLLM, then test + test_other once per frozen model after a val gate (MAP abs >= 45; all passed)
(`runs/retrain-test.sh`, `runs/retrain-test2.sh`). Last step everywhere. Numbers: `results/continued/test_report.txt`
(ad hoc, same metrics code and bootstrap as compare_run_sets.py). Uploaded adapters (private, seed 1):
`josh-oo/screener-{0.8B,4B,9B}` (`scripts/hf_upload_adapters.py`).

Test, all 31 reviews (content level: 28), vLLM, macro mean in %:

| System | MAP abs | WSS@95% abs | TNR@95% abs | MAP content | WSS@95% content | TNR@95% content | rec/s |
|---|---|---|---|---|---|---|---|
| 0.8B continued (3 seeds) | 53.6 | 73.2 | 81.9 | 50.4 | 82.0 | 89.3 | 290 |
| 0.8B old, merge + new (3 seeds) | 53.2 | 72.7 | 81.4 | 50.9 | 81.6 | 88.8 | |
| 4B continued | 58.6 | 76.5 | 85.5 | 58.5 | 84.0 | 91.3 | 57 |
| 4B old | 58.1 | 76.6 | 85.7 | 58.4 | 84.3 | 91.7 | |
| 9B continued | 60.7 | 76.6 | 85.5 | 59.4 | 84.6 | 92.0 | 32 |
| 9B old | 60.2 | 77.2 | 86.1 | 59.0 | 84.6 | 91.9 | |
| Reranker-0.6B fine-tuned, continued (3 seeds) | 49.6 | 71.6 | 80.3 | 46.6 | 80.5 | 87.8 | 423 |
| Reranker-0.6B zero-shot | 28.0 | 58.8 | 66.3 | 21.8 | 67.1 | 73.8 | 418 |
| Reranker-4B zero-shot | 43.5 | 68.0 | 76.4 | 39.3 | 76.8 | 83.9 | 75 |

Continued minus old (paired, 95% bootstrap CI over reviews): 0.8B MAP abs +0.4 [−0.2, +1.0], content −0.5
[−1.5, +0.7]; 4B +0.5 [−0.4, +1.5] / +0.1 [−1.0, +1.0]; 9B +0.5 [−0.1, +1.2] / +0.4 [−0.8, +1.8]; all WSS@95% and
TNR@95% within ±0.6. The content-level loss of the 0.8B on val (entry 45) does not appear on test.

Fine-tuned Reranker-0.6B minus our 0.8B (both continued, 3 seeds): MAP abs **−4.1 [−6.7, −1.7]** (reranker better on
9/31), WSS@95% abs −1.6 [−3.4, +0.4], MAP content −3.9 [−7.5, −0.0], WSS@95% content −1.5 [−3.0, −0.1]. By split
(MAP abs): val 60.2 vs 60.2 (−0.0 [−2.7, +2.8]); test Intervention (20) −3.7 [−6.7, −0.8]; other types (11) −4.8
[−9.9, −0.8]. Val MAP abs of the reranker seeds: 61.0 / 60.9 / 58.6.

**Meaning:**
- The continued adapter costs nothing on test at any size; the recipe change of 2026-11-29 is safe to report.
- With equal data and recipe, the decision-model start (OneJev-0.8B) beats the reranker start on the frozen test,
  consistently over both review groups, although val showed a tie. This partly answers Dinzinger et al. for our task:
  at 0.6–0.8B the decision model ranks better after fine-tuning; the reranker is 1.45× faster (timings on different
  runs, not a clean back-to-back measurement). Val and test disagree, so claim it with the CI, not as a large effect.
- Fine-tuning lifts the reranker from 28.0 to 49.6 MAP abs: most of the gain is the screening training.
- Fine-tuned Reranker-4B and -8B: entry 51.
- Paper updated 2026-11-30 to these models (main table via `scripts/main_table_tex.py`, Figure 1, text, appendix
  CLEF-only table and example; `scripts/{base_report,pyramid,test_all_report}.py` now read the `_cont_` runs). The
  cascade chosen on val by the unchanged rule is now 0.8B@P>=0.0003 -> 9B (was 4B@0.98 -> 9B): test 64 rec/s vs 32,
  MAP abs 60.7 = 9B alone, filter keeps 99.4% / 99.6% of includes. Dense-search section: entry 50.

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

Update 2026-11-24:
- **Stage 1 = Cochrane only, without SYNERGY+** (entry 29): equal to SYNERGY+ + Cochrane once the DTA stage 2 is used
  (paired CIs around 0, 3 seeds). Point 2 (all 92 SYNERGY+ train reviews) no longer applies; SYNERGY+ is not trained on
  (paper/NOTES.md decision 2026-11-24).
- **Distillation from a 9B teacher** helps the 0.8B (entry 28, 1 seed); not yet combined with a DTA stage 2 for the
  student, and the teacher still has SYNERGY+ in its stage 1.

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
32. ~~9B teacher after DTA stage 2, then distillation~~: done, entry 28 (0.8B student 61.5 / 60.4 MAP, 4B student
    63.5 / 66.4; seed 1 each).
33. **9B on the new recipe (Cochrane → DTA, no SYNERGY+)**: checks that entry 29 holds at 9B and gives the new teacher.
    Measure the step time first; ask before the full run.
34. **Distillation + DTA stage 2 for the student**: entry 28 suggests the two help different metrics (MAP vs
    abstract-level WSS@95%). 3 seeds, with the new teacher of 33.
35. **SYNERGY as an appendix comparison with LGAR**: map LGAR's 26 original SYNERGY reviews onto the SYNERGY+ split
    and check that none is in any training set of the final models (paper/NOTES.md decision 2026-11-24).
36. **Future work: a trained asymmetric retriever (criteria → studies), assessed 2026-11-24, not planned now.** Train
    only the query side (MedCPT Query Encoder or a small adapter, input = selection criteria) against the frozen MedCPT
    article embeddings of PubMed, so nothing is re-embedded; Cochrane stage 1, DTA stage 2 as for the decision models.
    Why not now (entry 30): Opus HyDE already reaches 93% / 98% / 99.3% abstract-level recall at 5k / 20k / 50k
    candidates, 0.8B screening of 50k takes about 3 min per review, and the model keeps 94% of the includes ranked
    10k–100k; only 35 of 416 val includes rank below 10k, too few to show a gain on 17 reviews. Worth it if the
    screener is the 4B/9B (10–30× slower), or to replace the LLM HyDE step (no external call, no "LLM remembers the
    study" caveat). Design notes: (1) Cochrane *excluded* studies are full-text excludes, i.e. title/abstract
    positives, so they must not be pushed apart; stage-1 positives = included + excluded studies, negatives = in-batch
    and random date-valid records, not PubMed similar articles (unjudged). (2) True title/abstract negatives only in the
    DTA stage 2 (abstract-level excludes). (3) A calibrated retrieval score would enable score-based stopping, but the
    decision model already provides calibrated scores cheaply. Pilot: recall at 2k / 5k / 10k on the 17 val reviews vs
    Opus HyDE (same leakage guard; held-out Cochrane reviews for power); drop it if it does not clearly win at 2k–5k.
    First check: how many Cochrane included studies have a PMID in the embedding files.

## 47. Threshold fixed in advance, continued-adapter models, 31 test reviews (2026-11-30)

**What:** per frozen model, the score that keeps 95% of the pooled abstract-level includes of the 17 val reviews (rule
of paper/NOTES.md 2026-11-29, so far used for the dense setting), applied unchanged to the existing test + test_other
scores (Boolean set, 31 reviews). No new scoring. `scripts/fixed_threshold_test.py` → `results/test_all/fixed_threshold.csv`.

| Model | Threshold | Sens. abs (macro) | Sens. content (macro) | Records removed | Reviews < 95% abs / content |
|---|---|---|---|---|---|
| 0.8B (mean of 3 seeds) | 0.27–0.33 | 93.2 | 97.8 | 77.8% | 13 / 2.3 |
| 4B (seed 1) | 0.336 | 92.9 | 98.8 | 81.0% | 13 / 1 |
| 9B (seed 1) | 0.308 | 92.7 | 99.0 | 81.8% | 13 / 2 |

Pooled over all test includes the 0.8B keeps 90.3% (abstract) and 94.1% (content).

**Meaning:** the val threshold transfers at the content level (about 98%, the labels that change review conclusions)
but falls short of the 95% target at the abstract level, by about 2 points in the macro mean and in 13 of 31 reviews
at every size. Larger models remove 3–4 points more of the records at the same sensitivity. These numbers fill the
abstract placeholders. The evaluation-section TODO (pooled vs median rule) is answered by using the pooled rule here.

## 48. ROC curves and ROC-AUC, 31 test reviews (2026-11-30)

**Run** ([scripts/roc_test.py](scripts/roc_test.py); outputs `results/roc/`): no new scoring. Per-record scores of
the main table: fine-tuned 0.8B (continued adapter, seeds 1–3), 4B and 9B (seed 1), Jev (one run, entries 40/42),
LGAR (LLM score, ties by monoT5), BM25 (review title; recomputed for the 20 intervention reviews with
`screening.add_bm25`, cached for the other 11). AUC per review = Mann-Whitney, ties counted half (Jev: two decimals);
macro over 31 reviews (content level 28). Curves: vertical average over reviews (and seeds). Check: MAP from the same
score frames reproduces `results/test_all/per_review.csv` for every system.

**Result** (AUC, percent, abstract / content): 0.8B 94.5 / 96.5, 4B 95.5 / 97.3, 9B 95.6 / 97.5, Jev 93.1 / 96.6,
LGAR 93.4 / 96.0, BM25 75.8 / 80.5. Paired (randomization test, Holm over 12): 4B and 9B above both API systems at
the abstract level (p_Holm ≤ .021), 9B also at the content level (.021 / .013); 0.8B not significant (best: abs vs
Jev +1.4 [0.2, 2.7], p_Holm .14). Content-level curve: the 0.8B is 4–6 TPR points below max(Jev, LGAR) at FPR
0.02–0.05 and catches up at FPR ≈ 0.19.

**Meaning:** AUC orders the systems as MAP/TNR@95% do but compresses all LLM systems into 93–98, because most records
are easy negatives; it goes in the appendix (paper appendix "ROC curves and ROC-AUC"), with TNR@95% as the screening
operating point in the main text. The 0.8B's content-level gap to Jev sits at the top of the ranking, which is why
its content MAP is lower while TNR@95% is similar. 4B and 9B curves overlap, so the figure leaves out the 4B.

## 49. Score distribution per class, untrained vs fine-tuned, 31 test reviews (2026-11-30)

**Run** ([scripts/class_hist_test.py](scripts/class_hist_test.py); outputs `results/class_hist/`, paper figure
`paper/latex/figures/class_hist_test.tex`): no new scoring. Raw scores of the untrained base models (runs/final/base_*_seed0)
and the fine-tuned continued-adapter models (0.8B seeds 1–3 pooled, 4B, 9B), all 31 test reviews, abstract-level
labels; histogram of p(include) per class on a logit axis, each class normalised to its own total. Threshold: the rule
of entry 47 (score keeping 95% of the pooled val includes), for the untrained models applied to their own val scores
(new, not used elsewhere). Fine-tuned kept/removed numbers asserted equal to `results/test_all/fixed_threshold.csv`.
Exploratory versions on val and the 20 Intervention reviews (with Jev and confusion matrices at 0.5):
[scripts/plot_class_hist.py](scripts/plot_class_hist.py), [scripts/plot_confidence.py](scripts/plot_confidence.py),
`results/calibration/{class_hist,confidence_models}.png`.

**Result** (macro over reviews, abstract level): untrained 0.8B / 4B / 9B: thresholds 0.248 / 0.149 / 0.152, keep
87.1 / 98.2 / 96.0% of includes, remove 56.6 / 43.4 / 63.1% of records; 99% of records between 0.01 and 0.76 (0.5–99.5% quantiles), modes excludes
0.24 / 0.17 / 0.07, includes 0.33 / 0.56 / 0.33. Fine-tuned: keep 93.2 / 92.9 / 92.7%, remove 77.8 / 81.0 / 81.8%;
modes excludes 0.0013 / 0.0008 / 0.0005, includes 0.95 / 0.97 / 0.98. Includes below 0.01: 0.30 / 0.48 / 0.42%
(untrained: 0).

**Meaning:** fine-tuning separates the classes instead of shifting them; the includes the fixed threshold loses (≈ 7%)
lie in the include tail near the threshold, not among confidently rejected records. The untrained models' scores
give no confident region in either direction (on val, prior-uncorrected, they are 5–20× overconfident; the
fine-tuned models after the entry-36 correction are calibrated pooled on val, about 2× under-confident on the 20
Intervention test reviews, whose include share is 2.2% vs the 1.46% target). In the paper appendix after the ROC
figure (decision 2026-11-30 in paper/NOTES.md).

## 50. Search without a Boolean query with the continued-adapter models, val + test (2026-12-01)

**Runs** (paper TODO of 2026-11-30, user: redo the dense section with the recipe models; K = 50k only): the setting of
entry 43, only the models changed. [runs/dense-cont.sh](runs/dense-cont.sh): `0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}`
on the frozen rows (`data/dense/rows/benchmark`, Llama HyDE → MedCPT top 50,000, 17 val + 20 test reviews), GPU 1,
2026-11-30 18:36 – 2026-12-01 02:01 UTC. [runs/dense-9b-cont.sh](runs/dense-9b-cont.sh): `9B_cochrane_lr0.0001_dta_cont_seed1`
on the 20 test reviews (no val dense scoring needed for its threshold), both GPUs, 02:01 – 08:16 UTC. Scorer
`scripts/score_vllm.py` unchanged, vLLM 0.34. All 111 + 20 files hold 50,000 rows (none dropped, no failed review).
Speed: 0.8B 304 rec/s (101 min per seed for 1.85M records), 9B 34 rec/s per GPU. Test touched once per frozen model.

Evaluation, from the score files only: `DENSE_SET=cont scripts/dense_search.py report` (0.8B, now takes the model set
from `DENSE_SET`; the default reproduces the entry-43 files byte for byte) → `results/dense_search/{report,per_review}_cont.*`;
[scripts/dense_cont_report.py](scripts/dense_cont_report.py) (both models, paper numbers, Venn regions) →
`results/dense_search/cont_{report.md,per_review.csv,regions.csv}`. Thresholds by the rule of paper/NOTES.md
2026-11-29 (95% of the pooled val abstract-level includes; unretrieved includes count as missed): 0.8B dense 0.315 /
0.253 / 0.283 (seeds 1–3; about +0.03 over the earlier models), Boolean 0.329 / 0.273 / 0.311; 9B dense 0.251, Boolean
0.308. For the 0.8B the rule computed the 9B way (val Boolean-set scores of the includes inside the top 50k) is within
0.007 of the threshold fitted on its val dense scores. Labels: CLEF qrels, Boolean set only; unjudged = not relevant.

Test, 20 intervention reviews, macro over reviews (0.8B: mean over 3 seeds), threshold for 95%:

| | 0.8B Boolean | 0.8B dense | 9B Boolean | 9B dense |
|---|---|---|---|---|
| Sensitivity abs / content | 92.0 / 96.8 | 91.6 / 97.0 | 91.0 / 98.5 | 92.0 / 98.6 |
| Records read per review | 300 | 1,313 (285 Boolean + 1,029 unjudged) | 220 | 919 (232 + 686) |
| Reads for 95% abs, median over 18 reviews (judged only) | 158 | 945 (157) | 119 | 424 (116) |
| Earlier models (entry 43): sensitivity abs, records read | 91.0, 308 | 91.4, 1,437 | 93.5, 248 | 93.2, 1,124 |

- Includes retrieved by the top 50k: 98.3 / 99.9% (unchanged, retrieval is model-free).
- Dense − Boolean sensitivity abs per review: 0.8B better on 4, worse on 3, equal on 13, mean −0.4 (−6.7 to +1.3);
  9B 5 / 2 / 13, mean +1.0 (−4.3 to +13.3).
- Records read with the Boolean search that are also read with the dense search (pooled): 0.8B 91.7%, 9B 95.5%.
- Cochrane-listed unjudged records (294, matching of entry 43): read by the 0.8B 240 (91 of the 106 included-study
  reports), by the 9B 246 (95 of 106); 1.2% and 1.8% of the unjudged records read.
- Val, 0.8B (LORO, 95%): dense 89.7 / 92.6 abs / content, 1,477 read; Boolean 90.6 / 93.3, 366 (entry 43: 92.9 / 98.9 and
  93.7 / 99.6). The drop is mostly CD012521 (2 abs includes, 1 content): one include lands just under the threshold in
  every seed (abs 100 → 50%, content 100 → 0%); the other reviews move by a few points either way.
- Venn regions (Figure fig:search-venn), totals over the 20 reviews: read by both models 3,812 Boolean records (774
  includes) and 7,681 unjudged (≥ 227 listed); 0.8B only 1,882 (51) + 12,891 (≥ 13); 9B only 832 (51) + 6,046 (≥ 19).

**Meaning:**
- Entry 43's conclusion holds with the recipe models: without a Boolean query the reviewer finds as many of the CLEF
  includes as with it (within 1 point at both sizes, both label levels), the model ranks the judged records the same
  (157 vs 158 reads), and the cost is reading unjudged records (1,029 per review for the 0.8B).
- Both models read fewer records than before at about the same sensitivity (0.8B 1,313 vs 1,437; 9B 919 vs 1,124),
  because the val thresholds are higher.
- The 9B's advantage over the 0.8B in the dense setting is smaller than with the earlier 9B: a third less unjudged
  reading, and fewer reads for 95% on only 10 of 18 reviews (median 424 vs 945). One 9B seed, so this difference
  between 9B versions may be seed noise.
- Paper (results.tex "Screening without a Boolean query", Table tab:search, Figure fig:search-venn, discussion) updated
  2026-12-01. The 100k robustness paragraph and the effort-vs-K draft keep the earlier 9B (user, 2026-11-30); the paper
  calls it an earlier 9B model.

## 51. Qwen3-Reranker-4B and -8B fine-tuned with our recipe, val + all 31 test reviews (2026-12-01)

**Runs** (user, 2026-11-29: train the reranker the same way at every size; [runs/reranker-large.sh](runs/reranker-large.sh)):
`scripts/train_reranker.py --size {4B,8B} --seed 1`, our recipe (Cochrane stage, then the CLEF TAR DTA stage with the
same adapter continued, last step), 20-step pilot first. 4B: GPU 1, trained 2026-11-30 01:58 – 17:59 UTC; 8B: GPU 0,
03:17 – 2026-12-01 04:23 UTC. Merged models scored in vLLM with `scripts/score_baseline_vllm.py reranker` (model-card
format, fp32 yes/no readout): val, then test + test_other once after the val gate (MAP abs ≥ 45: 4B 67.0, 8B 68.2).
Every record scored (val 27,870, test 41,996, test_other 40,425, as our models). One seed each. Zero-shot
Reranker-8B not scored (user to decide). Numbers: [scripts/reranker_ablation.py](scripts/reranker_ablation.py) →
`results/reranker_ablation/{summary,paired,per_review}.csv, rows.tex`.

Fine-tuned reranker vs our fine-tuned model of the nearest size, MAP abs, paired 95% bootstrap CI over reviews
(reranker − ours; test = 31 reviews, content level 28):

| Size | Val MAP abs | Test MAP abs | Test WSS@95% abs | Test MAP content | Test WSS@95% content | rec/s |
|---|---|---|---|---|---|---|
| 0.6B vs 0.8B (3 seeds, entry 46) | 60.2 vs 60.2 | 49.6 vs 53.6, −4.1 [−6.7, −1.6] | −1.6 [−3.4, +0.4] | −3.9 [−7.5, −0.0] | −1.5 [−3.0, −0.1] | 402 vs 285 |
| 4B vs 4B | 67.0 vs 67.0, +0.1 [−3.1, +3.3] | 56.6 vs 58.6, −2.0 [−3.2, −0.8] | −1.3 [−2.9, +0.3] | −2.5 [−5.2, +0.7] | −0.5 [−1.7, +0.8] | 73 vs 57 |
| 8B vs 9B | 68.2 vs 69.2, −1.0 [−4.7, +2.5] | 57.6 vs 60.7, −3.2 [−6.7, −0.3] | −0.9 [−3.0, +1.0] | −3.0 [−5.1, −1.0] | −0.3 [−1.6, +1.0] | 39 vs 31 |

- Ours better on test MAP abs in 26 of 31 reviews (4B) and 21 of 31 (9B); content 19 / 20 of 28 (2 / 3 ties).
- Val content level: 4B −5.6 [−11.0, −1.1], 8B/9B −3.0 [−9.9, +3.9]; val WSS@95% content 8B/9B −2.7 [−5.5, −0.6].
- Zero-shot → fine-tuned reranker at 4B: 43.5 → 56.6 MAP abs on test.

**Meaning:**
- At every size the reranker trained on our data ties our model on val abstract-level MAP and ranks 2–4 MAP points
  below it on test, with CIs excluding 0 at the abstract level; at the screening operating point (WSS@95%) the
  differences are within about 1.5 points and not significant. The decision-model start is at least as good as the
  reranker start for screening at 0.6–9B, against Dinzinger et al.'s result on general retrieval; the gap does not
  shrink with size (4.1, 2.0, 3.2).
- The reranker is 1.3–1.4× faster in vLLM (separate runs, same settings).
- One seed at 4B and 8B; the val ties and test gaps are the same pattern as the 3-seed 0.6B comparison.
- Paper: appendix app:reranker table and text, discussion sentence updated 2026-12-01.

## 52. Cochrane stage only, no CLEF TAR stage, 0.8B, val (2026-12-01)

**Runs** (user, 2026-12-01: the missing arm of the training-data ablation, appendix app:clef-only): no training. The
stage-1 adapters that the continued-adapter models start from, `runs/final/0.8B_cochrane_lr0.0001_seed{1,2,3}` (lr 1e-4,
last step 2,395 / 2,394 / 2,398), compared with the two-stage models `0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}` and
with CLEF TAR only, 1 epoch (`0.8B_base_dta_seed{1,2,3}`). Same source as tab:clef-only: the PyTorch val scores saved
at the last training step (`val_scores/step-*.jsonl`, all 27,870 val records), `scripts/ci_run_sets.py` and
`scripts/compare_run_sets.py` (mean over 3 seeds per review, paired bootstrap over reviews, 10,000 draws). Output:
`results/continued/cochrane_only.txt`. 17 val reviews (content level 16); test not scored. vLLM val scores of the same
merged models as a cross-check: [runs/cochrane-only-val.sh](runs/cochrane-only-val.sh) → `runs/final/<run>/vllm/`.
They agree with the PyTorch scores within 0.4 points per seed (vLLM MAP abs 55.4 / 56.2 / 57.1 vs PyTorch 55.2 / 56.0 /
56.9; WSS@95% abs identical for seeds 1 and 3).

| Training data | MAP abs | WSS@95% abs | TNR@95% abs | MAP content | WSS@95% content | TNR@95% content |
|---|---|---|---|---|---|---|
| Cochrane → CLEF TAR (ours) | 60.2 [49.6, 69.8] | 76.8 [69.7, 83.4] | 85.5 [79.4, 91.0] | 56.2 [43.1, 68.1] | 84.0 [78.9, 88.5] | 91.6 [87.3, 95.5] |
| Cochrane only | 56.0 [45.3, 66.7] | 60.1 [48.0, 71.3] | 67.9 [55.7, 79.0] | 57.1 [43.3, 70.2] | 78.7 [72.3, 85.2] | 86.3 [79.9, 92.5] |
| CLEF TAR only, 1 epoch (entry in app:clef-only) | 44.7 | 70.2 | 78.7 | 39.5 | 75.4 | 82.8 |

Paired, Cochrane only − ours: MAP abs −4.1 [−11.8, +3.9] (5/17 reviews better), WSS@95% abs −16.7 [−25.2, −8.8] (3/17),
TNR@95% abs −17.5 [−26.5, −9.2]; MAP content +1.0 [−5.2, +7.7] (7/16), WSS@95% content −5.3 [−11.0, −0.1].
Cochrane only − CLEF TAR only (1 epoch): MAP abs +11.3 [+1.3, +22.4] (12/17), WSS@95% abs −10.1 [−20.8, +0.5];
MAP content +17.6 [+6.0, +29.4] (12/16), WSS@95% content +3.4 [−5.6, +12.4].

**Meaning:**
- The two stages have different roles, as designed. Cochrane (final-decision labels) gives the ranking: alone it is
  as good as the two-stage model on content-level MAP and far better than CLEF TAR alone on MAP at both levels.
- The CLEF TAR stage (abstract-level labels) mainly fixes the top of the include distribution at the abstract level:
  without it, WSS@95% abs drops by 17 points (CI excludes 0) while MAP abs drops by a non-significant 4. Likely
  reason (not tested): Cochrane labels mark abstract-level includes that fail on full text as negatives, so the
  last abstract-level includes needed for 95% recall sit low in the ranking.
- Completes the ablation in both directions: each stage is needed, and neither alone reaches the two-stage model at
  the abstract-level operating point. Paper: row "Cochrane only" and a paragraph in appendix app:clef-only (2026-12-01).
- **Paper table from vLLM scores (user, 2026-12-01):** tab:clef-only is now computed from the vLLM val scores of every
  row, as tab:reranker, so "ours" is the same in both tables ([scripts/clef_only_table.py](scripts/clef_only_table.py) →
  `results/continued/clef_only_table.{tex,csv,txt}`, `clef_only_markers.csv`). Cochrane only (vLLM): MAP abs 56.2,
  WSS@95% abs 60.0, TNR@95% abs 67.8, MAP content 57.4, WSS@95% content 78.8. Markers replace the CIs: paired
  randomization test, Holm over the table's 18 comparisons (as tab:main). After Holm, Cochrane only is significantly
  worse only in WSS@95% and TNR@95% at the abstract level (p_Holm .015); content WSS@95% −5.2 is not (.35).

## 53. PubMedQA transfer check, untrained vs fine-tuned, all three sizes (2026-12-01)

**What was run:** the frozen paper models (fine-tuned: 0.8B `_dta_cont` seeds 1–3, 4B and 9B seed 1; untrained:
`base_{0.8B,4B,9B}_seed0`) on the PubMedQA PQA-L official test split, 500 items (276 yes / 169 no / 55 maybe, expert
labels), reasoning-required setting (question + abstract without its conclusion). One 3-option Choice question per
item with the state and option texts of Madrid-García & Merino-Barbancho 2026 (arXiv 2609.34024, Jev 1.13 on the
same items; `paper/evidence/madridgarcia2026jev.md`), fixed before scoring, not tuned; the other 500 labelled items
are unused. vLLM, fp32 readout of the 3 option letters, argmax prediction. Scored once per model (decision in
paper/NOTES.md, 2026-12-01). Scripts: [scripts/pubmedqa_rows.py](scripts/pubmedqa_rows.py),
[scripts/score_vllm_pubmedqa.py](scripts/score_vllm_pubmedqa.py), [runs/pubmedqa.sh](runs/pubmedqa.sh),
[scripts/pubmedqa_report.py](scripts/pubmedqa_report.py) → `results/pubmedqa/{report.md,summary.csv,paired.csv}`.
Leakage: 12 test abstracts are training records (9 Cochrane, 3 DTA), as screening records only; results without them
differ by at most 0.6 points (report.md). One factor per size: the fine-tuning; same items and prompt for all models.

**Result** (all 500; fine-tuned 0.8B = mean of 3 seeds, which score 61.2 / 63.4 / 62.6):

| Model | Accuracy | Macro-F1 | ECE | Brier | AUROC yes/no | AUROC correct | Pred. yes / no / maybe % |
|---|---|---|---|---|---|---|---|
| untrained 0.8B | 67.2 | 51.2 | 4.8 | 0.44 | 88.1 | 75.3 | 60 / 32 / 8 |
| fine-tuned 0.8B | 62.4 | 39.7 | 9.8 | 0.51 | 83.0 | 68.9 | 84 / 14 / 2 |
| untrained 4B | 72.6 | 61.6 | 5.7 | 0.38 | 95.1 | 77.3 | 53 / 29 / 19 |
| fine-tuned 4B | 71.4 | 53.6 | 5.0 | 0.39 | 94.3 | 78.7 | 70 / 22 / 9 |
| untrained 9B | 72.2 | 61.8 | 5.8 | 0.37 | 95.9 | 79.8 | 48 / 32 / 20 |
| fine-tuned 9B | 75.8 | 59.4 | 5.4 | 0.34 | 95.1 | 77.4 | 65 / 27 / 8 |

True label shares: 55 / 34 / 11 %. Paired bootstrap over items, fine-tuned − untrained: accuracy 0.8B −4.8 [−8.5,
−1.0], 4B −1.2 [−4.6, +2.2], 9B +3.6 [+0.2, +7.0]; AUROC yes/no 0.8B −5.1 [−7.3, −3.0], 4B −0.9 [−2.0, +0.3], 9B −0.8
[−1.7, +0.0]. Reference, copied from the paper (related-work table only, not paired): Jev 1.13 accuracy 78.4,
macro-F1 65.4, ECE 14.1, AUROC correct 76.6.

**Meaning:**
- No transfer gain in what the fine-tuning could teach: separating yes from no (AUROC yes/no) is unchanged at 4B/9B
  and worse at 0.8B. Screening fine-tuning neither helps nor (at 4B/9B) harms reading a single abstract.
- The fine-tuned models lean to "yes" (option A, the position of "include" in screening) and drop "maybe". At 0.8B
  this costs accuracy and macro-F1; at 9B fewer "maybe" answers (20% → 8%, true 11%) happen to raise accuracy
  (+3.6) while macro-F1 falls (61.8 → 59.4). The 9B accuracy gain is therefore a shift in the label prior, not better
  reading. Not tested: option order (yes is always first) or a prior correction.
- Calibration stays good (ECE 5–10 vs Jev 14 in the paper); the 0.8B fine-tuned is the worst calibrated.
- Not in the paper unless decided; if mentioned, as a limitation/appendix line: the models are task-specific.

## 54. Why the Boolean searches missed the Cochrane-listed dense candidates: query replay on PubMed, 20 test reviews (2026-12-02)

**What was run.** `scripts/boolean_replay.py`: each CLEF TAR 2019 test review's Ovid MEDLINE query
(`data/raw/tar2019/test/topics/<id>`) parsed into a tree; every leaf (heading, field-tagged term, proximity pair,
entry-date limit) translated to PubMed syntax and run with E-utilities on the review's CLEF Boolean set plus its
Cochrane-listed dense candidates (history server, one request per leaf); AND / OR / NOT evaluated locally. Rules:
`exp X/` also searches `[pa]` of every pharmacological-action descriptor in X's subtree (current MeSH, NLM SPARQL;
without it CD000996 recall 0.88, with it 1.00); renamed headings mapped by PubMed's entry-term mapping; publication
types written as headings -> `[pt]`; adjN with a wildcard -> AND (superset); < 4-letter truncations spelled out.
Raw responses cached in `data/raw/boolean_replay/`. `scripts/boolean_replay_report.py` labels the rejecting blocks by
hand (dict in the script) and assigns one failure mode per record. Records: the 294 Cochrane-listed unjudged dense
candidates (entry 50, `results/dense_search/unjudged_cochrane.csv`). No model, no labels of the test reviews used.

**Validation.** Replay retrieves 41,459 of the 41,996 CLEF Boolean-set records (98.7%; macro 99.0%; 19 of 20 reviews
>= 97.9%; CD010753 84.4%, its antidepressant block misses 397, probably pharmacological-action assignments as of 2018).
**Corrected 2026-12-23 (entry 94):** the cause was an error in the script, a case-sensitive MeSH lookup; fixed, CD010753
is at 99.9%.

**Result** (`results/boolean_replay/failure_modes_table.csv`; included / excluded / other lists / total):
condition or population block 18 / 58 / 0 / 76; intervention 30 / 17 / 2 / 49; study design filter 11 / 56 / 1 / 68;
several blocks 3 / 5 / 0 / 8; NOT filter 0 / 1 / 0 / 1; indexed after the search date 30 / 18 / 5 / 53; retrieved by
the replay, unexplained 14 / 24 / 1 / 39. 38 of 294 have no abstract (19 of the 68 design-filter failures).

**Indexed after the search.** The query's `ed` limit behaves as MEDLINE completion: the CLEF sets of CD012069, CD010558,
CD009642 and CD011768 hold 0 of 17,376 records with DateCompleted after the limit (entrez date also never after it),
while 53 listed candidates the query retrieves today were completed after it. Intervention failures include MTA-trial
reports in CD012069 that name only "medication"/"stimulants", not methylphenidate.

**Meaning.** The Boolean searches miss these studies mostly on content (wording of condition, intervention or design
filter), and about a fifth because they were not yet indexed when the search ran. In the paper (appendix
app:cochrane-lists, user 2026-12-02): totals only, wording 202 / indexed after the search 53 / unexplained 39, with
three examples (CD012069 PMID 11104314, CD007867 22307571, CD010239 24991584); the concept split is by hand and stays
out of the paper. Release: `release/boolean_replay.py` + `release/labels/cochrane_listed_candidates.tsv` reproduce
it without the hand labels.

## 55. Qualitative error analysis: missed includes and confident false positives, 31 test reviews (2026-12-03)

**What.** Error analysis on the cached test scores of the frozen fine-tuned models (continued-adapter recipe: 0.8B
seeds 1–3, 4B, 9B; `runs/final/*/vllm/{test,test_other}_scores.jsonl`) and Jev (`results/jev_release/*/scores.csv`).
Nothing is re-scored and nothing is chosen from it: a post-hoc reading of test errors for the paper's appendix, not a
development step. Anything it suggests must be tested on val. Script:
[scripts/error_analysis.py](scripts/error_analysis.py) → `results/error_analysis/{records.csv,missed.csv,false_pos.csv,summary.md}` (ids, labels, scores); the same
missed and false-positive rows with title, criteria and abstract in `results/error_analysis/text/` (not committed).
Each record is matched by PMID to the reference lists of its Cochrane review
(`data/processed/cochrane/references.jsonl`): the version current for CLEF TAR 2019 for 29 of the 31 test reviews; CD011686
(pub3, 2024) and CD012768 (pub4, 2025) were updated later and their lists are not used (corrected 2026-12-03; the
first version of this entry used them and counted 68 excluded-list misses, 8 of them CD011686).

**Definitions.** Missed include: abstract-level include below the 9B's val-fitted threshold (0.3075,
`results/test_all/fixed_threshold.csv`, rule of 2026-11-29). Shared miss: also below threshold for the 4B and for at least
2 of 3 0.8B seeds. Confident false positive: abstract-level exclude in the top 1% of the ranking of all three sizes
(0.8B = seed-mean p). The categories below were assigned by reading the records (one reader, not blinded); counts
come from rules where possible.

**Missed includes (9B): 161 of 1,682 (9.6%), 24 of them content-level includes (of 882).** 67 are shared by all three
sizes (13 content-level). In mutually exclusive order:

| Category | Misses | Content-level |
|---|---|---|
| On the Cochrane *excluded* list (passed T/A screening, excluded after full text) | 60 | 0 |
| Title only, no abstract (rest) | 12 | 7 |
| CD012069 (rest), see below | 47 | 7 |
| Other | 42 | 10 |

- Missed includes are concentrated: CD012069 56, CD009069 18, CD012551 16, CD012661 14, CD006468 13, CD011686 11;
  20 of 31 reviews have 0 or 1 (12 have none).
- Records without abstract: 19 of 161 misses (11.8%) vs 69 of 1,682 includes (4.1%).
- **CD012069** (methylphenidate harms in children; non-randomised designs, case reports, cross-sectional, MPH arms of
  RCTs; outcomes = any adverse event): includes are mechanism studies (EEG, TMS, fMRI before/on MPH), letters,
  comments and case reports, often without an abstract. The abstract rarely mentions harms; the reviewers presumably
  included them for adverse events in the full text. Jev ranks 45 of the 56 below its top 30% too.
- **CD011977** (blue-light-filtering vs non-filtering intraocular lens): 7 content-level misses, 6 on the Cochrane
  included list, p 0.003–0.16 for every size and Jev ≤ 0.05. The trials compare aspheric and spherical lenses; the
  blue-light filter is never named, only implied by the product (AcrySof Natural SN60AT). Needs product knowledge.
- **CD012661** (prognosis of intermediate hyperglycaemia): cohorts whose abstract reports another exposure (diet,
  insulin resistance); the IH subgroup and T2DM follow-up are presumably in the full text.
- Several "other" misses look defensible by the criteria: HPV vaccine trials in boys or men for CD009069
  (participants: female only), surveys of practice patterns for CD011686 (accuracy studies of NEXUS/CCR).
- The lost includes are not confidently rejected: under 0.5% of abstract-level includes score below 0.01
  (0.8B 0.18%, 4B 0.48%, 9B 0.42%; content level 0.34 / 0.34 / 0.23%). This confirms the appendix claim marked
  `%TODO check this claim` (paper/latex/sections/appendix.tex, Score distributions).

**Confident false positives: 222** (CD010038 37, CD012567 30, CD011768 29, CD011686 23, CD012080 22, CD011558 13,
CD009069 11, others ≤ 9). None is a content-level include.
- **Label or version disagreement, 29:** on the included (17), awaiting (9) or ongoing (3) lists of the CLEF-era version.
  11 are CD009069 HPV vaccine trials (e.g. Harper 2004, PMID 15541448, p 0.996 for every size, Jev 0.91),
  label 0 in the raw qrels; entry 43 found that CLEF labels only 8 of this review's 53 included reports.
  CD011768: 4 included (e.g. the rural China cluster RCT, PMID 19706219). 2 more are on an *excluded* list (e.g.
  CD012455 PMID 25887528 below); such reports passed T/A screening, so CLEF's abstract-level 0 is doubtful there too.
- **On topic, one criterion violated, which the model overlooks:** CD006468 (anticoagulation for cancer patients
  *with a central venous catheter*): warfarin and LMWH RCTs in cancer without catheters (PMID 7908358, p 0.98/0.92/0.97,
  Jev 0.29). CD012455 (melatonin in ICU patients): healthy volunteers in a simulated ICU (PMID 25887528, p 0.95,
  Jev 0.11), and a trial protocol. CD012567 (PET-CT/MRI for *resectability* at debulking surgery): staging-accuracy
  studies of FDG-PET/CT in ovarian cancer. CD010038 (face-to-face communication with parents about vaccination):
  vaccination-uptake RCTs whose difference from the criteria is subtle; cannot be checked against Cochrane, since only 1 of 13
  included reports has a PMID.
- Jev places 48% of these 222 in its own top 1% too (median rank percentile 1.1%): mostly shared failures, but
  in the participant-constraint examples above Jev scores clearly lower.

**Meaning.** Few costly errors: most lost abstract-level includes are records the reviewers themselves excluded
after full text, and the content-level losses concentrate in 4 reviews whose inclusion reason is not in the
abstract or needs domain knowledge that no system here has (Jev ranks 23 of the 24 outside its top 10%). The confident false positives show the main weakness
of one question for the whole conjunction: a record that matches intervention and design gets a high score even
when one participant or target-condition criterion is clearly violated. A per-criterion check (Akinseloyin-style
questions) could address this; untested, val first. Some top false positives are label errors (CD009069), which
caps measured precision. Appendix draft: `app:errors` in paper/latex/sections/appendix.tex.

## 56. Our models vs the published QA system of Akinseloyin et al. (2024), per review, 31 test reviews (2026-12-03)

**What.** Their supplement (Appendix C, Tables 9–12) gives per-review results for all 31 CLEF TAR 2019 test reviews
and 12 variants; [scripts/akinseloyin_appendix_c.py](scripts/akinseloyin_appendix_c.py) parses it into
`data/raw/akinseloyin2024qa/appendix_c.csv` (all 31 reviews per variant; means equal their Table 3, so "Composite
ReRank" = their full system GPT_QA_Soft_Both_ReRank). [scripts/akinseloyin_ablation.py](scripts/akinseloyin_ablation.py)
compares it with our fine-tuned models asked their questions (mean of P(yes)), paired randomization test over the
reviews, Holm over 3 sizes × 2 metrics → `results/akinseloyin_ablation/vs_published.csv`. Frozen models, no new scoring.

**Label level (inferred).** Their per-review recall values fit our abstract-level include counts exactly in 13/31
reviews, in 23/31 once includes without an abstract are removed (the other 8 differ by 1–2 includes), and content
level in 0/28. So they used abstract-level labels and apparently dropped records without an abstract; their record
sets differ slightly from ours (we keep every record, and records without abstract are harder: entry 55).

**Result (abstract level, ours − theirs, reviews where ours is better, Holm p).**

| Fine-tuned | MAP (theirs 39.6) | WSS@95% (theirs 58.5) |
|---|---|---|
| 0.8B (3 seeds) | 40.5, +1.0, 19/31, 1.0 | 59.2, +0.7, 20/31, 1.0 |
| 4B | 41.8, +2.2, 20/31, 1.0 | 64.0, +5.5, 24/31, .55 |
| 9B | 45.8, +6.2, 22/31, .17 | 67.8, +9.3, 25/31, .0025 |

**Meaning.** With their questions and only the mean of the answers (no re-ranking), the fine-tuned 0.8B is on par with
their GPT-3.5 system with embedding re-ranking, and the 9B is significantly better on WSS@95%. In the paper: app:qa
text, Table tab:qa row "GPT-3.5, published" at abstract level only.


## 57. SYNERGY+ test split, untrained vs fine-tuned, all three sizes (2026-12-03)

**What.** The 23 reviews of the official SYNERGY+ test split (115,054 records; mixed domains, no Cochrane reviews)
scored once with the frozen final models (`<size>_cochrane_lr0.0001_dta_cont_seed<s>`; 0.8B seeds 1–3, 4B and 9B
seed 1) and their untrained bases (`base_<size>_seed0`), at the user's request (2026-12-03). The split was dropped
as a benchmark on 2026-11-24 (paper/NOTES.md), so this result is extra and not in the main tables. Rows:
[scripts/synergy_test_rows.py](scripts/synergy_test_rows.py) (release/screener/prompt.row, the review's criteria
text as it is; no record dropped: 10,253 without abstract scored on the title, 3 with neither title nor abstract
scored as an empty record). Scorer scripts/score_vllm.py unchanged ([runs/synergy-test.sh](runs/synergy-test.sh),
GPU 0, size by size, 2026-12-03 11:49–15:36 UTC). Pilot: 500 records, untrained 0.8B. Metrics:
[scripts/synergy_test_report.py](scripts/synergy_test_report.py) → `results/synergy_test/`.

**Labels.** "abs" = title/abstract labels, only the 12 reviews that have them (3,059 includes); "final" =
post-full-text labels, all 23 reviews (1,493 includes). Not CLEF TAR labels; most SYNERGY+ labels are final.

**Leakage.** 751 records (0.65%) are papers the final models were trained on (PMID or normalized title in stage 1
Cochrane or stage 2 DTA rows; no DOIs in the training rows), 328 of them as positives; 8 are SYNERGY+ final includes;
440 are in Walker_2018 (`results/synergy_test/leakage.json`). The models are frozen, so the records stay in and
metrics are also given without them.

**Result (all records; without the 751 the numbers move by at most 0.4).**

| System | MAP abs | WSS@95% abs | TNR@95% abs | MAP final | WSS@95% final | TNR@95% final | rec/s |
|---|---|---|---|---|---|---|---|
| untrained 0.8B | 24.9 | 19.4 | 27.7 | 11.0 | 24.8 | 30.7 | 292 |
| untrained 4B | 44.1 | 37.1 | 47.4 | 37.2 | 60.9 | 68.0 | 57 |
| untrained 9B | 47.4 | 38.8 | 49.6 | 40.2 | 67.3 | 74.7 | 31 |
| fine-tuned 0.8B (3 seeds) | 43.9 | 42.7 | 54.5 | 33.8 | 60.1 | 67.1 | 292 |
| fine-tuned 4B | 52.5 | 51.7 | 64.4 | 46.2 | 72.5 | 79.9 | 57 |
| fine-tuned 9B | 54.2 | 54.6 | 67.8 | 47.6 | 75.6 | 83.1 | 31 |

Fine-tuned minus untrained, MAP [95% bootstrap CI over reviews], reviews better: 0.8B abs +19.0 [12.7, 25.2] 12/12,
final +22.8 [16.3, 30.1] 23/23; 4B abs +8.4 [3.2, 14.0] 10/12, final +9.0 [4.3, 14.1] 17/23; 9B abs +6.8 [2.9, 10.8]
10/12, final +7.4 [3.7, 11.2] 18/23. TNR@95% gains: abs +26.8 / +17.0 / +18.3, final +36.5 / +11.9 / +8.5, all CIs
above 0. 0.8B seeds (MAP final): 33.6, 33.2, 34.7.

**Meaning.** The fine-tuning, done on Cochrane and CLEF DTA only, transfers to reviews outside Cochrane and partly
outside medicine: every size improves on every metric, with the same pattern as on CLEF TAR test (largest gain at
0.8B; fine-tuned 4B above untrained 9B). Absolute values are lower than on CLEF TAR test (fine-tuned MAP abs 43.9 /
52.5 / 54.2 vs 59.8 / 66.6 / 68.5), and the abs column rests on 12 reviews. The 9B adds little over the 4B here
(+1.7 MAP abs). Leakage does not explain the gains.

## 58. SYNERGY+ test split: our models vs the published ASReview simulations, same records (2026-12-03)

**What.** van der Kuil et al. (2026, SYNERGY+ preprint) report only ASReview LAB active-learning simulations
(ELAS-u4 TF-IDF+SVM, ELAS-h3 mxbai+SVM, ELAS-l2 multilingual-e5+SVM; 1 random include + 1 random exclude as priors, 10
seeds, all 114 reviews; Table 5: median WSS@95 0.781 / 0.801 / 0.779). Their per-review simulation output and metric
notebook are on OSF (https://doi.org/10.17605/OSF.IO/F7EMH; downloaded 2026-12-03, 30 + 49 MB, rate-capped, to
`data/raw/synergyplus_osf/`). [scripts/synergyplus_asreview_compare.py](scripts/synergyplus_asreview_compare.py)
maps their record ids onto the 23 test reviews (synergy_dataset 2.2 filter: open access and an abstract of ≥ 20 words
or ≥ 100 characters; every simulated label checked against the mapping) and restricts the entry-57 scores to the same
records: **33,001 of 115,054 records, 597 final includes**. Frozen models, no new scoring. Labels: post-full-text.

**Two WSS@95 definitions for theirs.** Their notebook reproduces their Table 5 exactly (0.781 / 0.801 / 0.779), but it
divides the found includes (prior included) by the include count *without* the prior, so 95% recall is reached early
on reviews with few includes. "Standard" = ours (metrics.ranked_metrics): both priors read and found, R = all includes,
read until ceil(0.95 R). Per review: median over their 10 seeds (as they report). Ours: zero-shot, no label of the
review; theirs uses 2 labels and then every label it screens.

**Result (WSS@95, mean over the 23 reviews; median in brackets).**

| System | WSS@95 standard | WSS@95 their definition |
|---|---|---|
| ASReview ELAS-u4 | 65.2 (69.2) | 73.5 (76.1) |
| ASReview ELAS-h3 | 72.1 (77.2) | 77.2 (80.5) |
| ASReview ELAS-l2 | 65.3 (70.2) | 76.2 (81.2) |
| untrained 9B | 69.2 (70.6) | – |
| fine-tuned 0.8B (3 seeds) | 64.3 (66.7) | – |
| fine-tuned 4B | 73.2 (77.4) | – |
| fine-tuned 9B | 78.4 (80.0) | – |

Paired, ours − theirs, standard definition for both [95% bootstrap CI], reviews better, randomization p (unadjusted):
fine-tuned 9B vs u4 +13.1 [6.3, 20.8] 18/23 p .0007; vs h3 +6.3 [1.0, 12.4] 17/23 p .037; vs l2 +13.1 [7.9, 18.6]
21/23 p < .0001. Fine-tuned 4B: +8.0 / +1.2 / +7.9 (vs l2 p .033, others CI or p include 0). Fine-tuned 0.8B: −0.9 /
−7.7 / −1.0 (on par with u4 and l2, below h3, p .06). Against their own (lenient) definition the 9B is still ahead of
all three (+4.9 [0.8, 9.5] vs u4; +1.2 and +2.2 vs h3 and l2, CIs include 0); the 0.8B is 9–13 behind.
Output: `results/synergy_test/asreview_{per_review,paired}.csv`.

**Meaning.** On the records the dataset authors simulated, the fine-tuned 9B, zero-shot, saves more work at 95%
recall than their active-learning baselines, which see labels from the review; the 4B is on par with the best of them
(mxbai+SVM) and above TF-IDF and e5; the 0.8B is on par with TF-IDF and e5. Comparisons with their Table 5 numbers must
note their recall denominator (inflates WSS@95 by 5–11 points here). Their simulations use only 29% of the records
(open-access with abstract), so this is not the full test split of entry 57. Their per-review numbers are a copy of
their run, so in the paper they belong in related work or an appendix, with the setting difference stated.

**Update (2026-12-03, user: one WSS@95 definition for every system).** The appendix (app:synergy, tab:synergy) uses
the standard definition (Cohen et al. 2006: N = all records, recall over all includes; metrics.ranked_metrics) for
their runs too, start records counted as read and the start include as found. Their notebook's deviation has no
stated reason: their text cites Cohen 2006 for WSS@95 and defines TTR@95 over "95% of included records", and the
notebook comment ("+1 for the guaranteed positive prior") counts the start include as found while its denominator
(ASReview's total_n_relevant_records) excludes it. Generous to them: per-review median over their 10 runs and the
per-review best of their three configurations (standard definition: mean 74.4, median 78.5). Fine-tuned − best of
three [95% CI], reviews better, Holm over 3 sizes: 0.8B −10.1 [−17.5, −3.1] 8/23 .032; 4B −1.2 [−8.5, +5.8] 14/23
.76; 9B +3.9 [−0.7, +9.1] 15/23 .28. Sensitivity: start records removed from N, R and the order (asreview-insights
style) changes their means by ≤ 0.4. `results/synergy_test/asreview_strict.csv`.

## 59. Decision models vs rerankers on patient–trial matching, TREC Clinical Trials 2022 (2026-12-01/02, written up 2026-12-03)

**What.** Design fixed before scoring (paper/NOTES.md 2026-12-01, two entries): every judged (patient, trial) pair of
TREC CT 2022 (50 topics, 35,394 pairs: 3,939 eligible / 3,036 excluded / 28,419 not relevant; the track overview
reports 35,394 judged pairs with 3,949 / 3,047 / 28,481, which do not add up to 35,394, so our counts are the qrels
file's), trials from the 2021-04-27 ClinicalTrials.gov snapshot. No TREC training for the main rows; 2022 scored once
per frozen model; nothing chosen on 2021. Trial = criteria side (state / Query), patient = record side (instructions /
Document). Decision models (untrained and fine-tuned screening models, 0.8B seeds 1–3, 4B, 9B): one 3-option Choice
(eligible / excluded / not relevant, option texts from the TREC 2021 assessor instructions). Rerankers (Qwen3-Reranker
0.6B / 4B / 8B zero-shot and fine-tuned with our screening recipe, entry 51): one relevance score, two fixed
instructions (relevance; eligibility), both reported, eligibility = main row (fixed by argument before scoring). No
prompt truncated. Scripts: `scripts/trec_ct_rows.py`, `scripts/score_trec_ct.py`, `scripts/trec_ct_report.py` →
`results/trec_ct/{report_2022.md, summary_2022.csv, paired_2022.csv, paper_tests_2022.csv, paper_rows_2022.tex}`.
Main metric: per topic AUROC eligible vs excluded among the relevant pairs (decision: p_el / (p_el + p_ex)), mean over
the 50 topics; paired randomization test over topics, Holm over the 12 main-metric comparisons (3 sizes × untrained /
fine-tuned × 2 instructions).

**Result (mean over topics, %; reranker [eligibility instruction]).**

| Size | Reranker zero-shot | Reranker fine-tuned | OneJev untrained | OneJev fine-tuned |
|---|---|---|---|---|
| AUROC eligible vs excluded, 0.6B / 0.8B | 60.8 | 65.2 | 66.2 | 67.8 |
| 4B | 71.5 | 76.5 | 83.1 | 82.7 |
| 8B / 9B | 76.7 | 77.6 | 84.3 | 85.6 |
| AUROC relevant vs not, 0.6B / 0.8B | 86.4 | 85.2 | 83.0 | 86.8 |
| 4B | 89.6 | 89.4 | 85.3 | 87.6 |
| 8B / 9B | 89.4 | 89.2 | 84.2 | 88.3 |
| NDCG@10 (gains 2/1/0), 4B | 76.0 | 76.5 | 74.8 | 78.2 |
| 8B / 9B | 78.2 | 77.3 | 77.4 | 80.6 |

Decision − reranker on the main metric (both instructions; Holm over 12): fine-tuned 4B +6.3 / +8.2 (39, 43 of 50
topics; Holm p ≤ .0002), fine-tuned 9B vs 8B +8.0 / +9.2 (44, 43; ≤ .0001), untrained 4B +11.6 / +13.8, untrained 9B
+7.6 / +10.3 (all ≤ .0001); 0.8B vs 0.6B fine-tuned +2.6 / +3.7 (Holm .13 / .07), untrained +5.5 / +6.2 (.059 / .022).
On relevant vs not relevant the rerankers are equal or ahead (fine-tuned 4B −1.8 / −2.1, bootstrap CIs below 0).
Training-data ablation (0.8B, 3 seeds, stage 2 = DTA + 14,238 TREC CT 2021 rows): eligible vs excluded 67.8 → 79.7
(+11.9 [+8.7, +14.9]); the equal-data Reranker-0.6B + TREC 73.7 / 75.1; screening val unchanged for both (MAP abs
+0.2 / +0.7).

**Meaning.** Where the question has more than two answers, here whether a relevant patient is eligible or excluded, the
decision model separates the classes clearly better than a reranker of the same size, untrained or trained with the
same screening data, at 4B and 9B (+6 to +14 AUROC points). A single relevance score cannot express "relevant but
excluded"; the rerankers are as good or better at the relevance distinction they are built for. At 0.8B the gap is
small without in-domain data. This is the case for a decision model that Table tab:reranker (a tie on binary
screening) cannot make. Speed (pairs/s, 2022): decision 204 / 39 / 21, reranker 290 / 48 / 27 (0.8B/0.6B, 4B, 9B/8B).

## 60. Qwen3-Reranker on the per-criterion questions of Akinseloyin et al. (Table tab:qa protocol), 31 test reviews (2026-12-03)

**What.** The question-level evaluation of entry 56 / Table tab:qa for the rerankers of entry 51 (user 2026-12-03: to
show what the decision model adds). Each question of a review is the reranker's `<Query>`, the record the `<Document>`,
instruction unchanged (the screening TASK the fine-tuned rerankers were trained with); score = mean of P(yes) over the
review's questions. Frozen models, test + test_other scored once: Reranker-4B zero-shot and fine-tuned (seed 1);
Reranker-0.6B zero-shot and fine-tuned seed 1 as a first test only (user: then only 4B, the comparable size; no 8B, no
further 0.6B seeds). Pilot on CD012164 (answers reused). `scripts/critq_score_reranker.py`, `runs/critq-reranker.sh`,
answers in `runs/critq/reranker-*`; analysis `scripts/akinseloyin_reranker.py` → `results/akinseloyin_reranker/`
(OneJev answers from entry 56; Holm within each size group over 2 levels × 3 metrics). rec/s of the fine-tuned 0.6B
lost (its test log was overwritten by a queue restart that rescored nothing; answers complete).

**Result (their questions; abstract / content level, %).**

| System | MAP | WSS@95% | TNR@95% | rec/s |
|---|---|---|---|---|
| Reranker-4B zero-shot | 36.9 / 33.1 | 61.6 / 72.2 | 69.6 / 79.1 | 14 |
| Reranker-4B fine-tuned | 45.8 / 43.5 | 66.9 / 78.5 | 75.3 / 85.7 | 14 |
| OneJev-4B untrained | 37.9 / 39.6 | 57.6 / 75.4 | 65.5 / 82.5 | 18 |
| OneJev-4B fine-tuned | 41.8 / 42.4 | 64.0 / 77.8 | 72.3 / 85.0 | 18 |
| Reranker-0.6B zero-shot (test) | 28.3 / 23.1 | 53.4 / 62.5 | 61.0 / 69.1 | 76 |
| Reranker-0.6B fine-tuned s1 (test) | 37.2 / 34.8 | 59.0 / 71.4 | 66.9 / 78.2 | – |
| OneJev-0.8B fine-tuned s1 | 40.7 / 43.6 | 58.8 / 76.6 | 66.4 / 83.6 | 72 |

Fine-tuned OneJev − fine-tuned reranker, 4B: MAP −3.9 / −1.1, WSS@95% −3.0 / −0.7, TNR@95% −3.0 / −0.7 (11–14 reviews
better; none significant, smallest Holm p .61). 0.6B/0.8B: abstract level equal (MAP +3.6), content level +8.8 MAP,
+5.2 WSS@95% (Holm .08 / .11). From the single question to their questions, abstract MAP falls by 16.8 (OneJev-4B) vs
10.8 (reranker; difference Holm .15).

**Meaning.** On yes/no questions per criterion the two trained families tie, as on the single question (entry 51): the
reranker's screening training carries over to these questions as well as ours. No ranking advantage of the decision
model on binary questions. With several questions per record the decision model is faster (record as the shared
prefix; 18 vs 14 rec/s at 4B), the reranker reads the record once per question. Not in the paper (user 2026-12-14: the per-criterion questions are not part of the decision-model vs reranker comparison).

## 61. Review title before the criteria, all sizes, val + test (2026-12-01 to 2026-12-03, written up 2026-12-03)

**Question** (user, 2026-12-01): does the review title in the state help? One factor: `state.review` changes from
`{"criteria": c}` to `{"title": t, "criteria": c}` (scripts/add_review_title.py → `data/release_title`; Cochrane page
title in stage 1, CLEF TAR topic "Title:" otherwise), in both training stages and at scoring. Everything else as the
paper models (continued adapter, same seeds and row order, last step): 0.8B seeds 1–3 (runs/title-ablation.sh,
title-seed.sh), 4B and 9B seed 1 (title-4b.sh, title-9b.sh). Runs in `runs/title/` (same names as runs/final). Val in
vLLM; then the title models served with criteria only / title only (val; title-4b-inputs.sh, title-9b.sh; 0.8B title
only: seed 1). Test + test_other scored once per frozen model after the val runs (title-test.sh 2026-12-02,
title-test-9b.sh 2026-12-03); test not used for any choice. Also, no retraining: the criteria-only 0.8B with the title
as a first text line of the criteria (runs/abbrev-diag.sh, val). Analysis: `scripts/title_ablation_report.py` →
`results/title_ablation/` (paired bootstrap as base_report.py).

**Result** (macro %, abstract / content; 0.8B mean of 3 seeds):

| Size | Input | Val MAP | Val WSS@95% | Test MAP | Test WSS@95% |
|---|---|---|---|---|---|
| 0.8B | criteria (paper) | 60.2 / 56.0 | 76.6 / 84.0 | 53.6 / 50.4 | 73.2 / 82.0 |
| 0.8B | title + criteria | 64.4 / 61.2 | 78.7 / 85.1 | 55.2 / 53.2 | 73.7 / 83.5 |
| 0.8B | title model, criteria only | 62.3 / 59.3 | 77.8 / 84.4 | | |
| 0.8B | title model, title only (s1) | 42.7 / 41.3 | 67.4 / 74.9 | | |
| 0.8B | criteria model, title as text | 63.0 / 59.1 | 78.2 / 84.8 | | |
| 4B | criteria (paper) | 67.0 / 68.8 | 81.5 / 88.0 | 58.6 / 58.5 | 76.5 / 84.0 |
| 4B | title + criteria | 70.2 / 69.8 | 80.3 / 87.6 | 60.3 / 59.4 | 77.1 / 83.7 |
| 9B | criteria (paper) | 69.2 / 68.2 | 83.4 / 88.3 | 60.7 / 59.4 | 76.6 / 84.6 |
| 9B | title + criteria | 69.8 / 68.4 | 81.0 / 88.1 | 60.4 / 61.0 | 77.1 / 84.6 |

Title minus criteria, 95% bootstrap CI: val 0.8B MAP abs +4.2 [+1.0, +8.1] (10/17), content +5.2 [+1.7, +9.7]
(10/16); 4B +3.3 [−0.4, +7.1], WSS@95% abs −1.2 [−3.1, +0.8]; 9B +0.6 [−1.8, +2.9], WSS@95% abs −2.4 [−5.2, −0.0].
Test (31 / 28): 0.8B MAP +1.6 [−0.5, +4.2] (19/31), content +2.8 [+0.2, +5.7] (20/28), WSS@95% content +1.5
[+0.1, +3.1]; 4B +1.7 [−0.4, +4.3] / +0.8 [−0.8, +2.8]; 9B −0.4 [−2.1, +1.3] / +1.6 [−0.9, +5.2]. Title only: −15 to
−17.5 MAP abs at every size. Criteria model + title as text: +2.8 [+0.6, +5.2] abs, +3.1 [+0.7, +5.7] content.

Speed: the 2026-12-02 test timings of the title models are not usable (0.8B seed 1: 110 rec/s on test vs 253 on val;
it ran next to the 4B scoring). Clean back-to-back timing of both 0.8B variants: runs/timing-title.sh (2026-12-03
night, `vllm_timing/`); result: to be added.

**Meaning:** on val the title helps only the 0.8B (MAP at both levels, CIs exclude 0); at 4B/9B no MAP gain and lower
abstract-level WSS@95%. Decision (user, 2026-12-03): the 0.8B title model as an extra row of tab:main (chosen on val,
not part of the significance tests), all sizes in appendix `app:title`. On test the 0.8B gain is smaller than on val
(+1.6 abs, CI includes 0; +2.8 content, CI excludes 0). The criteria carry most of the signal (title only −15 MAP); the
criteria-only 0.8B gets most of the gain from the title as text without retraining, so the small model mainly lacks
the topic named in one line.

## 62. Uploaded adapters (josh-oo/screener-*) reproduce the reported scores; title adapters uploaded (2026-12-03 night)

**What** (user, 2026-12-03): fresh download of `josh-oo/screener-{0.8B,4B,9B}` (own cache, force_download; commits
3029884, 45c116a, 3c1fbcc), merge onto the pinned OneJev base, vLLM scoring with scripts/score_vllm.py (same settings,
vLLM 0.34.0) of a sample of 6 test reviews (numpy default_rng(0): test CD010753, CD011571, CD012069; test_other
CD012080, CD012233, CD012567; 20,014 records), compared with `runs/final/<run>/vllm` (the source of the paper tables).
Seed 1 at every size (0.8B: seed 1 of the 3 the paper averages). `scripts/hf_verify.py`, `runs/hf-verify.sh` →
`runs/hf_verify/report.md`, `per_review.csv`.

**Result:** adapter files and merged weights byte-identical to runs/final (SHA-256) at all sizes. Scores: 12 of 18
(size, review) pairs identical; in the other 6 every record moves by up to 0.036 (mean |dp| ≤ 0.0016, Spearman ≥
0.99995). Per-review metrics within 0.5 points except 9B CD010753 (MAP abs 62.2 vs 63.7, content 50.0 vs 51.2); sample
means within 0.25 points. Since the weights are identical, the differences are vLLM run-to-run variation (bf16 kernels,
whole reviews shifted), not the upload.

Also: `josh-oo/screener-0.8B` is public, 4B and 9B private (user, 2026-12-03: leave it public). Title adapters
(entry 61, seed 1) uploaded to private repos `josh-oo/screener-{0.8B,4B,9B}-title` (`scripts/hf_upload_adapters.py
--title`, `runs/hf-upload-title.sh`).

**Meaning:** the public/private adapters are the reported models. Re-running vLLM can shift a single review's scores
slightly, so single-review metrics in the paper carry about ±1.5 points of serving noise; macro means are unaffected at
the reported precision on this sample.

## 63. Screening as a three-option question (include / unclear / exclude), frozen models, 17 val reviews (2026-12-03/04)

**What.** Design fixed before scoring (paper/NOTES.md 2026-12-03): the existing untrained and fine-tuned decision
models (0.8B seeds 1-3, 4B, 9B seed 1), no training, asked one Choice per record instead of the binary question:
include ("meets all inclusion criteria and none of the exclusion criteria") / unclear ("may meet the criteria, but its
title and abstract do not give enough information to decide; the full text is needed") / exclude; state, record and
readout as the binary rows (`scripts/screen3_score.py`, `runs/screen3-val.sh`, GPU 1, 2026-12-03 23:20 to 12-04 00:31
UTC). Ranking: abstract level by 1 - P(exclude), content level by P(include). Include split: AUROC content-level vs
abstract-only includes among the abstract-level includes, per review (15 val reviews with both), by P(include) /
(P(include) + P(unclear)) vs the binary P(yes). Added after the 0.8B and 4B results were seen (user: show a decision-model
benefit as on TREC, entry 59): the same AUROC from the rerankers' existing val P(yes) (Table tab:reranker instruction),
decision vs reranker of the same size, untrained vs zero-shot and fine-tuned vs fine-tuned, Holm over these 12.
`scripts/screen3_report.py` -> `results/screen3/{summary.csv, tests.csv, tests_reranker.csv, reranker_auroc.csv,
per_review.csv}`.

**Result (val, %).** Three-option minus binary on MAP / WSS@95% / TNR@95%: fine-tuned models within ±1.7 at every size
and level (none significant); untrained 0.8B much worse (abstract WSS@95% -19.1, Holm .009), untrained 4B/9B worse at
the abstract level (WSS@95% -10.2 / -5.1, n.s. after Holm). Mean P(include / unclear / exclude): fine-tuned 0.8B
.16/.10/.74, 4B .12/.07/.81, 9B .10/.06/.84; untrained .22/.28/.50, .12/.21/.67, .11/.15/.74.

Include split (AUROC content-level vs abstract-only includes):

| Size | Reranker zero-shot | Reranker fine-tuned | Decision untrained binary / 3-option | Decision fine-tuned binary / 3-option |
|---|---|---|---|---|
| 0.6B / 0.8B | 68.9 | 77.4 (3 seeds) | 65.5 / 57.3 | 71.9 / 73.5 (3 seeds) |
| 4B | 72.4 | 72.7 | 76.2 / 79.7 | 83.9 / 85.1 |
| 8B / 9B | 74.2 | 75.2 | 86.5 / 83.8 | 83.5 / 84.9 |

Decision - reranker: 4B fine-tuned +11.2 / +12.4 (p .07 / .014), 9B fine-tuned +8.3 / +9.7 (.27 / .050), 9B untrained
+12.3 / +9.5 (.014 / .11), 4B untrained +3.8 / +7.3; 0.8B -3.4 to -11.6. After Holm over 12 none below .16.

**Meaning.** The frozen models gain nothing from being asked with a middle option: trained on the binary question,
they put little mass on "unclear", and screening ranks are unchanged. In the direction of TREC (entry 59), the 4B/9B
decision models separate records that survive full text from those excluded after full text 8-12 AUROC points better
than same-size rerankers, but this comes from the decision models in either question format, not from the three
options, and 15 val reviews do not make it significant. Test not scored (no frozen configuration chosen for it).

**Update 2026-12-04: both asked the three options (design paper/NOTES.md 2026-12-04, fixed before scoring).** The
rerankers (same training data as the decision models) asked once per option with the decision model's option texts as
instruction, softmax over the per-option log-odds (`scripts/screen3_score_reranker.py`, `runs/screen3-rr-val.sh`, both
GPUs, 2026-12-04 08:57-10:20 UTC; 0.6B 134 rec/s, 4B 24, 8B 13 for three prompts per record). Same rankings and metrics
as the decision models' 3-option rows; Holm over all 42 tests (`results/screen3/{tests_3opt_vs_reranker.csv,
summary_3opt_reranker.csv}`).

| Size, fine-tuned (untrained vs zero-shot) | Decision | Reranker | Holm p |
|---|---|---|---|
| Abstract MAP (by 1 - P(exclude)), 0.8B / 0.6B | 59.7 (13.8) | 3.4 (7.6) | .001 (.046) |
| 4B | 66.2 (41.0) | 3.1 (5.3) | .001 (.001) |
| 9B / 8B | 69.7 (53.3) | 3.4 (3.6) | .001 (.001) |
| Content MAP (by P(include)), 0.8B / 0.6B | 56.0 (12.5) | 9.5 (3.7) | .001 (.021) |
| 4B | 68.4 (44.0) | 33.6 (12.2) | .001 (.001) |
| 9B / 8B | 70.0 (58.1) | 28.3 (26.5) | .001 (.004) |
| AUROC content vs abstract-only includes, 0.8B / 0.6B | 73.5 (57.3) | 60.5 (59.9) | .046 (.87) |
| 4B | 85.1 (79.7) | 64.1 (65.6) | .009 (.046) |
| 9B / 8B | 84.9 (83.8) | 68.5 (68.8) | .094 (.13) |

The decision model is ahead in 41 of the 42 comparisons (39 significant after Holm); every WSS@95% / TNR@95% follows MAP. Why: the
reranker gives the same P(yes) to all three statements (fine-tuned 4B, abstract-level includes .86 / .86 / .86 for
include / unclear / exclude, excludes .12 / .13 / .12; ranking by any single statement's P(yes) gives MAP abs 67), so
it scores topical relevance and ignores what the statement says, including its negation; the softmax over three nearly
equal scores leaves noise, and 1 - P(exclude) ranks at or below chance. Fair-play caveats: the reranker was never
trained on option statements (neither was the decision model on these options), and one instruction wording was
tried (fixed before scoring, not tuned). Meaning: on the three-option task, with the same options, records and training
data, the decision model is far better at every size; a reranker cannot be asked a question with more than two
answers, which is the screening counterpart of the TREC result (entry 59).


**Per-statement view (2026-12-04, chosen after the reranker scores were seen: exploratory, val only, test not scored).**
Does each score follow the statement? AUROC of abstract-level includes vs all other records by the score for each
statement (decision: P(option) from one softmax; reranker: P(yes) for that statement alone), per review, mean over 17
val reviews (`results/screen3/statement_auroc.csv`, per review in `statement_auroc_per_review.csv`):

| Model (untrained / fine-tuned) | Include | Unclear | Exclude |
|---|---|---|---|
| Reranker-0.6B (ft: 3 seeds) | 86.8 / 95.6 | 87.4 / 95.4 | 87.0 / 95.6 |
| Decision 0.8B (ft: 3 seeds) | 77.4 / 96.5 | 48.1 / 56.7 | 25.2 / 3.6 |
| Reranker-4B | 92.6 / 98.0 | 92.4 / 98.0 | 93.1 / 98.0 |
| Decision 4B | 90.7 / 97.7 | 54.2 / 57.5 | 10.7 / 2.4 |
| Reranker-8B | 94.0 / 98.0 | 93.7 / 97.9 | 94.1 / 97.9 |
| Decision 9B | 95.5 / 98.2 | 70.3 / 59.5 | 5.8 / 1.8 |

Reranker: the three statements differ by at most 5.4 points in any review (fine-tuned at most 1.5); the "unclear"
statement has no negation and gets the same ranking, so the reranker ignores the statement as a whole, not only negation.
Decision model: include - exclude at least 5.2 points in every review (untrained 0.8B), at least 82 after fine-tuning.
Time for the three statements: reranker 2.9-3.1x its binary time, decision model 1.00-1.06x. In the paper in Appendix
app:reranker (Table tab:screen3, merged with the binary reranker comparison). Open: statement in the Query instead of the Instruct (one wording tried); test once
after the metric is fixed in NOTES.

## 64. Search without a Boolean query in the metrics of Lagopoulos & Tsoumakas 2020 (2026-12-08)

**Why.** CLEF TAR 2019 defined the search without a Boolean query as Subtask 1 and received no runs (overview §5).
Lagopoulos & Tsoumakas 2020 ("From Protocol to Screening", arXiv 2011.09752, no venue found) later ran a Boolean-free
search on the CLEF TAR 2019 reviews: Elasticsearch over the PubMed 2019 baseline with the review title and objective
as queries, then an inter-review learning-to-rank stage and an intra-review relevance-feedback stage (uses the
review's own labels). So "first results on Subtask 1" does not hold. Question: how do our frozen dense-search rankings
(entry 50) compare in their metrics?

Citation sweep (2026-12-08): all 95 papers citing the 2019 overview on Semantic Scholar (titles, abstracts, citation
contexts; candidates read). Only two run Subtask 1: L&T 2020 (above) and Clipa & Di Nunzio 2020 (Information 11(2):103):
"We chose subtask1 (T1) of the 2018 and 2019 tracks [...] T1 uses as dataset all the articles present on PUBMED"
(Terrier lexical models, query expansion + pseudo-relevance feedback, rank fusion; 2018 and 2019 T1 topics merged, so
no 2019-only number; P@k, NDCG@k, R@R in image tables). The rest rank the Boolean set (Subtask 2), build Boolean
queries, or only cite the collection; FASS-BSLR (IEEE Access 2024, own dataset) could not be read. Not covered: work
that uses the 2019 Task 1 files without citing the overview, and papers Semantic Scholar does not index.

**Data.** Their fork of the CLEF-TAR repo (github.com/sakrifor/tar, commit in
`data/raw/sakrifor_tar_2019task1/COMMIT`) has the 2019 Task 1 files that the official repo lacks: topics, protocols,
official Task 1 qrels (abstract, content) and their updated content-level qrels (`task1.test.new.*.2020.qrels`,
Cochrane included studies scraped; 708 relevant over 18 intervention reviews, 623 `EXISTS` + 85 `NEW`). Their test set:
16 intervention reviews, all among our 20 (missing: CD011140, CD011571, CD012164, CD012342). The official Task 1
abstract qrels contain our Boolean-set abstract-level includes (checked) but more records (1,315 vs 937 over the 20
reviews), so they are not identical to the Task 2 labels we report elsewhere; not investigated (resolved in entry 68:
the 378 further includes are all outside the Boolean set).

**Method.** `scripts/dense_lagopoulos_compare.py`, from the frozen score files of runs/dense-cont.sh and
runs/dense-9b-cont.sh (no model run; test already scored once per frozen model in entry 50). Rankings of the top
K = 50,000 of the HyDE-Llama MedCPT search: MedCPT order, and P(include) of 0.8B seeds 1-3 (mean over seeds) and 9B.
Every relevant PMID is in the denominator, also outside the top 50k or the date range. Macro over reviews; AP over the
50k list (AP@5000 over the top 5000, the CLEF run cap, is the same to 0.001); last_rel = rank of the last relevant found.
Outputs: `results/dense_search/lagopoulos_compare.md`, `lagopoulos_per_review.csv`.

**Result, their 16 intervention test reviews** (recall in %):

| Labels | Ranking | R@100 | R@1000 | R@5000 | R@50k | MAP | last_rel |
|---|---|---|---|---|---|---|---|
| CLEF Task 1 abs | MedCPT | 33.9 | 63.8 | 83.8 | 92.8 | 0.161 | 20,997 |
| | 0.8B (3 seeds) | 55.5 | 79.2 | 89.7 | 92.8 | 0.427 | 10,164 |
| | 9B | 59.6 | 83.6 | 91.1 | 92.8 | 0.504 | 7,512 |
| CLEF Task 1 content | MedCPT | 51.7 | 78.9 | 91.5 | 96.6 | 0.162 | 8,873 |
| | 0.8B (3 seeds) | 75.4 | 89.7 | 95.1 | 96.6 | 0.464 | 5,984 |
| | 9B | 84.2 | 92.8 | 95.9 | 96.6 | 0.597 | 4,344 |
| L&T 2020 | MedCPT | 52.6 | 81.8 | 93.7 | 99.1 | 0.187 | 8,976 |
| | 0.8B (3 seeds) | 79.0 | 92.7 | 98.1 | 99.1 | 0.536 | 3,077 |
| | 9B | 87.6 | 95.8 | 98.9 | 99.1 | 0.677 | 2,227 |

Their numbers (L&T 2020 labels): test set, 26 reviews of 4 types (Table 3): initial retrieval R@5000 50.6, MAP 0.041,
last_rel 50,218; inter-review 55.7 / 0.049; intra-review (uses labels) 72.4 / 0.099 / 5,638; Table 8: hybrid 73.3 /
0.097 (R@100 18.8), AUTO-TAR 70.4 / 0.093, PubMed 31.4 / 0.016. Intervention row of Table 4 (train/test split not
stated): primary 64.0 / 0.042, inter 64.6 / 0.048, intra 82.3 / 0.092. All 20 of our reviews: same picture (L&T labels:
0.8B 98.3 / 0.570, 9B 99.0 / 0.713).

**Meaning.** On their reviews and labels, our zero-shot pipeline finds almost all relevant studies within 5,000 records
(98-99% vs their 72-82%) and has 5-7x their MAP; even our first stage alone (MedCPT, 93.7 R@5000) is above their
full pipeline, which uses the review's labels. Not a same-records comparison: (1) inputs: they query with title +
objective, our HyDE query comes from the selection criteria of the published review (CLEF's protocol files hold the
published review's criteria, evaluation.tex), which may carry more information than the protocol objective;
(2) we restrict candidates to the review's search date range (from the Subtask 2 topic file), they state no date limit;
(3) PubMed 2026 vs 2019 baseline; (4) review set: their Table 3 mixes 4 review types, Table 4's intervention row has
no stated split; (5) no per-review scores or runs of theirs, so no paired test. Usable in related work / results as
"on the same reviews and labels, in their metrics", with these caveats.

## 65. Specificity and precision at the fixed threshold, 31 test reviews (2026-12-08)

**Run** ([scripts/fixed_threshold_metrics.py](scripts/fixed_threshold_metrics.py); outputs
`results/test_all/fixed_threshold_metrics.csv`, `fixed_threshold_per_review.csv`): no new scoring. Same thresholds and
models as entry 47 (frozen continued-adapter models; 0.8B: per-review mean over seeds 1–3). Per review and label level:
sensitivity, specificity, precision, F1, records removed; macro over 31 reviews (content level: 28 with a content-level
include), 95% bootstrap CI over reviews (10,000, seed 0). Sensitivity and removed checked against entry 47.

| Model | Sens abs | Spec abs | Prec abs | Sens content | Spec content | Prec content | Removed |
|---|---|---|---|---|---|---|---|
| 0.8B (3 seeds) | 93.2 [89.9, 96.0] | 81.0 [74.7, 86.3] | 22.3 [16.1, 29.5] | 97.7 | 78.5 | 13.0 | 77.8 |
| 4B | 92.9 [89.2, 96.1] | 84.5 [78.6, 89.5] | 26.8 [19.7, 34.2] | 98.8 | 82.0 | 15.3 | 81.0 |
| 9B | 92.7 [89.5, 95.7] | 85.2 [79.5, 89.8] | 26.5 [19.8, 33.6] | 99.0 | 82.8 | 15.4 | 81.8 |

Base rate: 5.6% abstract-level and 3.2% content-level includes per review (macro). Entry 47's 0.8B content sensitivity
97.8 was the mean of the rounded seed values; unrounded it is 97.7 (paper corrected).

**Meaning:** larger models are 3–4 points more specific at the same sensitivity, but the CIs over reviews overlap on
every metric. Precision is low because includes are rare and the threshold targets 95% sensitivity. In the paper as
Table tab:threshold (a table, since whiskers of the three sizes would overlap).

## 66. BM25 with a cutoff fixed in advance; boxplots per review (2026-12-08)

**Run** ([scripts/fixed_cutoff_bm25.py](scripts/fixed_cutoff_bm25.py); outputs `results/test_all/fixed_cutoff_bm25.csv`,
`fixed_cutoff_per_review.csv`, `paper/latex/figures/fixed_cutoff_test.tex`): BM25 (query = review title, the BM25 row
of the main table; scores recomputed on CPU with the same code, test TNR@95% matches the main table for every review).
BM25 scores are not comparable across reviews, so the ranker's analogue of the fixed threshold is a fixed share q of
every review: q = smallest value (0.1-point steps) that keeps 95% of the pooled abstract-level includes of the 17 val
reviews; q = 84.5% (val recall 95.2%). Applied once to the 31 test reviews (BM25 is not trained, so frozen). Jev and
LGAR were left out: they have no val scores, and a val run of LGAR would cost about US$18 (user, 2026-12-08: BM25
only).

| | Sens abs | Spec abs | Prec abs | Sens content | Spec content | Prec content | Removed |
|---|---|---|---|---|---|---|---|
| BM25, top 84.5% | 96.4 [94.7, 98.0] | 16.0 [15.7, 16.4] | 6.2 [3.7, 9.4] | 98.3 | 15.7 | 3.5 | 15.4 |
| Random (expected) | 95.0 | 5.0 | 5.6 | 95.0 | 5.0 | 3.2 | 5.0 |

PicoJev rows: entry 65. Random: keep each record with probability 0.95; precision = share of includes per review.

**Meaning:** a fixed share is the simplest way to cut a ranker without labels of the review, and for BM25 it buys
little: the share needed for 95% val recall is so large that BM25 removes 15% of the records, at precision barely
above chance, against 78–82% removed by PicoJev at a similar sensitivity. The table, with BM25 and random rows, is in
the appendix (ROC-AUC section); BM25 numbers in the main text.

**Figure replaced (2026-12-09, user):** the sensitivity/specificity/precision boxplots are out of the paper. Instead,
[scripts/plot_threshold95.py](scripts/plot_threshold95.py) (`results/test_all/threshold95_per_review.csv`, val and test,
`paper/latex/figures/threshold95_test.tex`, Figure fig:threshold95): per review, the score at which it reaches 95%
abstract-level recall, against the threshold fixed on the pooled val includes. The figure shows the 17 val reviews,
the scores the threshold is fixed from (user); test only in the text. It depends heavily on the review:

| | Fixed (val) | Min | Q1 | Median | Q3 | Max | Reviews below fixed | Content-level median |
|---|---|---|---|---|---|---|---|---|
| val 0.8B (seed mean) | 0.304 | 0.031 | 0.228 | 0.619 | 0.777 | 0.979 | 7/17 | 0.863 |
| val 4B | 0.336 | 0.018 | 0.164 | 0.785 | 0.879 | 0.967 | 6/17 | 0.918 |
| val 9B | 0.308 | 0.054 | 0.196 | 0.686 | 0.915 | 0.977 | 6/17 | 0.939 |
| test 0.8B (seed mean) | 0.304 | 0.020 | 0.166 | 0.418 | 0.690 | 0.881 | 14/31 | 0.842 |
| test 4B | 0.336 | 0.034 | 0.168 | 0.614 | 0.846 | 0.958 | 13/31 | 0.941 |
| test 9B | 0.308 | 0.017 | 0.124 | 0.504 | 0.798 | 0.962 | 13/31 | 0.924 |

Reviews below the fixed threshold are those that lose more than 5% of their includes at it; the wide spread is why a
single threshold misses the 95% target on many reviews while removing less than it could on the rest.

## 67. Threshold rule: macro instead of pooled (2026-12-09)

**Run** ([scripts/threshold_rule_compare.py](scripts/threshold_rule_compare.py) ->
`results/test_all/threshold_rule_compare.csv`; rule in [scripts/threshold_rule.py](scripts/threshold_rule.py)): four
ways to fix one threshold on the 17 val reviews, frozen continued-adapter models, cached scores, applied to val and to
the 31 test reviews (test evaluated a second time; the pooled numbers were known). Macro over reviews; 0.8B: per seed,
then mean. Abstract level:

| Model | Rule | Threshold | Val sens | Test sens | Test < 95% | Test spec | Test prec | Test removed |
|---|---|---|---|---|---|---|---|---|
| 0.8B | mean of per-review thresholds | 0.510 | 88.2 | 87.0 | 19 | 86.0 | 27.1 | 82.8 |
| 0.8B | median of per-review thresholds | 0.620 | 87.0 | 83.7 | 22 | 88.4 | 30.8 | 85.2 |
| 0.8B | pooled (until now) | 0.304 | 91.3 | 93.2 | 14 | 81.0 | 22.3 | 77.8 |
| 0.8B | **macro** | 0.252 | 96.0 | 94.2 | 13 | 79.3 | 21.0 | 76.1 |
| 4B | mean | 0.577 | 90.4 | 87.8 | 15 | 88.5 | 32.2 | 85.1 |
| 4B | median | 0.785 | 86.6 | 81.4 | 19 | 92.2 | 40.2 | 88.9 |
| 4B | pooled | 0.336 | 94.1 | 92.9 | 13 | 84.5 | 26.8 | 81.0 |
| 4B | **macro** | 0.288 | 95.6 | 94.0 | 12 | 83.4 | 25.7 | 79.9 |
| 9B | mean | 0.553 | 91.0 | 87.4 | 17 | 89.6 | 32.4 | 86.1 |
| 9B | median | 0.686 | 88.8 | 84.2 | 20 | 91.3 | 35.9 | 87.9 |
| 9B | pooled | 0.308 | 94.4 | 92.7 | 13 | 85.2 | 26.5 | 81.8 |
| 9B | **macro** | 0.222 | 95.1 | 94.9 | 12 | 83.0 | 24.2 | 79.5 |

("Test < 95%" for the 0.8B: reviews whose seed-mean sensitivity is below 95%; mean of per-seed counts: 12.3 macro, 13
pooled.) Content level, macro rule: 98.0 / 98.8 / 99.1 (pooled 97.7 / 98.8 / 99.0).

**Adopted: macro** (paper/NOTES.md 2026-12-09). Everything that used the pooled rule was redone from cached scores:
- BM25 fixed share: top 82.1% (val macro recall 95.1%); test abs sens 95.7, spec 18.4, prec 6.3, removed 17.8; content
  97.4 / 18.1 / 3.5.
- Error analysis (9B at 0.2225): 120 lost abstract-level includes (was 161), 17 content-level (was 24), 45 on the
  excluded lists (was 60), CD012069 38 (was 56), 21 of 31 reviews lose at most one, 13 without abstract.
- Search without a Boolean query (20 reviews; dense thresholds 0.8B 0.238 / 0.212 / 0.250, 9B 0.196): sensitivity abs
  Boolean / dense 0.8B 93.1 / 92.8, 9B 93.8 / 93.2; records read 0.8B 1,592 per review (31,847), 9B 1,125 (22,499),
  24% and 46% fewer than the Boolean searches; 1,089 and 1,098 relevant records selected (vs 937, +16%).
- Score distributions (appendix): untrained models remove 47-63%, fine-tuned 76-80% at 94-95% sensitivity.

**Meaning:** the macro rule targets the number we report and reaches 95% on val by construction; on test it lands at
94.0-94.9% (1-2 points closer than pooled) at the cost of 1-2 points of specificity and precision. Averaging the
per-review thresholds is intuitive but sets the threshold too high (sensitivity is capped at 100% above it but can fall
far below it). 12 of 31 test reviews still lose more than 5% of their includes: the spread between reviews (Figure
fig:threshold95), not the rule, limits a fixed threshold.

## 68. CLEF TAR 2019 Subtask 1 test labels: what they contain; paired tests on them (2026-12-11)

**Why.** Entry 64 scored the frozen dense-search rankings on the "official Task 1 qrels" and left open why these hold
more includes than the Task 2 labels (1,315 vs 937). The paper needs this before Subtask 1 numbers go in (user,
2026-12-11: Section "Screening beyond the Boolean query").

**Data.** The official repository github.com/CLEF-TAR/tar does contain `2019-TAR/Task1` (entry 64 said it lacks it;
only our local clone `data/raw/clef_tar_repo` has no Task 1 folder). The two test label files of the intervention
reviews were added by the organisers on 2019-05-14 (commit 3752cce5, "test data added") and are byte-identical to the
copies in the Lagopoulos fork used in entry 64. Downloaded (65 KB) to `data/raw/clef_tar_2019_task1_official/`
(commit in `SOURCE`). The fork changed other things after forking (3 test topics removed from `topics/`, 2020 labels
added), but not these two files.

**Run** ([scripts/subtask1_labels.py](scripts/subtask1_labels.py); outputs `results/dense_search/subtask1_labels.md`,
`subtask1_labels_per_review.csv`, `subtask1_tests.csv`): no model run. Label files compared per review; paired tests
from `results/dense_search/lagopoulos_per_review.csv` (entry 64; frozen score files of entry 50, test scored once).

**Result 1, the labels (20 intervention test reviews, totals):**

| | Abstract level | Content level |
|---|---|---|
| Subtask 1 includes (file holds positives only) | 1,315 | 658 (18 reviews) |
| Task 2 includes (records of the Boolean search) | 937 | 510 |
| Task 2 includes that are Subtask 1 includes | 937 | 510 |
| Further Subtask 1 includes | 378 | 148 |
| of these, records of the Boolean search | 0 | 0 |
| of these, among our 50,000 dense candidates | 294 | 111 |
| Our reference-list matches among the dense candidates (entry 43) | 294 | 106 (included studies) |
| of these, further Subtask 1 includes | 267 | 100 |
| Further Subtask 1 includes among the candidates that we did not match | 27 | 11 |

So the Subtask 1 labels are the Task 2 includes plus includes that the Boolean search did not retrieve, which fits the
overview's Section 2.3 (abstract level = included and excluded references, content level = included references). Our
own matching and the official labels agree on 267 records; each side has 27 the other lacks (ours also uses title
matches and the sections awaiting assessment and ongoing; theirs has PMIDs we did not match; not broken down further).
The equal totals (294) are a coincidence. 84 of the 378 are not among the 50,000 candidates (outside the review's
date range, not in the 2026 baseline, or ranked lower; not broken down).

**Result 2, PicoJev order against MedCPT order of the same 50,000 candidates** (all 20 reviews, Subtask 1 labels,
macro over reviews in %, 0.8B = mean of 3 seeds, 9B one seed; difference with 95% bootstrap CI over reviews, 10,000
resamples; paired randomization test, Holm over the 16 tests):

| Labels | Metric | MedCPT | 0.8B | diff [CI] | 9B | diff [CI] |
|---|---|---|---|---|---|---|
| abs (20) | R@100 | 39.0 | 58.3 | +19.3 [13.6, 24.8] | 62.1 | +23.1 [17.3, 29.1] |
| | R@1000 | 66.7 | 81.0 | +14.3 [9.2, 19.5] | 84.9 | +18.2 [13.2, 23.3] |
| | R@5000 | 84.5 | 90.4 | +5.8 [2.7, 9.3] | 91.4 | +6.8 [3.4, 10.6] |
| | MAP | 17.5 | 42.4 | +24.9 [17.3, 32.2] | 50.9 | +33.4 [26.8, 40.0] |
| content (18) | R@100 | 55.2 | 78.1 | +22.9 [15.1, 30.9] | 85.9 | +30.7 [21.2, 40.5] |
| | R@1000 | 81.2 | 90.8 | +9.6 [4.1, 16.3] | 93.6 | +12.4 [5.8, 20.0] |
| | R@5000 | 92.4 | 95.7 | +3.2 [0.3, 6.8] | 96.4 | +3.9 [0.9, 7.5] |
| | MAP | 15.9 | 50.6 | +34.8 [24.3, 45.9] | 64.1 | +48.3 [37.9, 58.8] |

Significant after Holm (p < 0.05): everything except content-level R@5000 (p = 0.07 for the 0.8B, 0.06 for the 9B).
Every include counts in the denominator, also the 84 / 37 that are not among the candidates (R@50,000 = 93.2 abs,
97.0 content).

**Meaning.** (1) The caveat of entry 64 is resolved: the official Subtask 1 labels are usable as they are, and they
are the right labels for a search without a Boolean query because they also count includes outside the Boolean
search. (2) They confirm 91% of our own reference-list matches (267 of 294). (3) The decision model, not only the
retrieval, does the work: the same candidates in PicoJev order hold 19 to 23 points more of the includes in the first
100 records than in MedCPT order. In the paper: Table tab:subtask1 and the paragraphs "Labels" and "Ranking the
candidates" of the new Section 6 (latex/sections/search.tex). Limits: both label sources hold only studies the review
found; MedCPT order is the only baseline in this setting; 9B one seed.

## 69. Abstract-only includes: why zero-shot systems look better at the content level (2026-12-11)

**What** (user TODO in the Discussion: explain why the content level is easier for off-the-shelf models like Jev).
[scripts/label_level_split.py](scripts/label_level_split.py) on the cached test scores of the frozen systems (31 CLEF
TAR 2019 test reviews; nothing re-scored, nothing chosen from it; post hoc). The abstract-level includes are split into
content-level includes (included after full text) and abstract-only includes (kept at screening, excluded on the full
text). Per review and system: AUROC of each kind against the abstract-level excludes, and of content-level against
abstract-only includes. Macro over the 27 reviews with both kinds (805 content-level and 788 abstract-only includes;
3 reviews have no content-level include, CD012080 has no abstract-only include). 0.8B: mean of 3 seeds per review.
Difference to Jev with a 95% bootstrap CI over reviews (10,000 resamples), no multiplicity correction.
Outputs: `results/label_level_split/{per_review,summary,diff_vs_jev}.csv`.

**Result** (AUROC in %):

| System | content vs excludes | abstract-only vs excludes | content vs abstract-only |
|---|---|---|---|
| PicoJev-0.8B | 97.0 | 92.2 | 76.9 |
| PicoJev-4B | 97.8 | 93.0 | 81.0 |
| PicoJev-9B | 98.0 | 93.0 | 78.8 |
| base 0.8B | 85.0 | 78.8 | 60.6 |
| base 4B | 95.0 | 87.3 | 76.5 |
| base 9B | 96.8 | 90.4 | 77.4 |
| Jev | 97.0 | 89.7 | 79.2 |
| LGAR | 96.5 | 90.8 | 76.4 |

Difference to Jev [95% CI], reviews better: content vs excludes 0.8B -0.0 [-0.7, 0.6] (12 of 27), 4B +0.8 [0.3, 1.4],
9B +1.0 [0.4, 1.9], base 9B -0.2 [-0.7, 0.4], LGAR -0.5 [-2.0, 0.8]. Abstract-only vs excludes 0.8B +2.5 [0.8, 4.5]
(20 of 27), 4B +3.3 [1.8, 5.0] (25), 9B +3.3 [1.5, 5.3] (21), base 9B +0.7 [-1.0, 2.3], LGAR +1.1 [-1.1, 3.5]. Content
vs abstract-only: no system differs from Jev except base 0.8B (0.8B -2.3 [-7.5, 3.7], 4B +1.8 [-1.6, 5.8]).

**Meaning.** Every system finds the content-level includes more easily than the abstract-only includes. Jev ranks the
content-level includes as well as PicoJev-0.8B; our advantage at the abstract level (MAP +3.5) comes from the
abstract-only includes, which the abstract-level labels count as includes and the CLEF TAR stage trains on. At the
content level these records are excludes, so the advantage does not count there (MAP -3.8, not significant). Base 9B
and LGAR, also used zero-shot, rank the abstract-only includes as Jev does. Not shown: that ranking them high costs
content-level MAP (content vs abstract-only does not differ between Jev and our models). In the paper: Appendix
app:content, paragraph "Abstract-only includes". Limits: post hoc, 27 reviews, uncorrected CIs.

## 70. What a training batch holds: micro-batches and optimizer steps of the reported runs (2026-12-11)

**What** (user: "at least 64 rows per batch (70 on average)" is an unusual description; the implementation is not
common, describe it and give the token limit). [scripts/batch_plan_stats.py](scripts/batch_plan_stats.py) rebuilds
the batch plan of a finished run from its `args.json` with OneJev's own `plan_epoch` and `plan_steps` (tokenizer only,
no model, no GPU, nothing trained or scored). Runs: `0.8B_cochrane_lr0.0001_seed1` (Cochrane stage, 166,609 rows) and
`0.8B_cochrane_lr0.0001_dta_cont_seed1` (CLEF TAR stage, 14,238 rows). Check: steps, rows per step and tokens per step
equal the runs' `log.jsonl` (2,395 and 203 steps). The 4B and 9B runs (seed 1) have the same step counts in their
logs, so the same plan; seeds 2 and 3 have 2,394 to 2,398 and 205 steps. Outputs: `results/batch_plan/<run>.txt`.

**How the code batches** (OneJev commit `9bacd38`, `common.length_bucket_batches`, `sft.plan_steps`; settings
`--batch-tokens 16384 --max-rows 64 --accum-rows 64`): rows are sorted by length and cut into micro-batches so that
rows × longest row ≤ 16,384 tokens (and rows ≤ 64); the micro-batches are shuffled; one micro-batch is one forward
and backward pass; a step accumulates micro-batches until it holds at least 64 rows.

**Result** (min / median / mean / max):

| | Cochrane stage | CLEF TAR stage |
|---|---|---|
| Micro-batches | 15,743 | 1,313 |
| Rows per micro-batch | 1 / 10 / 10.6 / 39 | 3 / 12 / 10.8 / 26 |
| Longest row of a micro-batch (tokens) | 412 / 1,542 / 1,699 / 8,049 | 630 / 1,353 / 1,714 / 4,064 |
| Padded tokens per micro-batch | 8,049 / 15,620 / 15,508 / 16,384 | 12,192 / 15,640 / 15,559 / 16,384 |
| Padding share of the tokens | 0.0% | 0.1% |
| Optimizer steps | 2,395 | 203 |
| Micro-batches per step | 4 / 7 / 6.6 / 10 | 4 / 6 / 6.5 / 9 |
| Rows per step | 61 / 69 / 69.6 / 95 | 61 / 70 / 70.1 / 84 |
| Tokens per step | 62,631 / 105,363 / 101,930 / 155,162 | 63,442 / 95,089 / 100,571 / 138,408 |

The 64-row cap per micro-batch is never reached. The step with 61 rows is the last step of each stage, which takes
the rows that are left; every other step holds at least 64. 3 Cochrane rows are over 8,192 tokens and left out.

**Meaning.** The fixed quantity is the token limit of a forward pass (16,384), not a number of rows; the effective
batch of an optimizer step is at least 64 rows, about 70 rows and 100,000 tokens on average, and varies between steps
(62,000 to 155,000 tokens). In the paper: Experimental Setup gives the token limit and the accumulation rule
(one sentence). A paragraph "Batching" for Appendix app:training with the procedure and the averages was written and
dropped the same day (user: main text only).


## 71. Main-table models vs the published per-review results of Akinseloyin et al. (2024), 31 test reviews (2026-12-11)

**What.** Entry 56 compared their full system (GPT QA Soft Composite ReRank, Appendix C of their supplement,
`data/raw/akinseloyin2024qa/appendix_c.csv`) with our fine-tuned models asked their questions. This entry does the
same for the models of Table tab:main (all criteria in one question), because the paper now argues the missing rerun
of their system with these per-review results (user, 2026-12-11). [scripts/akinseloyin_ablation.py](scripts/akinseloyin_ablation.py)
→ `results/akinseloyin_ablation/vs_published_single.csv`: ours minus theirs per review, abstract level, 95% bootstrap
CI over the 31 reviews, paired randomization test, Holm over 3 sizes × 2 metrics. Frozen models, cached scores, no
new scoring; their numbers are copied from their supplement, not rerun.

**Result (abstract level, ours − theirs [95% CI], reviews where ours is better; every Holm p = .0001).**

| Fine-tuned | MAP (theirs 39.6) | WSS@95% (theirs 58.5) |
|---|---|---|
| 0.8B (3 seeds) | 53.6, +14.0 [9.4, 19.1], 28/31 | 73.2, +14.7 [10.2, 19.4], 29/31 |
| 4B | 58.6, +19.0 [14.7, 23.8], 29/31 | 76.5, +18.0 [13.3, 22.9], 29/31 |
| 9B | 60.7, +21.1 [16.3, 26.3], 30/31 | 76.6, +18.1 [13.1, 23.3], 29/31 |

**Limits.** Not a same-records comparison: their label level is inferred (entry 56: abstract level, records without
an abstract apparently left out; exact fit in 23/31 reviews), we keep every record. They report no TNR@95% and no
cost, and their LLM is GPT-3.5 (LGAR's rerun with Llama-3.3-70B reports higher numbers for the framework, 45.1 MAP on
the 31 reviews, LGAR Table 2, which we did not use here).

**Meaning.** PicoJev at every size ranks clearly above the published QA system on the same 31 reviews. In the paper:
Results "Comparison with baselines" (the 0.8B numbers, as the reason for not rerunning) and Appendix app:qa (all
three sizes).

## 72. Recall of the dense search against K on the Subtask 1 labels of the validation reviews (2026-12-14)

**Why.** Section 6 of the paper now uses the CLEF TAR 2019 Subtask 1 labels throughout (user, 2026-12-14); the appendix
figure behind K = 50,000 (Figure fig:dense-k) still counted only the includes of the Boolean search.

**Data.** Subtask 1 *training* labels of the intervention reviews (the 20 reviews of our val split; 17 are used),
official repository github.com/CLEF-TAR/tar, commit dbc13d02, `2019-TAR/Task1/Training/Intervention/qrels/`
(`task1.train.abs.2019.qrels`, `task1.train.doc.2019.qrels` = content level; added 2019-04-02). Downloaded (44 KB) to
`data/raw/clef_tar_2019_task1_official/` (SOURCE). Same contents as the Lagopoulos fork (abs byte-identical; doc = the
fork's `content` file, other line order). Positives only. On the 17 val reviews: 784 abstract-level and 480
content-level includes, of which 416 / 269 are the includes of the Boolean searches (the Subtask 1 labels contain all
of them, asserted).

**Run** ([scripts/dense_recall_vs_k_val.py](scripts/dense_recall_vs_k_val.py) -> `results/dense_search/recall_vs_k_val.csv`,
`paper/{,latex/}figures/dense_recall_val.tex`): no model, the frozen dense rankings of entry 30. Macro recall over the
17 val reviews at the top K.

| K | Subtask 1 abs | Subtask 1 content | Boolean includes abs | Boolean includes content |
|---|---|---|---|---|
| 1,000 | 64.3 | 70.1 | 78.1 | 82.3 |
| 10,000 | 83.2 | 85.1 | 94.7 | 97.6 |
| 20,000 | 86.6 | 86.8 | 97.7 | 98.9 |
| 50,000 | 87.7 | 87.7 | 98.7 | 99.2 |
| 100,000 | 88.8 | 88.3 | 98.8 | 99.3 |
| 1,000,000 | 90.1 | 88.3 | 99.5 | 99.3 |

The Boolean columns reproduce the earlier figure exactly.

**Meaning.** Same shape on both label sets: steep up to about 20,000, almost flat from 30,000, so K = 50,000 (chosen on
the Boolean includes) also sits on the plateau of the Subtask 1 curve. About 10% of the Subtask 1 includes are not
reached even at one million candidates (outside the review's date range, not in the 2026 baseline, or ranked lower;
not broken down), against 1.3% of the Boolean includes at K = 50,000. On the test reviews the same holds: 93.2% of the
abstract-level Subtask 1 includes are among the 50,000 candidates (entry 68). Paper: Appendix "Dense search",
paragraph "Number of candidates" (figure and text redone; the text says K was fixed on the Boolean includes).

## 73. Why the Boolean searches missed the Subtask 1 includes among the dense candidates: query replay rerun (2026-12-14)

**Why.** Section 6 and its appendix now use the CLEF TAR 2019 Subtask 1 labels throughout (user, 2026-12-14). Entry 54
explained the dense candidates on the Cochrane reference lists; this reruns the same replay on the Subtask 1 includes.

**Records.** The 294 abstract-level Subtask 1 includes that are among the top 50,000 dense candidates and not in the
review's CLEF Boolean set (entry 68): 18 reviews, 111 of them content-level includes, 267 also on the reference lists.

**Run.** [scripts/boolean_replay.py](scripts/boolean_replay.py) (input switched; method unchanged) and
[scripts/boolean_replay_report.py](scripts/boolean_replay_report.py) (counts by label level instead of reference-list
section; three query lines labelled by hand: CD012164 line 14 intervention, CD012551 line 4 condition; date-limit tags
counted only if no concept block rejects the record, which never happens). New E-utilities requests for the new
universes, all cached in `data/raw/boolean_replay/`. Outputs `results/boolean_replay/{validation,missed,failure_modes,
failure_modes_table}.csv`; the entry-54 outputs moved to `results/boolean_replay/reference_lists/`. Release copy:
`release/labels/subtask1_unretrieved_candidates.tsv` (review, pmid, level) replaces `cochrane_listed_candidates.tsv`.

**Result.** Replay validation identical to entry 54 (98.7% of the CLEF Boolean sets).

| Failure mode | Content-level include | Abstract-level only | Total | Entry 54 (reference lists) |
|---|---|---|---|---|
| Condition or population block | 19 | 60 | 79 | 76 |
| Intervention block | 28 | 17 | 45 | 49 |
| Study design filter | 14 | 57 | 71 | 68 |
| Several blocks | 7 | 9 | 16 | 8 |
| Exclusion filter (NOT) | 0 | 1 | 1 | 1 |
| **Rejected by the query's wording** | 68 | 144 | **212** | 202 |
| Indexed for MEDLINE after the search date | 31 | 18 | **49** | 53 |
| Retrieved by the replay, unexplained | 12 | 21 | **33** | 39 |
| Total | 111 | 183 | 294 | 294 |

Indexed after the search: all 49 entered PubMed before the search end (median 165 days before), completed 19 to 618
days after it (median 163). Status MEDLINE 268, PubMed-not-MEDLINE 24, Publisher 2; 45 without abstract. The
figure example (CD007867, PMID 22307571) is still rejected by the condition block (line 7).

**Meaning.** Same picture as entry 54: about 72% of the includes the Boolean searches did not retrieve fail the query's
wording, 17% were not yet indexed for MEDLINE when the review searched. Paper: appendix "Dense search", paragraph "Why
the Boolean search did not retrieve these includes" (212 / 49 / 33); Table tab:cochrane-lists removed.

## 74. Register rerun for the expert assessment: Section 6 pipeline with PicoJev-0.8B and -9B (2026-12-14)

**What was run.** The register pilot (expert assessment, `search.tex` paragraph "Expert assessment"; pilot list
`results/gepa_pubmed/splink/listed30.csv`) again, with the pipeline of Section 6: HyDE study by Llama-3.3-70B
(Section 6 prompt), MedCPT article encoder, top K = 50,000 of 38,213,667 PubMed records with Entrez date ≤ 2025-01-13;
scored by PicoJev-0.8B seed 1 (named before the run) and PicoJev-9B (`runs/register-picojev.sh`; the 9B lane was
stopped by SIGTERM on the first try and rerun alone, `runs/register-picojev-9b.sh`, 34 min). Kept from the pilot: GEPA
criteria (entry 32), register linking (`registry.jsonl`), selection of the 30 (P ≥ 0.5, not linked, trial words,
highest P first). `scripts/register_picojev.py report`; outputs `results/register_picojev/` (`summary.json`,
`top30_PicoJev-{0.8B,9B}.csv`, `pilot30_in_rerun.csv`). No labels: the experts' judgments are not in the repo.

**Result.**

| | PicoJev-0.8B | PicoJev-9B |
|---|---|---|
| Candidates with P ≥ 0.5 | 6,383 | 6,635 |
| of them linked to the register | 3,163 | 3,254 |
| not linked, with trial words | 1,093 | 925 |
| Register studies among the kept | 2,442 | 2,512 |
| New top 30 that are also in the pilot 30 | 13 | 12 |

- Dense study recall (register studies with a PubMed report, 7,450): 34.6% at 50k, 58.9% at 200k (Opus HyDE ranking
  of the pilot run, `runs/gepa_pubmed/hyde-opus.npz`: 38.4% / 58.3%; the pilot's one-sentence query, which the pilot
  screened: 64.8% / 86.1%. Corrected 2026-12-16, entry 86: the 38.4 / 58.3 were first labelled as the one-sentence
  query).
- Pilot 30 in the new candidates: 23 of 30; all 23 get P ≥ 0.5 from both models and none is linked to the register.
  The other 7 lie at dense ranks 57,085–666,755 (one at 57k, one at 76k, the rest > 170k), i.e. outside K = 50,000.
- New top-30 lists: 0.8B and 9B share 10; union 50, of which 34 records the experts have not judged (0.8B 17, 9B 18).
  P of the 30th record: 0.950 (0.8B), 0.974 (9B). The 0.8B list leans to digital / psychosocial feasibility studies,
  the 9B list to drug and brain-stimulation trials.

**Meaning.** The two pipelines agree on about 40% of the list; the difference comes mainly from the rankers (all 23
pilot records still in the candidates pass P ≥ 0.5), plus 7 pilot records the smaller K no longer reaches. Using the
rerun for the paper's assessment needs the experts to judge the 34 new records (or the 17/18 of the chosen model).

**List for the experts (same day).** The export of the experts' screening page for the pilot 30 is now in
`results/register_picojev/pilot30_decisions.csv` (pasted by the user; title and abstract judgments, all last edited
by one expert, 2026-11-24/25): 14 include, 5 exclude, 11 "dubbio" (undecided; the notes name what the record does
not state, mostly randomization or a schizophrenia-spectrum diagnosis). The second expert has judged nothing.
`scripts/register_to_assess.py` writes one list per expert to `runs/register_picojev/` (not committed, they hold
abstracts; `.csv`, and `.json` in the record format of the experts' page; text and bibliographic data from the local
PubMed baseline): `reviewer1_to_assess` with the 34 records not
judged yet followed by the 6 dubbio records with the note written then, `reviewer2_to_assess` with all 50 records
of the two lists and without the first expert's decisions, and to `results/register_picojev/` `judged_in_new_lists.csv`:

| | PicoJev-0.8B list | PicoJev-9B list | Union |
|---|---|---|---|
| Not judged yet | 17 | 18 | 34 |
| Judged in the pilot: include | 6 | 6 | 8 |
| exclude | 2 | 0 | 2 |
| dubbio | 5 | 6 | 6 |

- Both lists are ordered by the best rank in either model's list. Five of the 50 have no abstract in PubMed (PMIDs
  24495662, 5654138, 17383858, 320885 among the 34, and 39743973, judged include in the pilot; all only in the 9B
  list); the models scored them on the title, and the experts get the title.
- PMID 37066217 (9B list, rank 30) is the medRxiv preprint of PMID 37633159, which the experts judged in the pilot
  (dubbio): one study, two records in the 9B list.
- A count of "records the experts would add" for either list also needs a final decision on its 5 or 6 dubbio
  records. No Splink check was run for the 34 (the pilot 30 had one, NOTES 2026-11-25).
- Paper: `search.tex` "Expert assessment" now describes this rerun (both models, 30 records each, 50 together, two
  experts) instead of the pilot (NOTES 2026-12-14).
- Files that go to the experts (same day, same script): `runs/register_picojev/expert{1,2}_assessment.csv`, the
  same records (join by `pmid`; the PicoJev-0.8B list comes first, rows 1 to 22 of 40 and 1 to 30 of 50, so that an
  expert can judge one model's list only) with empty columns `decision` (include / exclude / unclear, by title
  and abstract), `note` and `decision_after_full_text` (only for unclear records), without the models' ranks and
  scores. The first expert's file first had the 6 dubbio records with his note (`earlier_note`); since 2026-12-16 it
  has only the 34 records he has not judged (rows 1 to 17 the PicoJev-0.8B list), at the user's request. Email draft (one
  email to both): `runs/register_picojev/email_to_experts.txt`. Not sent yet (NOTES 2026-12-14).

## 75. Fine-tuned reranker vs PicoJev on the test reviews: Holm-corrected tests (2026-12-14)

**What was run.** No scoring. [scripts/reranker_ablation.py](scripts/reranker_ablation.py) now writes, for the 31 test
reviews, the tests it already wrote for the 17 val reviews: PicoJev minus the fine-tuned Qwen3-Reranker of its size
group, MAP / WSS@95% / TNR@95% at both label levels, paired randomization test over the reviews (per-review means over
seeds), Holm over the 18 comparisons → `results/reranker_ablation/markers_test.csv`, table rows `rows_test.tex`, and
a column `rec/s test` in `summary.csv` (mean over the 31 test reviews of the per-review speed, seed 1). The val files
(`markers_val.csv`, `rows.tex`), `paired.csv` and `per_review.csv` are byte-identical to before. Scores: the cached
vLLM test scores of entries 46 and 51 (each frozen model scored once on test). Fine-tuned Reranker-0.6B and
PicoJev-0.8B: 3 seeds; 4B, 8B, 9B: one run. Zero-shot Reranker-8B had no score on the 11 non-intervention test reviews
(scoring stopped 2026-12-03), so its test row was empty; filled 2026-12-22 (entry 90).

**Result** (PicoJev − fine-tuned reranker, 31 test reviews, content level 28; reviews where PicoJev is better; Holm p):

| Size group | MAP abs | WSS@95% abs | TNR@95% abs | MAP content | WSS@95% content | TNR@95% content |
|---|---|---|---|---|---|---|
| 0.6B / 0.8B | +4.1 (22/31, **.046**) | +1.6 (24/31, 1.0) | +1.6 (24/31, 1.0) | +3.9 (21/28, .85) | +1.5 (18/28, .85) | +1.5 (18/28, .85) |
| 4B | +2.0 (26/31, **.046**) | +1.3 (22/31, 1.0) | +1.4 (22/31, 1.0) | +2.5 (19/28, 1.0) | +0.5 (17/28, 1.0) | +0.4 (17/28, 1.0) |
| 8B / 9B | +3.2 (21/31, .85) | +0.9 (19/31, 1.0) | +0.8 (19/31, 1.0) | +3.0 (20/28, .12) | +0.3 (13/28, 1.0) | +0.3 (13/28, 1.0) |

- The two significant tests are close to the limit: unadjusted p .0027 and .0026 (100,000 sign flips); with 20 million
  flips .00275 and .00250, Holm .047 and .045.
- Not a review-type effect: on the 20 intervention test reviews (the type of the val reviews) the abstract-level MAP
  differences are +3.7 / +2.6 / +3.4, on the other 11 +4.8 / +1.0 / +2.7.
- Fine-tuning gain of the reranker on test, MAP abs: 0.6B 28.0 → 49.6, 4B 43.5 → 56.6.
- Speed on the test reviews: reranker 423 / 76 / 40 rec/s vs PicoJev 290 / 57 / 32 (1.5× / 1.3× / 1.3×).
- Val for comparison (entry 51, `markers_val.csv`): abstract MAP 0.0 / −0.1 / +1.0, smallest Holm p .58.

**Meaning.** On test the reranker trained with our recipe is close to PicoJev but not equal to it: a small MAP lead for
PicoJev at every size, significant at the two smaller sizes, and the same work saved at 95% recall. The families start
from different base models (Qwen3 vs OneJev on Qwen3.5), so the lead cannot be credited to the output format. Paper
(draft, not yet confirmed by the user): Appendix app:reranker "Binary screening" and Table tab:reranker on test
instead of val, the reranker sentences in Results ("Effect of fine-tuning") and Discussion reworded from "ties" to
"comes within 2 to 4 MAP points"; the three-statement comparison stays on val.

## 76. Per-criterion questions (app:qa): one Holm correction over the 30 tests of the section (2026-12-14)

**What was run.** No scoring. The user's TODO in the appendix ("many different holm corrections here maybe we can
simplify it"): the subsection used three Holm families (18, 6, 6). [scripts/akinseloyin_ablation.py](scripts/akinseloyin_ablation.py)
now also corrects the 30 tests together and writes the result as column `p Holm 30` in
`results/akinseloyin_ablation/{markers,vs_published,vs_published_single}.csv`. Every other column and file is unchanged
(checked against a copy from before the rerun). Same paired randomization tests over the 31 test reviews (content
level 28) as entries 60 and 71.

**Result.** No test changes sides at p < 0.05.

| Tests | Holm within its family | Holm over 30 |
|---|---|---|
| Fine-tuned vs base, their questions: the 15 significant ones | .0002 to .006 | .0003 to .0135 |
| Fine-tuned vs base, 4B content level: MAP / WSS@95% / TNR@95% | .17 / .099 / .099 | .69 / .26 / .28 |
| Their questions vs published system: 9B WSS@95% | .0025 | .0050 |
| Their questions vs published system: 9B MAP, 4B WSS@95%, the other four | .17, .55, 1.0 | .26, .69, 1.0 |
| Single question (Table tab:main) vs published system, all six | .0001 | .0003 |

**Meaning.** The larger family is the stricter one, and it lets the appendix state the test once ("the 30 tests are
corrected together"). The paper text of app:qa is changed accordingly; the confidence intervals quoted in the Results
are not affected.

## 77. One rule for the Holm corrections; ROC-AUC family with BM25; PicoJev vs base with the randomization test (2026-12-14)

**What was run.** No scoring; cached per-review scores of the 31 test reviews (content level 28). The user asked for one
consistent rule that the paper states once. Rule: a Holm family is all tests of one table (Table tab:main: of one
column) or, without a table, of one comparison in the text. Two families did not fit it:

- ROC-AUC table (entry 48): tested PicoJev against Jev and LGAR only (12 tests), but the table also shows BM25.
  [scripts/roc_test.py](scripts/roc_test.py) now tests against all three (3 sizes × 3 baselines × 2 levels = 18).
- PicoJev vs base model (Results, "significantly on every metric at both label levels"): `results/test_all/paired.csv`
  used the bootstrap p of `metrics.paired`, not the paired randomization test the paper names.
  [scripts/test_all_report.py](scripts/test_all_report.py) now writes the randomization p in `paired.csv` (column `p`,
  Holm per family as before); differences, intervals and `markers.csv` are unchanged (checked against copies).

**Result.**

- ROC-AUC, Holm over 18 (`results/roc/paired.csv`): every p_Holm against Jev and LGAR is the same as over 12 (4B
  abstract .0002 / .021, content .032 / .14; 9B abstract .0004 / .0002, content .021 / .013; 0.8B smallest .14); all
  three sizes vs BM25 +15.9 to +19.9, p_Holm .0002. Same markers; the figure file is unchanged.
- PicoJev vs base, family "trained" (18 tests): every randomization p ≤ .00003, every p_Holm .0002 (bootstrap: .0036).
- The other two families of `paired.csv` are not cited as tests in the paper (it takes only their intervals). With
  the randomization p, family "size" stays significant throughout (p_Holm ≤ .0064); in family "API" (36, vs Jev and
  LGAR) six tests are no longer below .05 (e.g. 0.8B vs Jev abstract TNR@95% .054), which agrees with `markers.csv`
  (90 per column), the source of the table markers.

**Meaning.** No claim of the paper changes. The test and the correction are now described only in Setup "Metrics";
captions and appendix text say "significant" without repeating them (the opening sentence of app:qa from entry 76 is
removed again). Family sizes are listed in a comment in `paper/latex/sections/evaluation.tex`. The dense-search table
keeps its family of 16 although the content-level rows left the table (over its 8 abstract-level tests alone the
largest p_Holm is .002).

## 78. SYNERGY+ test vs the published ASReview simulations: MAP column (2026-12-14)

**What was run.** No scoring. The user asked for a MAP column in Table tab:synergy (entry 58: WSS@95 only). Conventions
fixed before the values were computed, and the column is reported whichever way it came out:
[scripts/synergyplus_asreview_compare.py](scripts/synergyplus_asreview_compare.py) now also computes the average
precision of each reading order with `metrics.ranked_metrics`. Theirs: the published screening order of each run with
the two start records first (include, then exclude), as for the standard WSS@95 of entry 58; the records after the last
include are all excludes and do not change AP; per review the median over their 10 seeds; "best of three" is the
per-review best MAP of their three representations (chosen per metric, an oracle no single system of theirs makes).
Ours: cached vLLM scores of entry 57 restricted to the same records, 0.8B mean of 3 seeds. Data: 23 SYNERGY+ test
reviews, 33,001 records, 597 includes (at least 3 per review, median 16), post-full-text (content-level) labels. One
factor changed against entry 58: the metric. The three output files of entry 58 are byte-identical after the rerun.

**Result (MAP, mean over the 23 reviews; median in brackets).**

| System | MAP | MAP, start records removed (sensitivity) |
|---|---|---|
| untrained 0.8B / 4B / 9B | 11.7 (7.5) / 39.0 (37.0) / 42.5 (40.2) | – |
| fine-tuned 0.8B (3 seeds) | 37.3 (34.4) | – |
| fine-tuned 4B | 50.7 (48.8) | – |
| fine-tuned 9B | 51.3 (52.5) | – |
| ASReview ELAS-u4 (TF-IDF) | 36.1 (33.5) | 30.5 (23.3) |
| ASReview ELAS-h3 (mxbai) | 39.1 (38.5) | 34.5 (33.8) |
| ASReview ELAS-l2 (e5) | 35.6 (34.3) | 30.0 (27.1) |
| ASReview best of three | 40.7 (38.5) | 36.6 (34.6) |

Fine-tuned − best of three, paired over the 23 reviews [95% bootstrap CI], reviews better, randomization p, Holm over
the 6 tests of the table (3 sizes × MAP, WSS@95; rule of entry 77):

| Metric | Size | Difference | Better | p | p Holm 6 |
|---|---|---|---|---|---|
| MAP | 0.8B | −3.4 [−10.4, +3.1] | 12/23 | .35 | .70 |
| MAP | 4B | +10.0 [+3.2, +16.0] | 16/23 | .0086 | .043 |
| MAP | 9B | +10.6 [+4.6, +16.1] | 17/23 | .0027 | .016 |
| WSS@95 | 0.8B | −10.1 [−17.5, −3.1] | 8/23 | .0105 | .043 (was .032 over 3) |
| WSS@95 | 4B | −1.2 [−8.5, +5.8] | 14/23 | .76 | .76 |
| WSS@95 | 9B | +3.9 [−0.7, +9.1] | 15/23 | .14 | .41 (was .28 over 3) |

Output: `results/synergy_test/asreview_map_per_review.csv`, `asreview_table_tests.csv`.

**Meaning.** In MAP the fine-tuned 4B and 9B are significantly above the per-review best of the three active-learning
configurations, the 0.8B is on par with it. The WSS@95 conclusions of entry 58 hold under the larger Holm family (only
the 0.8B gap is significant). Caveats for the paper: MAP weights the top of the order, where active learning has seen
only its two start labels, so the metric suits a zero-shot ranker better than WSS@95 does; counting the start include
as found at rank 1 favours their runs (4 to 6 points against removing the start records), and with few includes per
review this convention matters more for MAP than it did for WSS@95 (≤ 0.4 there). CLEF TAR 2019 scored its
active-learning submissions by average precision too (paper/evidence/kanoulas2019clef.md).

## 79. Per-review threshold at the abstract and at the content level (2026-12-14)

**What** (user: compare the spread of the scores at 95% recall between the two label levels; is the content level
easier there too?). [scripts/threshold_levels.py](scripts/threshold_levels.py) on the cached val and test scores of the
frozen continued-adapter models and on `results/test_all/threshold95_per_review.csv` (entry 66); nothing re-scored,
nothing chosen from it, post hoc. Reviews with a content-level include only (16 val, 28 test), the same reviews at both
levels. 0.8B: mean of 3 seeds.

**Result 1, spread over reviews of the score at which a review reaches 95% recall** (probability scale; logit SD in
the last columns):

| | Abs median | Abs IQR | Abs SD | Content median | Content IQR | Content SD | Content range | Logit SD abs / content |
|---|---|---|---|---|---|---|---|---|
| val 0.8B | 0.62 | 0.54 | 0.31 | 0.86 | 0.26 | 0.22 | 0.26-0.98 | 1.90 / 1.30 |
| val 4B | 0.79 | 0.63 | 0.35 | 0.92 | 0.12 | 0.14 | 0.39-0.97 | 2.10 / 1.04 |
| val 9B | 0.71 | 0.70 | 0.35 | 0.94 | 0.11 | 0.17 | 0.31-0.98 | 2.02 / 1.19 |
| test 0.8B | 0.29 | 0.57 | 0.30 | 0.84 | 0.23 | 0.26 | 0.01-0.98 | 1.67 / 1.80 |
| test 4B | 0.42 | 0.67 | 0.34 | 0.94 | 0.10 | 0.23 | 0.01-0.99 | 1.97 / 1.89 |
| test 9B | 0.42 | 0.64 | 0.34 | 0.92 | 0.12 | 0.25 | 0.02-0.99 | 2.13 / 1.90 |

The content-level score is the higher one in 25 of 28 test reviews (12 to 14 of 16 val).

**Result 2, one threshold fitted on val at each level (macro rule), applied at the same level** (sensitivity per review,
macro; SD over reviews):

| | Level | Threshold | Test sens | SD | Min | Test reviews < 95% | Removed |
|---|---|---|---|---|---|---|---|
| 0.8B | abs | 0.252 | 94.2 | 7.8 | 68.7 | 12.3/31 | 76.1 |
| 0.8B | content | 0.257 | 98.0 | 6.7 | 66.7 | 2.3/28 | 75.1 |
| 4B | abs | 0.288 | 94.0 | 8.5 | 65.4 | 12/31 | 79.9 |
| 4B | content | 0.847 | 94.9 | 10.7 | 56.8 | 5/28 | 89.8 |
| 9B | abs | 0.222 | 94.9 | 6.9 | 77.9 | 12/31 | 79.5 |
| 9B | content | 0.865 | 94.1 | 11.6 | 59.2 | 7/28 | 90.8 |

The content-level threshold of the 0.8B is set by one val review: at 0.3 its val sensitivity is 93.4%, and one include
at 0.23 to 0.27 lifts it to 99.7% (1 of 16 reviews is 6 points of the macro), so the rule lands at the abstract-level
value.

**Result 3.** Spearman of the abstract-level score at 95% recall with the review's share of abstract-only includes:
test -0.07 / -0.04 / -0.02 (0.8B / 4B / 9B; bootstrap CIs about [-0.4, +0.3]), val -0.43 / -0.35 / -0.41 (CIs include
0). With the share of includes among the records: -0.34 to -0.46 on test.

**Meaning.** The content-level includes score high in most reviews (entry 69 from another side), so a content-level
threshold can sit near 0.85 and remove about 90% of the records instead of 80%. It is not clearly less
review-dependent: the middle of the distribution is much tighter, but a few reviews have a content-level include near
0, and the SD on the logit scale is the same on test. Fewer reviews miss the target, but those that do miss it by more.
The two levels are also not comparable review by review: the test reviews have a median of 43 abstract-level and 11
content-level includes, and 15 of 28 have fewer than 20 content-level includes, where the score at 95% recall is the
lowest include and one lost include means at most 95% (12 of 31 at the abstract level). The share of abstract-only
includes does not explain which reviews need a low abstract-level threshold. Not for the paper (the appendix on the
fixed threshold was removed 2026-12-14); the Discussion sentence on the range of the 9B (0.02 to 0.96) stands.

## 80. Leakage check for Section 6 (dense candidates, Subtask 1 labels) and app:synergy (2026-12-14)

**Why** (user: "Possible leakage in §6 and Appendix G. The leakage filter covers records in the validation and test
Boolean sets. It is unclear whether the 378 Subtask 1 includes outside those sets, or SYNERGY+ records, were also
removed from the Cochrane training data."). They were not. The guard of the final training data
(`release/screener/data.py` `held_out_records`, `build_cochrane_train.py --release-guard`) removes the review ids of
the CLEF TAR 2019 val/test reviews and every paper of their Boolean sets (Task 2 qrels, any label). The dense
candidates outside the Boolean sets and the SYNERGY+ test records were never part of it; the rule "extend the guard to
every new test set" (AGENTS.md) was not applied to them. Entry 57 already counted the SYNERGY+ overlap on the full
split (751 of 115,054) but the paper did not state it, and the ASReview subset and the dense candidates were unchecked.

**Run** ([scripts/leakage_search_synergy.py](scripts/leakage_search_synergy.py) → `results/leakage_search_synergy/`:
`report.md`, per-review CSVs, `search_shared_includes.tsv`): no model run, nothing re-scored. Training records = the
rows the final models were trained on, `data/release/rows/cochrane/train` (stage 1) and `data/release/rows/dta/train`
(stage 2): 180,847 rows, 152,383 PMIDs. Section 6: frozen dense score files of the continued-adapter models (0.8B
seeds 1-3, 9B), 20 intervention test reviews x 50,000 candidates, match by PMID (candidates and training records are
all PubMed records), Subtask 1 test labels. "Without" = every candidate that is a training record (any label, either
stage) removed from all three orders and from the labels; metrics as entry 64/68 (the "all" rows reproduce Table
tab:subtask1). SYNERGY+: the 33,001 records of entry 58, match by PMID or normalized title (meta `leak` of entry 57),
records removed from N, from the includes and from every order, also the published ASReview orders (their start
exclude cannot be identified and stays). One factor: the removal.

**Result 1, dense candidates.** No Boolean-set record of the 20 reviews is a training record (guard holds). Of the
979,944 candidates outside the Boolean searches, 50,708 (5.17%) are training records, 33,139 with a positive label
(stage 1 Cochrane 49,906, stage 2 CLEF TAR 835), always under another review's criteria.

| Subtask 1 includes | abstract level | content level |
|---|---|---|
| all | 1,315 | 658 |
| includes of the Boolean searches that are training records | 0 | 0 |
| outside the Boolean searches | 378 | 148 |
| of these, training records | 65 (51 positive) | 27 (25 positive) |
| outside the Boolean searches and among the candidates | 294 | 111 |
| of these, training records | 56 (44 positive, 12 negative only) | 24 |

All 56 come from stage 1, from 38 training reviews, in 8 test reviews: CD012069 22 of 75, CD006468 13 of 27, CD011768
9 of 24, CD009069 6 of 16, CD007867 1, CD010038 2, CD010558 2, CD010753 1. The 22 of CD012069 (methylphenidate for
ADHD, non-randomised studies) are all records of one training review, CD009885 (methylphenidate for ADHD, the RCT
review; 21 positives, 1 negative): a companion review with the same population and drug. The release guard has no
review-share or title rule (dropped 2026-11-25), and these records are outside the Boolean set, so nothing caught it.

**Result 2, Table tab:subtask1 with and without the training records** (macro over reviews, %):

| Level | Order | R@100 | R@1k | R@5k | MAP |
|---|---|---|---|---|---|
| abs, all | dense / 0.8B / 9B | 39.0 / 58.3 / 62.1 | 66.7 / 81.0 / 84.9 | 84.5 / 90.4 / 91.4 | 17.5 / 42.4 / 50.9 |
| abs, without | dense / 0.8B / 9B | 40.6 / 59.2 / 63.0 | 68.3 / 82.0 / 85.4 | 85.2 / 90.8 / 91.6 | 18.5 / 43.4 / 51.4 |
| content, all | dense / 0.8B / 9B | 55.2 / 78.1 / 85.9 | 81.2 / 90.8 / 93.6 | 92.4 / 95.7 / 96.4 | 15.9 / 50.6 / 64.1 |
| content, without | dense / 0.8B / 9B | 56.8 / 78.2 / 86.3 | 82.1 / 91.2 / 94.1 | 92.9 / 95.9 / 96.3 | 17.3 / 51.4 / 64.5 |

PicoJev minus dense order, abstract level, without the training records: 0.8B R@100 +18.6 [12.5, 24.5] (all: +19.3),
R@1k +13.7, R@5k +5.6, MAP +24.9; 9B R@100 +22.4 [16.4, 28.6] (all: +23.1), R@1k +17.1 (all: +18.2, the largest
change), R@5k +6.3, MAP +32.9. Holm over 16 tests: the same 14 are significant, content-level R@5k is not in either
version. CD012069 alone: MAP 0.8B 26.5 → 25.9, 9B 29.7 → 29.6.

**Result 3, selection at the fixed threshold** (totals over 20 reviews; 0.8B mean of 3 seeds; training records removed
on the dense side, the Boolean searches hold none): 0.8B 31,847 records with 1,084 includes → 30,097 with 1,041; 9B
22,499 with 1,091 → 21,334 with 1,048; Boolean searches 41,996 with 937. So +11% / +12% includes instead of +16%.
Selected among the 294: positives in training 34.3 of 44 (78%) for the 0.8B and 35 of 44 (80%) for the 9B; negatives
only 9.3 and 8 of 12; not training records 198.7 of 238 (83%) and 203 of 238 (85%).

**Result 4, SYNERGY+ on the ASReview records.** 215 of 33,001 records (0.65%) are training records, 115 as positives,
4 are includes of their SYNERGY+ review; 14 reviews, most in Walker_2018 (78). Table tab:synergy without them
(MAP / WSS@95%): OneJev 11.2 / 33.7, 39.1 / 63.6, 43.1 / 69.5; PicoJev 37.2 / 64.5, 51.0 / 73.4, 51.6 / 78.5; ASReview
TF-IDF 35.8 / 65.4, mxbai 38.9 / 72.2, e5 35.3 / 65.5, best of three 40.5 / 74.5. Largest change 0.6 (OneJev-9B MAP),
PicoJev at most 0.3. PicoJev minus best of three, Holm over 6: MAP 0.8B −3.2 (.75), 4B +10.6 (.03), 9B +11.2 (.01);
WSS@95% −10.1 (.04), −1.2 (.76), +4.0 (.41): the same three tests are significant.

**Result 5, expert assessment.** Of the 50,000 register candidates 2,103 are training records (1,361 positive); of
the records with P ≥ 0.5, 716 of 6,383 (0.8B) and 730 of 6,635 (9B). Of the 50 records for the experts, 2: PMID
19670055 (positive of CD012236; in both lists, rank 24 for the 0.8B and 7 for the 9B) and PMID 10435771 (negative of
CD009582; 9B list, rank 15). `register_list_trained.csv`.

**Meaning.** The paper's sentence "we remove ... every record that matches a record of any validation or test review"
was true only for the Boolean sets, so the reader could not tell. About 5% of the dense candidates outside them, and a
fifth of the includes there, were seen in training, but under another review's criteria; one test review (CD012069) has
a companion review in the training data. The numbers of Section 6 do not depend on these records: without them the
table is slightly higher in every order, the gains over the dense order are within 1.1 points, and the models do not
select trained-on includes more often than unseen ones. Only the "16% more includes" becomes 11 to 12% if the trained-on
records are not counted. SYNERGY+ is not affected in any conclusion. Limits: PMID match only for the dense candidates
(a duplicate PubMed record of a training paper under another PMID would be missed); removal is a sensitivity analysis
on frozen models, not a retraining with an extended guard; the val reviews are not affected (K is chosen with the
dense search alone, the threshold on Boolean-set scores). In the paper: Methods "No leakage" names the Boolean
searches; Section 6 has one sentence; app:dense-k has the paragraph "Training records among the candidates";
app:synergy has one sentence.

## 81. Equal reading budget: Boolean, dense and union pools ranked by PicoJev, 20 intervention test reviews (2026-12-15)

**Why** (AI review of 2026-12-14, paperreview.ai: "Comparing a thresholded dense-plus-reranking pipeline with an
unprioritized Boolean pool does not show how much of the improvement comes from expanding the search versus ranking
more effectively"; user: "run the equal budget comparison of the pools"). Section 6 compares the dense candidates after
PicoJev's selection with the whole Boolean search, which is not ranked there.

**Run** ([scripts/equal_budget_pools.py](scripts/equal_budget_pools.py) → `results/equal_budget_pools/`: `report.md`,
`per_review.csv`, `summary.csv`, `tests.csv`, `pool_sizes.csv`, `score_agreement.csv`): no model run, nothing
re-scored, post hoc on the frozen score files of the continued-adapter models (0.8B seeds 1-3, 9B); nothing was chosen
from it. Three pools per review, each ranked by the same model's p (ties by PMID): **Boolean** (the records of the
review's Boolean search, `vllm/test_scores.jsonl`), **dense** (top 50,000 of the dense search, `vllm_dense`), **union**
(both, one row per PMID; a record in both takes the score of the dense file). The two files agree on the 20,056 shared
records: mean absolute difference of p 0.001, Spearman per review at least 0.998. A reviewer reads n records from the
top of a pool; n is a share of the size of the review's Boolean search (median 1,268 records, 61 to 9,160), so 100% is
the workload of screening the whole Boolean search. Recall against all Subtask 1 test includes of the review (1,315
abstract level, 658 content level), the same denominator in every pool; an unjudged record counts as an exclude. One
factor: the pool. 0.8B: mean of 3 seeds per review. Tests as entry 68 (bootstrap CI over reviews, two-sided
randomization test, Holm over the 18 tests of a table: 2 models x 3 pairs x budgets 25 / 50 / 100%).

| Pool | Records | Abstract-level includes | Content-level includes |
|---|---|---|---|
| Boolean | 41,996 | 937 | 510 |
| Dense | 1,000,000 | 1,213 | 617 |
| Union | 1,021,940 | 1,231 | 621 |

**Result 1, recall after reading n records, abstract level** (macro over the 20 reviews, %):

| Model | Pool | 10% | 25% | 50% | 100% | 200% | Includes found at 100% (total) |
|---|---|---|---|---|---|---|---|
| 0.8B | Boolean | 54.4 | 64.1 | 69.0 | 70.0 | 70.0 | 937 |
| 0.8B | Dense | 58.3 | 70.9 | 77.7 | 82.8 | 86.4 | 1,091 |
| 0.8B | Union | 58.3 | 70.9 | 77.8 | 83.2 | 87.1 | 1,094 |
| 9B | Boolean | 56.2 | 65.0 | 69.3 | 70.0 | 70.0 | 937 |
| 9B | Dense | 64.2 | 73.3 | 80.0 | 85.2 | 88.0 | 1,096 |
| 9B | Union | 64.3 | 73.4 | 80.1 | 85.5 | 88.3 | 1,103 |

Content level (18 reviews) at 10 / 25 / 50 / 100%: 0.8B Boolean 73.5 / 79.3 / 81.8 / 82.5, dense 79.4 / 87.3 / 90.7 /
93.3; 9B Boolean 77.1 / 80.2 / 82.0 / 82.5, dense 87.5 / 91.2 / 93.5 / 94.7; union within 0.1 of dense.

**Result 2, paired differences, abstract level:**

| Budget | 0.8B dense − Boolean | 9B dense − Boolean |
|---|---|---|
| 25% | +6.8 [−0.8, 14.3], Holm p 0.76 (better on 12 reviews, worse on 6) | +8.3 [0.0, 16.2], p 0.68 (11 / 6) |
| 50% | +8.7 [0.6, 16.4], p 0.59 (10 / 8) | +10.7 [2.4, 18.5], p 0.31 (12 / 6) |
| 100% | +12.8 [5.3, 20.1], p 0.07 (14 / 4) | +15.2 [8.0, 22.3], p 0.019 (14 / 3) |

Union − dense: at most +0.4 points at any budget, never significant. Union − Boolean: as dense − Boolean (100%: +13.2,
p 0.051, and +15.6, p 0.017). Content level, dense − Boolean at 100%: 0.8B +10.8 [3.1, 18.1], p 0.17; 9B +12.1 [5.4,
19.1], p 0.053.

**Result 3, per review** (9B, 100% budget): the dense pool is worse in three reviews, all with a small Boolean search,
where 100% is few records: CD012551 −14.0 (591 records), CD012164 −10.0 (61), CD011977 −4.6 (195); equal in three; better in 14,
by up to 39 points, most where the Boolean search holds few of the Subtask 1 includes (CD010239 12 of 23, CD004414 16
of 32, CD007867 17 of 31).

**Result 4, without the training records of the final models** (entry 80; removed from the pools and the labels):
Boolean 72.1 at 100%, dense 83.6 (0.8B) and 85.7 (9B); dense − Boolean +11.5 [4.2, 18.7], p 0.13, and +13.5 [6.4,
20.7], p 0.039.

**Result 5, records to read until a pool has given as many includes as 95% of those of the Boolean search** (median
share of the Boolean workload): 0.8B Boolean 18.1%, dense 19.7%, union 19.9%; 9B Boolean 13.9%, dense 5.5%, union 5.5%.

**Meaning.**
- **The gain is the wider search, not only the ranking.** With the same model and the same number of records read, the
  dense pool gives more includes than the ranked Boolean pool at every budget. The ranked Boolean pool cannot pass
  70.0%, the share of the Subtask 1 includes its search retrieved; at the workload of the whole Boolean search the
  dense pool gives 82.8% (0.8B) and 85.2% (9B).
- **The larger pool does not cost at the top.** The dense pool is 24 times as large, yet at 10% of the Boolean
  workload it is already ahead (58.3 against 54.4, 64.2 against 56.2).
- **Only the difference at the full Boolean workload is significant, and only for the 9B** (0.8B: p 0.07). At 25 and
  50% the CIs touch or include zero and three to eight reviews are worse.
- **Adding the Boolean records to the dense pool changes almost nothing** (at most +0.4 points): the dense pool already
  holds 919 of the 937 includes of the Boolean searches.
- Limits: 20 reviews; the Subtask 1 labels hold only studies the reviews found, so recall is over known includes and
  nothing is said about the unjudged records read on the way; the three reviews where the dense pool is worse have
  small Boolean searches.
- In the paper (2026-12-15, user: "add it to the main paper"): three sentences at the end of Section 6, "Records the
  Boolean search did not retrieve" (the 100% budget), and the paragraph "Equal reading budget" with Table tab:budget
  (25 / 50 / 100%) in app:dense-k. It answers the reviewer's question 2 (first half).

## 82. Criteria swap for the frozen PicoJev models, 17 val reviews (2026-12-15)

**Why** (AI review of 2026-12-14: the ablations "do not distinguish learning to apply eligibility criteria from
learning biomedical relevance or shortcuts associated with how positives and proxy negatives were constructed", and
suggests "a criteria-swap test"; user: "run the swap test if helpful for the paper"). Entry 12 did this for an earlier
4B model trained on SYNERGY+; the final models were never tested.

**Run** ([scripts/criteria_swap.py](scripts/criteria_swap.py) `build` / `report`, [runs/criteria-swap.sh](runs/criteria-swap.sh)
→ `runs/final/<run>/vllm_{swap,nocrit}/val_scores.jsonl`, `results/criteria_swap/`). Frozen continued-adapter models
(0.8B seeds 1-3, 4B, 9B), score-only with vLLM as every reported run, **val only** (17 reviews, 27,870 records); nothing
was chosen from it and the test reviews were not touched. One factor: `state.review.criteria`. *Other review* = the
criteria of another val review (the derangement of entry 12: random, seed 0, no review keeps its own;
`results/criteria_swap/swap.json`); *none* = an empty string. Records, question, labels and order unchanged; metrics
against each record's labels for its own review. 37 min on both GPUs (0.8B 1.7 min per variant, 4B 9, 9B 15).
Random order: mean of 200 shuffles. Tests: variant − own per review, bootstrap CI, two-sided randomization test, Holm
over the 12 tests of a label level (3 sizes x 2 variants x MAP, WSS@95%).

| Level | Criteria | 0.8B MAP / WSS@95% | 4B | 9B | Random order |
|---|---|---|---|---|---|
| abs | own | 60.2 / 76.6 | 67.0 / 81.5 | 69.2 / 83.4 | 6.4 / 7.6 |
| abs | other review | 5.4 / 6.6 | 6.7 / 8.4 | 4.8 / 6.1 | |
| abs | none | 9.1 / 23.4 | 12.9 / 26.0 | 11.1 / 35.6 | |
| content | own | 56.0 / 84.0 | 68.8 / 88.0 | 68.2 / 88.3 | 4.6 / 10.9 |
| content | other review | 3.1 / 9.6 | 4.3 / 11.1 | 3.1 / 8.8 | |
| content | none | 6.8 / 29.0 | 13.1 / 28.7 | 7.4 / 38.7 | |

- Other review − own, abstract-level MAP: 0.8B −54.8 [−64.6, −44.0], 4B −60.2 [−68.3, −51.1], 9B −64.3 [−71.8, −56.1],
  worse on 17 of 17 reviews each; WSS@95% −70.0 / −73.1 / −77.2. None − own, MAP: −51.1 / −54.1 / −58.1 (17, 16 and
  17 of 17). All 24 tests (both levels) Holm p 0.0004.
- R@10% with another review's criteria is below random order (2.8 / 5.3 / 3.1 against 10.4).
- Scores: mean P(include) with own criteria 0.18 (0.8B), 0.16 (4B), 0.12 (9B); with another review's criteria 0.002 /
  0.001 / 0.001 (0.004% to 0.05% of the records at P ≥ 0.5; includes 0.001); with none 0.10 to 0.17 (0.8B), 0.53 (4B),
  0.32 (9B). Spearman with the own-criteria scores within a review: other review −0.06 to 0.00 on average (range
  −0.59 to 0.64), none 0.13 to 0.19.

**Meaning.**
- **The final models depend on the criteria at every size.** With another review's criteria the ranking is that of a
  random order and almost every record is rejected, also the includes; 55 to 64 of the 60 to 69 MAP points come from
  the criteria. This rules out that PicoJev ranks by a criteria-independent notion of a relevant medical study.
- **Without criteria a little remains** (WSS@95% 23 to 36 against 8), as in entry 12: a generic signal that pushes some
  records to the end. The level of the scores without criteria is arbitrary (0.10 to 0.53).
- **Not shown** (as in entry 12): that the models apply the finer criteria within a topic (study design, comparator).
  The other review is usually on another topic, so the test separates topics. The pair the reviewer's finer version
  would need (CD012069, non-randomised, and CD009885, randomised, same drug) is no clean test: CD009885 is a training
  review, so its criteria with its includes were seen in training (entry 80).
- Paper (2026-12-15): Discussion, "The selection criteria are enough", one sentence; Appendix app:swap (subsection of
  "Input variants") with Table tab:swap.

## 83. BM25 over all of PubMed as a baseline for the dense search, 20 intervention test reviews (2026-12-16)

**Why.** The dense search of Section 6 (MedCPT with a hypothetical study as query) had no comparison, and the two
studies that searched all of PubMed for the Subtask 1 topics both retrieve lexically (Clipa & Di Nunzio 2020;
Lagopoulos & Tsoumakas 2020, BM25 on title and objectives). User 2026-12-16: add BM25 as a baseline, BM25 only, no
PicoJev on its candidates.

**Method.** `scripts/bm25_pubmed_search.py`, `runs/bm25-pubmed.sh`; CPU only, no model, no API call; fixed before the
run, test scored once.
- Collection: the same 39,994,988 records of the 2026 PubMed baseline as the dense search (PMIDs and Entrez dates
  checked against the embedding files), text = title + abstract, title only if there is no abstract.
- Exact BM25 without an index: one parallel pass stores per record its length and the counts of the query-vocabulary
  terms (3,310 terms: titles, criteria and HyDE texts of the val and test reviews; `runs/bm25_pubmed/tf/`, 4 minutes
  on 48 cores), scoring from these files takes about 4 minutes.
- k1 = 1.5, b = 0.75 and the tokenizer of BM25 in the main table; idf = ln(1 + (N − df + 0.5)/(df + 0.5)) (Lucene),
  not rank_bm25's floor for negative idf, which needs the whole vocabulary. Statistics from the whole baseline (in the
  main table: from each review's Boolean set). A term repeated in the query counts each time.
- Two queries, both declared beforehand: the review title (as in the main table) and the HyDE text (cached
  Llama-3.3-70B title + abstract, the query of the dense search, so only the retriever differs).
- Same date limit, K = 50,000, labels (official Subtask 1 qrels) and metrics as entry 64; every include counts in the
  denominator. The dense rows reproduce entry 64 (asserted). Tests as entry 68: paired randomization test, 95%
  bootstrap CI over reviews, Holm over the 20 tests.
Outputs: `runs/bm25_pubmed/bm25-<query>__<review>.npz`, `results/dense_search/bm25_pubmed.md`,
`bm25_pubmed_per_review.csv`, `bm25_pubmed_tests.csv`.

**Result** (macro over reviews, %; R@50k = share of the includes among the candidates):

| Labels | Order | R@100 | R@1k | R@5k | R@50k | MAP |
|---|---|---|---|---|---|---|
| abstract (20) | BM25, title | 23.0 | 42.5 | 58.0 | 75.4 | 6.2 |
| | BM25, HyDE text | 33.2 | 59.5 | 75.7 | 84.1 | 17.8 |
| | Dense search | 39.0 | 66.7 | 84.5 | 93.2 | 17.5 |
| content (18) | BM25, title | 20.0 | 42.8 | 66.7 | 82.0 | 4.8 |
| | BM25, HyDE text | 42.6 | 72.6 | 84.4 | 90.6 | 19.0 |
| | Dense search | 55.2 | 81.2 | 92.4 | 97.0 | 15.9 |

- BM25 (title) − dense, abstract level: R@50k −17.8 [−27.7, −9.0], R@100 −16.0 [−21.9, −10.4], MAP −11.4; all ten
  differences significant (Holm p ≤ 0.008); ahead in at most 3 of 20 reviews.
- BM25 (HyDE) − dense, abstract level: R@50k −9.1 [−14.4, −4.7] (Holm p 0.001, ahead in 0 of 20), R@5k −8.9 (p 0.008);
  R@100 −5.8 and R@1k −7.2 not significant after Holm (0.14, 0.10); MAP +0.3 [−2.9, 3.5] (p 0.87). Content level:
  R@50k −6.4 (p 0.03), R@100 −12.6 (p 0.03), the rest not significant.
- Overlap: 21.4% (title) and 26.5% (HyDE) of the BM25 candidates are dense candidates. The union of BM25 and dense
  candidates holds 94.3% / 93.6% of the abstract-level includes against 93.2% for the dense candidates alone.

**Meaning.**
- **The dense search is the better first stage**: at the same 50,000 candidates it holds 9 to 18 points more of the
  includes than BM25, on every review with the same query.
- **Both parts of our search contribute**: the generated query lifts BM25 from 75.4 to 84.1, the dense retriever adds
  the step to 93.2.
- **BM25 does not find other includes**: the pools are mostly different records, but adding the BM25 pool raises the
  ceiling by about 1 point at twice the candidates.
- At the top of the list BM25 with the HyDE text is close to the dense order (MAP equal, R@100 not significantly
  lower); the difference is in how many includes the pool holds, which is what bounds the screening model.
- Sanity: Lagopoulos & Tsoumakas report R@5000 = 50.6 for their Elasticsearch retrieval (title + objective, their
  labels, 26 reviews of 4 types); our title BM25 has 58.0 / 66.7 on the intervention reviews.
- Not run: PicoJev on the BM25 candidates (user). Not in the paper yet.

## 84. MedCPT with the review title as query: the dense search without HyDE, 20 intervention test reviews (2026-12-16)

**Why.** Table tab:subtask1 has BM25 with two queries (title, HyDE text) but MedCPT only with the HyDE text, so it does
not show what the hypothetical study contributes to the dense search (user 2026-12-16: run MedCPT with the title).

**Method.** `scripts/dense_search.py search --query title` (GPU 1, about 1 minute), report in
`scripts/bm25_pubmed_search.py report`. No screening model, no API call. The configuration is the `title` query of
entry 30 (defined and run on val on 2026-11-28), applied once to test.
- Query: the review title through the MedCPT Query Encoder (revision `d83a36cc`, max 64 tokens, [CLS]); records: the
  same Article Encoder embeddings of the 39,994,988 records, exact fp16 dot product, same date limit, K = 50,000.
- **Two factors differ from the dense search of the paper**: the query text (title instead of hypothetical study) and
  the encoder (Query instead of Article Encoder). This is how MedCPT is meant to be used with a short query; it is
  not a one-factor comparison (as noted in entry 30).
- Labels, metrics and tests as entry 83. Tests in their own family (Holm over 20: MedCPT title against MedCPT HyDE
  and against BM25 title, 5 measures, 2 label levels), so the BM25 tests of entry 83 are unchanged (file identical).
Outputs: `runs/expansion_dense/title__<review>.npz`, `results/dense_search/bm25_pubmed.md` (new rows and section),
`bm25_pubmed_per_review.csv`, `medcpt_title_tests.csv`.

**Result** (macro over reviews, %; R@50k = share of the includes among the candidates):

| Labels | Order | R@100 | R@1k | R@5k | R@50k | MAP |
|---|---|---|---|---|---|---|
| abstract (20) | BM25, title | 23.0 | 42.5 | 58.0 | 75.4 | 6.2 |
| | BM25, HyDE text | 33.2 | 59.5 | 75.7 | 84.1 | 17.8 |
| | MedCPT, title | 27.1 | 56.8 | 76.1 | 93.6 | 9.4 |
| | MedCPT, HyDE text (dense search) | 39.0 | 66.7 | 84.5 | 93.2 | 17.5 |
| content (18) | BM25, title | 20.0 | 42.8 | 66.7 | 82.0 | 4.8 |
| | BM25, HyDE text | 42.6 | 72.6 | 84.4 | 90.6 | 19.0 |
| | MedCPT, title | 33.7 | 73.9 | 89.8 | 96.6 | 7.3 |
| | MedCPT, HyDE text (dense search) | 55.2 | 81.2 | 92.4 | 97.0 | 15.9 |

- MedCPT title − MedCPT HyDE, abstract level: R@50k +0.4 [−0.8, 1.7] (p 0.57; title ahead in 6 of 20 reviews); R@100
  −11.9 [−19.8, −4.4], R@1k −9.9, R@5k −8.4, MAP −8.1 [−14.2, −2.9]; unadjusted p 0.007 to 0.048, after Holm none
  below 0.05 (R@100 and MAP 0.08). Content level: R@100 −21.4 (Holm p 0.008) and MAP −8.5 (0.045) significant, R@1k
  to R@50k not (R@50k −0.4).
- MedCPT title − BM25 title, abstract level: R@50k +18.2 [9.8, 27.6] (Holm p 0.001), R@5k +18.1 (0.03), MAP +3.2
  (0.02); R@1k +14.4 (0.08) and R@100 +4.0 (1.0) not significant.
- 33.6% of the title candidates are also HyDE candidates; the union of both pools holds 94.7% of the abstract-level
  includes.

**Meaning.**
- **The pool does not need the hypothetical study**: at 50,000 candidates the title query holds as many includes as
  the HyDE query. PicoJev ranks exactly this pool, so its recall bound would be the same with the title.
- **The hypothetical study improves the order of the dense search**: about 8 to 12 points at R@100 to R@5k and twice
  the MAP. On 20 reviews this is not significant at abstract level after correction, so the paper should not claim
  more than a tendency there (content level: R@100 and MAP significant). It matters for a smaller K, not for K = 50,000.
- **Entry 83 needs one correction in wording**: "both parts of our search contribute" holds for the retriever with
  either query (+18 with the title, +9 with the HyDE text), but the generated query adds to the pool only for BM25.
- The two pools share a third of their records and their union gains 1.5 points, so the queries find the same
  includes through different neighbours.
- In the paper so far only as a comment at tab:subtask1; the row is renamed "MedCPT (HyDE)" (user).

## 86. Expert lists with the one-sentence query instead of HyDE: do the top 30 change? (2026-12-16)

(Entry 85, PicoJev on the title candidates of the 20 test reviews, finished later and follows this entry.)

**Why.** Entry 84: for the test reviews the title query gives the same pool recall as HyDE. Question (user): would
the lists of entry 74 (`results/register_picojev/top30_PicoJev-{0.8B,9B}.csv`) be different without HyDE?

**What was run.** `scripts/register_title.py` (`rows`, `report`), `runs/register-title.sh` (GPU 0, 4 min for the 0.8B,
25 min for the 9B). One factor against entry 74, the candidate pool: the top 50,000 of the pilot's one-sentence query
("Randomised controlled trials of interventions for people with schizophrenia or other psychotic disorders") through
the MedCPT Query Encoder (`runs/gepa_pubmed/query.npz` of 2026-11-24; the register has no review title) instead of
the HyDE study through the Article Encoder; as in entry 84 this changes query text and encoder together. Criteria,
models (PicoJev-0.8B seed 1, PicoJev-9B), scorer, date limit, register linking and the selection of the 30 are those
of entry 74. 13,378 of the 50,000 title candidates are HyDE candidates and keep their score of entry 74 (a record's
score does not depend on the search); the other 36,622 were scored (10,965 without abstract, on the title; no failed
call). No labels. Outputs: `results/register_picojev/title/` (`summary.json`, `top30_*.csv`, `left_*.csv`); the files
of entry 74 are unchanged.

**Result.**

| | PicoJev-0.8B | PicoJev-9B |
|---|---|---|
| Records of the HyDE list still in the title list | 23 of 30 | 20 of 30 |
| Records that left: no longer a candidate / pushed out by a higher P | 0 / 7 | 1 / 9 |
| P of the 30th record (HyDE list) | 0.955 (0.950) | 0.976 (0.974) |
| Candidates with P ≥ 0.5 (HyDE pool) | 12,267 (6,383) | 13,219 (6,635) |
| of them linked to the register | 6,488 (3,163) | 6,835 (3,254) |
| not linked, with trial words | 2,553 (1,093) | 2,530 (925) |
| Register studies among the kept | 4,520 (2,442) | 4,715 (2,512) |
| Title list also in the pilot 30 | 14 (13) | 10 (12) |

- Dense study recall at 50,000: 64.8% of the 7,450 register studies with a PubMed report, against 34.6% for HyDE.
  At 200,000 (the pilot's K): 86.1% against 58.9%. Entry 74 gave 38.4% / 58.3% for the one-sentence query; these
  are the numbers of the pilot run's Opus HyDE ranking (recomputed from the three ranking files; corrected there).
- The records that left are the lower end of the HyDE lists (0.8B: ranks 24 to 30; 9B: rank 8, which is at title
  rank 60,900, and ranks 22 to 30). The records that entered have HyDE ranks 54,159 to 726,539, so the HyDE search
  missed them only through K.
- The two title lists share 6 records (HyDE lists: 10); union 54, of which 16 are not in the 50 of entry 74. Three of
  the 16 were judged in the pilot (2 exclude, 1 dubbio; all in the 0.8B list), 13 have not been judged and are not
  in the files sent to the experts.

**Meaning.**
- The lists are not stable under the query: about a quarter (0.8B) to a third (9B) of the 30 would be other records.
  This is not a sign of worse candidates: the title pool holds almost twice as many register studies and twice as
  many records with P ≥ 0.5, so 30 places are filled from a larger set of records the models rate equally high
  (30th P nearly the same).
- For the register the one-sentence query is the better dense search at K = 50,000 (study recall 64.8 against 34.6),
  unlike the test reviews (entry 84: equal pool recall). One review-sized topic versus a register that covers all
  trials of a diagnosis: a single hypothetical study covers a small part of it.
- The assessment of entry 74 stays valid as an assessment of the Section 6 pipeline. Switching the query would need
  13 more judgments; nothing was sent or changed.

## 85. PicoJev on the dense search without HyDE (title pool), 20 intervention test reviews (2026-12-16)

**Why.** Entry 84: with the review title as query, the first 50,000 records of MedCPT hold as many includes as with
the hypothetical study. User 2026-12-16: score PicoJev on the title pool, "ideally we can remove the hyde stuff", and
compare it to the plain dense order with the deltas.

**Method.** `runs/dense-title.sh` (both GPUs, 17:20 to 22:32 UTC, about 2 h for the three 0.8B seeds and 3.2 h for the
9B), rows from `DENSE_QUERY=title DENSE_SPLITS=test scripts/dense_search.py rows` (`data/dense_title/`), report
`scripts/dense_title_compare.py`.
- Pool: first 50,000 records per review of MedCPT with the review title (Query Encoder), entry 84. Only the query of
  the dense search differs from the paper's pipeline (text and encoder). 912,739 distinct records; row check against
  the benchmark rows as for the HyDE rows (19,129 identical prompts, 179 differ; HyDE rows: 39,984 / 415).
- Models: the frozen `0.8B_cochrane_lr0.0001_dta_cont_seed1-3` and `9B_cochrane_lr0.0001_dta_cont_seed1`, scorer
  `scripts/score_vllm.py` unchanged; 1,000,000 records per model, no failed call. Test scored once.
- Labels and metrics as entry 83 (official Subtask 1 qrels, every include in the denominator). 0.8B: mean of 3 seeds
  per review. Tests: 95% bootstrap CI over reviews, paired randomization test, Holm per family.
- Threshold: the rule of the paper (highest score at which the 17 val reviews keep on average 95% of their
  abstract-level includes), computed per model and pool from the Boolean val scores, val includes outside the pool's
  first 50,000 as not kept. HyDE pool: 0.2399 / 0.2127 / 0.2520 (paper: 0.2375 / 0.2119 / 0.2495, so 31,606 selected
  records here against 31,847 in the paper) and 9B 0.1963 (as the paper, 22,499). Title pool: 0.2094 / 0.2060 /
  0.1560 and 9B 0.1963. The HyDE rows of the report reproduce Table tab:subtask1.
- **Not a pre-declared test configuration**: the HyDE search was frozen on 2026-11-28; the title variant was run on
  test after its results were known. On val the title pool is not better (share of the Boolean-set abstract-level
  includes in the first 1,000 / 5,000 / 50,000: title 73.5 / 89.3 / 98.1, HyDE 78.1 / 92.3 / 98.7).
Outputs: `runs/final/<run>/vllm_dense_title/`, `results/dense_search/title_pool.md`, `title_pool_per_review.csv`,
`title_pool_tests.csv` (title minus HyDE, 28 tests), `title_pool_gains.csv` (PicoJev minus MedCPT order, 32 tests).

**Result 1, ranking** (abstract level, 20 reviews; content level, 18 reviews, in the report):

| Pool | Order | R@100 | R@1k | R@5k | R@50k | MAP |
|---|---|---|---|---|---|---|
| title | MedCPT | 27.1 | 56.8 | 76.1 | 93.6 | 9.4 |
| | PicoJev-0.8B | 59.0 | 80.7 | 89.4 | 93.6 | 43.1 |
| | PicoJev-9B | 62.4 | 84.9 | 91.3 | 93.6 | 51.7 |
| HyDE | MedCPT | 39.0 | 66.7 | 84.5 | 93.2 | 17.5 |
| | PicoJev-0.8B | 58.3 | 81.0 | 90.4 | 93.2 | 42.4 |
| | PicoJev-9B | 62.1 | 84.9 | 91.4 | 93.2 | 50.9 |

PicoJev minus the MedCPT order of its pool (points [95% CI]; all 16 abstract-level tests Holm p ≤ 0.013):

| | title, 0.8B | title, 9B | HyDE, 0.8B | HyDE, 9B |
|---|---|---|---|---|
| R@100 | +31.9 [23.6, 40.5] | +35.3 [25.2, 45.0] | +19.3 [13.6, 24.8] | +23.1 [17.3, 29.1] |
| R@1k | +23.9 [15.5, 33.2] | +28.1 [19.0, 37.5] | +14.3 [9.2, 19.5] | +18.2 [13.2, 23.3] |
| R@5k | +13.2 [8.4, 18.5] | +15.2 [9.7, 20.9] | +5.8 [2.7, 9.3] | +6.8 [3.4, 10.6] |
| MAP | +33.7 [27.0, 40.7] | +42.3 [35.6, 49.0] | +24.9 [17.3, 32.2] | +33.4 [26.8, 40.0] |

Content level, R@100: title 33.7 → 77.8 (0.8B, +44.0) and 85.5 (9B, +51.8); HyDE 55.2 → 78.1 (+22.9) and 85.9 (+30.7).

Title pool minus HyDE pool under the same model, abstract level: 0.8B R@100 +0.7 [−0.5, 2.3], R@1k −0.2, R@5k −1.0
[−2.5, 0.4], MAP +0.7; 9B +0.3, −0.0, −0.1, +0.7 [−0.3, 2.2]. Content level between −0.9 and +0.6. No ranking
difference is significant (smallest unadjusted p 0.20).

**Result 2, selection at the threshold** (sums over the reviews; includes = Subtask 1 abstract level, 1,315 in all):

| Model | Pool | Records selected | Includes selected | Sensitivity (macro) |
|---|---|---|---|---|
| 0.8B | HyDE | 31,606 | 1,083 | 85.3 |
| | title | 55,620 | 1,115 | 87.0 |
| 9B | HyDE | 22,499 | 1,091 | 86.3 |
| | title | 28,320 | 1,094 | 86.5 |

- 0.8B: +1,201 records per review [629, 1,982], more in 18 of 20 reviews (Holm p < 0.001); sensitivity +1.7 [0.7,
  2.9] (unadjusted p 0.004, Holm 0.09). Two causes: at the thresholds of the HyDE pool the title pool has 42,779
  records above them instead of 31,602 (+35%; seeds 38,551 / 46,917 / 42,868 against 30,659 / 32,921 / 31,227), and
  the title thresholds are lower (seed 3: 0.156 against 0.252).
- 9B: same threshold in both pools, +291 records per review [95, 539], more in 16 of 20 (unadjusted p 0.002, Holm
  0.06); sensitivity +0.3 (p 0.43).

**Meaning.**
- **For the ranking the hypothetical study is not needed.** PicoJev reaches the same recall at every depth on either
  pool; the worse order of MedCPT (title) does not matter once the model re-orders the 50,000. Its gain over the
  plain dense order is therefore larger with the title (R@100 +32 / +35 against +19 / +23).
- **For a fixed threshold it is useful.** The title pool holds more records that the model scores above the
  threshold: +26% reading for the 9B at the same threshold and 3 more includes, +76% for the 0.8B (+35% at equal
  thresholds) and 32 more includes. The includes are the same; the additional records are mostly not includes of
  the review (or unjudged). The 0.8B is more sensitive to the pool than the 9B.
- **The 0.8B threshold is fragile to the pool**: one val include more or less outside the pool moves it from 0.25 to
  0.16 (seed 3). An argument for reading down the ranking instead of a fixed threshold, as the paper already says.
- Removing HyDE from the paper would keep Table tab:subtask1 and the equal-budget results within 1 point, but change
  every fixed-threshold number (Venn figure, selection counts) for the worse, would rest on a choice made on test,
  and the lists of the expert assessment (2026-12-14) come from the HyDE pool. Proposed: keep HyDE as the pipeline,
  report the title pool as the ablation. Not decided (user); nothing in the paper yet. Decided 2026-12-16 (user): title query
  and a pool-independent threshold in the paper, entry 87.

## 87. Section 6 with the title query and one threshold per model: all numbers of the paper (2026-12-16)

**Why.** Entries 84 and 85: the title query gives the same pool and the same PicoJev ranking as the hypothetical study,
without an LLM; but the threshold rule of the dense setting (val includes outside the pool count as missed) is fragile
to the pool (0.8B seed 3: 0.252 to 0.156, because one val review, CD008170, loses 10 of 88 includes instead of 1 and
the val sensitivity curve is flat there). User 2026-12-16: "use the new rule and title update the paper but without
footnotes". This supersedes the proposal at the end of entry 85.

**Threshold rule, val only.** New rule = the rule of the standard setting: highest score at which the 17 val reviews
keep on average 95% of their abstract-level includes, on the model's val scores alone (`scripts/threshold_rule.py`).
10th to 90th percentile of the threshold when the 17 val reviews are resampled (500 resamples):

| Rule | 0.8B s1 | 0.8B s2 | 0.8B s3 | 9B |
|---|---|---|---|---|
| Old, HyDE pool (in the paper until now) | 0.240 (0.20-0.30) | 0.213 (0.05-0.23) | 0.252 (0.13-0.27) | 0.196 (0.12-0.36) |
| Old, title pool | 0.209 (0.06-0.30) | 0.206 (0.04-0.23) | 0.156 (0.03-0.27) | 0.196 (0.08-0.35) |
| New (scores alone, any pool) | 0.271 (0.21-0.33) | 0.228 (0.21-0.26) | 0.258 (0.22-0.36) | 0.222 (0.20-0.44) |

The new rule aims at 95% of the includes the model scores; what the search loses is reported separately as the pool's
recall. (The resampling was an ad hoc check, not kept as a script.)

**What was run.** No scoring; frozen score files of entry 85 (`vllm_dense_title`) and the val scores.
- `scripts/dense_title_report.py` -> `results/dense_search/title_final.md`, `title_final_regions.csv`,
  `title_final_per_review.csv`, `title_final_tests.csv` (searches, Venn regions, selection, tests of the table).
- `DENSE_POOL=title scripts/equal_budget_pools.py` -> `results/equal_budget_pools/title/`.
- `DENSE_POOL=title scripts/leakage_search_synergy.py` -> `results/leakage_search_synergy/title/`.
- `DENSE_QUERY=title scripts/dense_recall_vs_k_val.py` -> `results/dense_search/recall_vs_k_val_title.csv` and the
  paper figure `dense_recall_val.tex`.
- `DENSE_POOL=title scripts/boolean_replay.py` and `boolean_replay_report.py` -> `results/boolean_replay/title/`
  (new E-utilities requests, cached).
Without the switch, each script reproduces the HyDE version of its entry (80, 81, 73, 72).

**Result: selection at the threshold** (totals over the 20 reviews; includes = Subtask 1 abstract level; the first row
of each model is the paper until now and is reproduced exactly):

| Model | Pool, rule | Records | Per review | vs. Boolean (41,996) | Includes | vs. 937 | Sens. (macro) |
|---|---|---|---|---|---|---|---|
| 0.8B | HyDE, old | 31,847 | 1,592 | 24% fewer | 1,084 | +15.7% | 85.4 |
| | HyDE, new | 29,482 | 1,474 | 30% fewer | 1,072 | +14.4% | 84.7 |
| | title, old | 55,620 | 2,781 | 32% more | 1,115 | +19.0% | 87.0 |
| | **title, new** | 39,262 | 1,963 | 7% fewer | 1,073 | +14.5% | 85.0 |
| 9B | HyDE, old | 22,499 | 1,125 | 46% fewer | 1,091 | +16.4% | 86.3 |
| | HyDE, new | 20,380 | 1,019 | 51% fewer | 1,078 | +15.0% | 85.7 |
| | title, old | 28,320 | 1,416 | 33% fewer | 1,094 | +16.8% | 86.5 |
| | **title, new** | 25,130 | 1,256 | 40% fewer | 1,084 | +15.7% | 86.1 |

Title pool, new rule: sensitivity on the includes of the Boolean searches 93.0 / 93.1, content level 93.5 / 94.9.

**Searches (title pool).** The dense search retrieves 19,308 of the 41,996 Boolean records (46%) with 926 of the 937
abstract-level (98.8%) and 504 of the 510 content-level includes (98.8%); 980,692 candidates outside the Boolean
searches with 296 abstract-level and 112 content-level Subtask 1 includes; 82 (36) includes in neither search.

Venn regions (0.8B mean of seeds; includes abstract level):

| Region | Records | Includes |
|---|---|---|
| Boolean only | 22,688 | 11 |
| Both searches: no model / 0.8B only / 9B only / both | 12,420 / 1,961 / 831 / 4,096 | 45 / 44 / 43 / 794 |
| Dense only: no model / 0.8B only / 9B only / both | 938,452 / 22,037 / 9,035 / 11,168 | 37 / 12 / 24 / 223 |

**Table tab:subtask1** (abstract level; R@100 / R@1k / R@5k / R@50k / MAP): BM25 (title) 23.0 / 42.5 / 58.0 / 75.4 /
6.2; BM25 (HyDE) 33.2 / 59.5 / 75.7 / 84.1 / 17.8; MedCPT (HyDE) 39.0 / 66.7 / 84.5 / 93.2 / 17.5; MedCPT (title, the
dense search) 27.1 / 56.8 / 76.1 / 93.6 / 9.4; PicoJev-0.8B 59.0 / 80.7 / 89.4 / 93.6 / 43.1; PicoJev-9B 62.4 / 84.9 /
91.3 / 93.6 / 51.7. Against MedCPT (title), Holm over 15: BM25 (title) lower at R@50k (-18.2, p 0.001), R@5k (p 0.03)
and MAP (p 0.02); BM25 (HyDE) lower at R@50k (-9.5, p 0.002), higher in MAP (+8.4, p 0.03); MedCPT (HyDE) higher at
R@100 (+11.9) and MAP (+8.1), not significant (p 0.07), equal at R@50k. PicoJev minus the dense order: R@100 +31.9
[23.6, 40.5] and +35.3 [25.2, 45.0]; all 8 tests p < 0.001.

**Equal reading budget** (abstract level; Boolean 64.1 / 69.0 / 70.0 and 65.0 / 69.3 / 70.0 at 25 / 50 / 100%):
0.8B dense 71.3 / 77.7 / 82.7, union 71.0 / 77.6 / 82.8; 9B dense 74.6 / 80.4 / 84.2, union 74.7 / 80.5 / 84.5. At
100%: 0.8B +12.8 [5.6, 19.8], Holm p 0.0499 (exact test: 0.0516, entry 97); 9B +14.2 [6.7, 21.5], p 0.037 (HyDE: p 0.07 and 0.02). Without the training
records +11.5 (p 0.10) and +12.6 (p 0.09). Content level 92.4 and 94.5 against 82.5 (p 0.32, 0.055). 9B at 100%:
better in 13 reviews, equal in 2, worse in 5. Pools hold 937 / 1,222 / 1,233 of the 1,315 includes.

**Training records among the candidates.** 15,101 of the 980,692 candidates outside the Boolean searches (1.5%; HyDE
pool 5.2%: the hypothetical study pulls trial reports, which the Cochrane training data are made of); 8,641 with a
positive training label. Of the 296 includes outside the Boolean search, 56 are training records (44 positives, 12
negatives). Without them: table values change by -0.1 to +0.9, selections hold +10.0% and +10.9% includes; 0.8B
selects 76% of the 44 and 80% of the other 240, 9B 84% and 84%.

**Why the Boolean searches missed the 296 includes** (query replay as entry 73, rerun on the title pool): 215 rejected
by the query's wording (condition or population 75, intervention 49, study design filter 74, several blocks 16, NOT
filter 1), 48 indexed for MEDLINE after the search date (median 5.5 months in PubMed before it), 33 retrieved by the
replayed query. HyDE pool: 212 / 49 / 33 of 294. Replay validation unchanged (98.7% of the Boolean sets).

**Number of candidates (val, Subtask 1 training labels).** Title: 82.7 / 87.4 / 89.0 / 90.1% of the abstract-level
includes at 20k / 50k / 100k / 1M (HyDE: 86.6 / 87.7 / 88.8 / 90.1); Boolean-search includes 92.9 / 98.1 / 98.7 / 99.5
(HyDE 97.7 / 98.7 / 98.8 / 99.5). The title curve is not flat from 30k on; K = 50,000 was fixed with the HyDE curve.

**Meaning and limits.**
- The pipeline needs no LLM, and each model has one threshold in the whole paper.
- The cost is at the threshold: the 0.8B selection is only 7% smaller than the Boolean searches (before 24%), the
  9B's 40% (46%); the selected includes go from +16% to +15%.
- **Not pre-declared.** The HyDE search was frozen on 2026-11-28. The title query (entry 84) and the threshold rule
  were both chosen on 2026-12-16 with the test results on the table; test has now been evaluated under four
  pool-and-rule combinations, all reported above. On val the title pool is not better (98.1 against 98.7 of the
  Boolean includes at 50k). The paper states the val numbers of both queries in app:dense-k and keeps the HyDE rows
  in the table; it has no footnote on the change (user).
  **Later the same day (user: "entirely remove hyde from the paper"):** the HyDE rows, the comparison query, the
  prompt figure and the sentence on how K was fixed are out of the paper; BM25 (title) against the dense search with
  Holm over its own 5 tests: R@50k p < 0.001, MAP 0.005, R@5k 0.006, R@1k 0.016, R@100 0.30. The paper no longer
  shows that a second query was tried; this entry and paper/NOTES.md are the record.
- Expert assessment: at first kept on the HyDE pool (lists of 2026-12-14, entry 74); switched the same day (user) to
  the lists of the one-sentence query (entry 86): 54 records, 38 of them among the 50 the experts have, 16 additional
  (`scripts/register_title_to_assess.py` -> `runs/register_picojev/title/expert{1,2}_additional.csv`; expert 1 gets
  the 13 he did not judge in the pilot), 12 of the 50 in neither new list. The first expert judged 19 of the 54 in
  the pilot (8 include, 4 exclude, 7 undecided).


## 88. Expert lists without the trial-word filter (2026-12-17)

**What was run.** The selection of the 30 records per model for the expert assessment (entry 86: top 50,000 of the
one-sentence query, P ≥ 0.5, not linked to a register report, highest P first) without the last step of the pilot,
the keyword filter (title or abstract matches `random|controlled trial|placebo|double.blind|single.blind|\btrial\b`,
`register_picojev.TRIAL`). The filter came from the pilot's report code (`scripts/gepa_pubmed_search.py`, list
"possible misses") and was carried over "as the pilot"; no reason for it is recorded. Dropped at the user's request
(2026-12-17): it is a hand-written rule on top of the model, and the criteria already ask for randomised trials. No
new scoring; one factor changed. `scripts/register_nofilter_to_assess.py` -> `results/register_picojev/title_nofilter/`
(`top30_PicoJev-{0.8B,9B}.csv`, `lists_for_experts.csv`, `summary.json`). No labels beyond the first expert's 30 pilot
decisions (`results/register_picojev/pilot30_decisions.csv`: 14 include, 5 exclude, 11 undecided).

**Result.**

| | PicoJev-0.8B | PicoJev-9B | Both lists |
|---|---|---|---|
| Candidates with P ≥ 0.5, not linked to the register | 5,779 | 6,384 | |
| of them with trial words (the filtered pool, entry 86) | 2,553 (44%) | 2,530 (40%) | |
| Top 30 without the filter: with trial words (stay) | 18 | 23 | 35 |
| enter (no trial words) / leave | 12 / 12 | 7 / 7 | 18 / 19 |
| P of the 30th record (with the filter) | 0.961 (0.955) | 0.978 (0.976) | |
| Rank of the filtered list's 30th record without the filter | 55 | 37 | |
| Records (shared) | 30 | 30 | 53 (7); filtered 54 (6) |
| Pilot decisions in the list, include / exclude / undecided | 2 / 3 / 5 | 4 / 0 / 4 | 5 / 3 / 5 (13 judged) |
| the same with the filter | 4 / 4 / 6 | 5 / 0 / 5 | 8 / 4 / 7 (19 judged) |

- The entering records are mostly intervention studies in schizophrenia without a control group named in the record:
  pilot, feasibility and pre-post studies (e.g. "Exercise as an intervention for first-episode psychosis: a feasibility
  study", in both lists). A few may be controlled studies that the pattern misses ("Animal-assisted therapy
  ameliorates anhedonia in schizophrenia patients. A controlled pilot study", 9B rank 25).
- Six judged records leave, all from the bottom of the filtered lists: 0.8B PMID 36279833 (include, rank 21 → 34),
  32264985 (include, 23 → 42), 34916970 (undecided, 29 → 54), 27570900 (exclude, 30 → 55); 9B 38680994 (include,
  25 → 32), 7803318 (undecided, 27 → 34).
- None of the 18 entering records was judged: the pilot list was built with the same filter, so the pilot holds no
  record without trial words and cannot say whether the filter removed eligible studies.

**Meaning.**

- The lists are now the pipeline's own output (dense search, model, record linkage), with no keyword rule.
- The models put records without trial wording among their top 30 unmatched candidates (12 of 30 for 0.8B, 7 for 9B):
  topic and intervention weigh more than the study design. The experts' yield will show how many of these are
  eligible; a lower yield than the filtered lists would have had is possible.
- Files for the experts (not committed): `runs/register_picojev/title_nofilter/expert2_assessment.{csv,xlsx}` (53
  records, rows 1 to 30 the PicoJev-0.8B list, 3 without abstract) and `expert1_assessment.{csv,xlsx}` (the 40 records
  not judged in the pilot, rows 1 to 20 the PicoJev-0.8B list); columns as before without `decision_after_full_text`
  (user, same day). They replace `runs/register_picojev/expert{1,2}_assessment.csv`
  (50 / 34 records, HyDE pool) and `title/expert{1,2}_additional.csv`; none of those was sent. The email draft
  (`runs/register_picojev/email_to_experts.txt`) names the new files and counts.
- Paper: `search.tex` "Expert assessment" no longer has the filter sentence; 5,779 / 6,384 unmatched candidates, 7
  shared, 53 records.

## 89. SYNERGY+ test: PicoJev against each ASReview configuration instead of the per-review best of three (2026-12-21)

**What was run.** No scoring. The user dropped "ASReview best of three" from Table tab:synergy: the per-review best of
the three ASReview configurations (entries 58, 78) is our construction, an oracle that van der Kuil et al. 2026 do not
report (their Table 5 gives each configuration separately). PicoJev is now tested against each of the three, ELAS-u4
(TF-IDF), ELAS-h3 (mxbai) and ELAS-l2 (e5). One factor changed: the comparison. Values, records (23 test reviews,
33,001 records, content-level labels) and test procedure as in entries 78 and 80: paired bootstrap 95% CI over
reviews, randomization p, Holm over the 18 tests of each variant (3 sizes x 3 configurations x 2 metrics).
[scripts/synergyplus_vs_each_asreview.py](scripts/synergyplus_vs_each_asreview.py) reads
`results/leakage_search_synergy/title/synergy_per_review.csv` and writes `results/synergy_test/asreview_each_tests.csv`.
(A first version the same day tested only against mxbai, the strongest on both means; the user asked for all three.)

**Result (PicoJev − ASReview, mean over the 23 reviews; Holm-corrected p over 18).**

| Metric | Size | vs TF-IDF | vs mxbai | vs e5 |
|---|---|---|---|---|
| MAP | 0.8B | +1.2 (1.0) | −1.8 (1.0) | +1.7 (1.0) |
| MAP | 4B | +14.6 (.008) | +11.6 (.0495) | +15.1 (.01) |
| MAP | 9B | +15.2 (.002) | +12.2 (.02) | +15.7 (.005) |
| WSS@95 | 0.8B | −0.9 (1.0) | −7.7 (.48) | −1.0 (1.0) |
| WSS@95 | 4B | +8.0 (.48) | +1.2 (1.0) | +7.9 (.33) |
| WSS@95 | 9B | +13.1 (.01) | +6.3 (.33) | +13.1 (<.001) |

Without the training records of the final models (entry 80) the same tests are significant (4B vs mxbai MAP .044).
**Exact test (entry 97):** 4B vs mxbai MAP .0543 on all records, no longer significant; .0482 without the training records.
The same day the user dropped the OneJev rows from the table; the largest change of a remaining value without the
training records is PicoJev-4B MAP +0.34 (was 0.6, OneJev-9B).

**Meaning.** In MAP, PicoJev-4B and 9B rank above every published ASReview configuration, 4B only just against mxbai
after Holm; 0.8B is on par. In WSS@95 only 9B is significantly ahead, of TF-IDF and e5; against the best of three the
0.8B gap was significant (Holm .043 over 6), against each single configuration it is not. Paper: Appendix
app:synergy, table row and caption clause removed, text reports the tests against each configuration.

## 90. Zero-shot Qwen3-Reranker-8B on the 11 non-intervention test reviews (2026-12-22)

**What was run** (user, 2026-12-22: fill the empty Reranker-8B row of tab:reranker). The zero-shot reranker had val
and the 20 intervention test reviews (2026-12-01, `runs/baseline-reranker8b.sh`); its scoring of `test_other` was
stopped then because the table was val-only. [runs/baseline-reranker8b-test-other.sh](runs/baseline-reranker8b-test-other.sh)
scored the other 11 test reviews on GPU 1 (15:58 to 16:14 UTC): Qwen/Qwen3-Reranker-8B revision
`77d193c791ed757ca307ee72715aa132723da912`, same prompt and settings as before. 40,425 records in 11 reviews (as the
fine-tuned reranker's file), no failed call, 0 truncated. Numbers: [scripts/reranker_ablation.py](scripts/reranker_ablation.py)
(cached scores) -> `results/reranker_ablation/rows_test.tex`, `summary.csv`, `paired.csv`. Labels: CLEF TAR abstract
and content level; 31 test reviews (content 28). The zero-shot reranker is not chosen or tuned on anything; this is
the same model on more reviews, not a second evaluation of a configuration.

**Result (31 test reviews, abstract / content).** MAP 43.3 / 38.2, WSS@95% 69.9 / 78.5, TNR@95% 78.3 / 85.7, 41
rec/s (mean of the per-review speed). Fine-tuned Reranker-8B 57.6 / 56.4, 75.7 / 84.3, 84.7 / 91.7; PicoJev-9B 60.7 /
59.4, 76.6 / 84.6, 85.5 / 92.0. Zero-shot Reranker-4B: MAP 43.5 / 39.3. `markers_test.csv`, `markers_val.csv`,
`rows.tex` are byte-identical to before; `paired.csv` only gains the zero-shot 8B rows (vs untrained OneJev-9B, not
in the paper).

**Meaning.** The 8B reranker zero-shot ranks no better than the 4B on test (on val it was below the 4B in MAP too:
45.7 vs 52.9); fine-tuning with our recipe adds 14.3 / 18.2 MAP. Paper: row of tab:reranker filled, TODO removed;
bold values unchanged.

## 91. Expert assessment: second expert returned, agreement (2026-12-22)

**What was run.** No model run. The register lists of entry 88 (53 records: top 30 of PicoJev-0.8B seed 1 and of
PicoJev-9B among the candidates not linked to the register, 7 shared) judged by title and abstract by two experts who
work with the register. Expert 2 (returned 2026-12-17, NOTES 2026-12-17): 12 include, 23 full text needed, 18
exclude; for includes the register check (11 checked and not in the register). Expert 1 (the pilot expert, returned
2026-12-22): 40 records on the sheet, the other 13 from the pilot (entry 88). Coding (NOTES 2026-12-17): a record is an
abstract-level include when the expert includes it or cannot exclude it from title and abstract (expert 2 "full text
needed", expert 1 "maybe" and pilot "dubbio"). Expert 1's sheet has no full-text category (21 of the expert's 33 includes say
"Check full text") and an empty register column, so only the abstract-level label is compared and the register check
is expert 2's alone. [scripts/register_expert1_decisions.py](scripts/register_expert1_decisions.py) ->
`results/register_picojev/title_nofilter/expert1_decisions.csv`, `agreement.json`.

**Result.**

| | 53 records | 0.8B list (30) | 9B list (30) |
|---|---|---|---|
| Abstract-level include, expert 1 / expert 2 | 40 / 35 | 20 / 16 | 27 / 24 |
| Excluded by both | 12 | 9 | 3 |
| Agreement (kappa, 95% CI) | 46 (0.68 [0.45, 0.88]) | 24 (0.59 [0.29, 0.86]) | 27 (0.62 [0.00, 1.00]) |
| Expert 2 include, not in register | 11 | 4 | 8 |
| of these, expert 1 abstract-level include | 10 | 3 | 8 |

CIs: percentile bootstrap over records, 100,000 resamples, seed 0 (`agreement.json`, `cohen_kappa_ci95`); the
per-list intervals are too wide to use (3 joint excludes on the 9B list). None of the 12 joint excludes is on both lists; by expert 2's notes all 12 are not randomised, 10 single-group, 2 with
groups not randomly allocated (different regions, different populations). Disagreements: 6 times expert 1 keeps a
record (include or dubbio) that expert 2 excludes with a design reason from the abstract (patients chose treatment,
allocation by therapist availability, different regions, no control group, single-group feasibility, cross-over in one
group); once the reverse (pilot exclude, expert 2 include, PMID 38054696, also one of the 11 missing from the register).

**Meaning.** The experts disagree mostly on how strictly the abstract must show randomisation; the joint excludes
are model errors on study design, 3 times as many for the 0.8B list as for the 9B list. The 11 records missing from
the register hold up with the second expert (10 of 11). Open, as before: absence from the register is not shown to be
a miss of the register's Boolean search, and the full-text-needed records have no register check. Paper:
`search.tex` result paragraph with both experts, out of `\wip`; register check in the passive ("For each included record, it is checked ..."; user,
2026-12-22), the 11 as "included records missing from the register", the twelfth record not mentioned.

## 92. Why MAP is low on the qualitative test reviews (2026-12-23)

**What.** A post-hoc reading of cached test scores for the paper (user question: why do qualitative and prognosis
reviews work less well?). Nothing is re-scored and nothing is chosen from it; the reported scores and labels are
unchanged. Script: [scripts/qualitative_cd011558.py](scripts/qualitative_cd011558.py) on `results/error_analysis/records.csv`
(entry 55) -> `results/error_analysis/cd011558.csv`. Per-review scores: `results/test_all/per_review.csv`.

**Result.** Abstract-level MAP per review:

| Review | Type | Includes | 0.8B / 4B / 9B | Jev | LGAR |
|---|---|---|---|---|---|
| CD011787 | qualitative | 111 | 46.7 / 51.5 / 54.4 | 56.8 | 53.1 |
| CD011558 | qualitative | 2 | 2.8 / 6.8 / 4.3 | 2.6 | 3.3 |
| CD012661 | prognosis | 192 | 57.3 / 60.7 / 63.2 | 60.1 | 67.9 |

CD011558 (2,168 records): both includes are on the Cochrane *excluded* list (excluded after full text), so the review
has no content-level include. 51 other records are on the Cochrane *awaiting assessment* list and labelled 0 in CLEF.

| | 0.8B (seed-mean score) | 4B | 9B | Jev |
|---|---|---|---|---|
| Ranks of the 2 includes | 20, 285 | 8, 175 | 13, 226 | 26, 214 |
| Awaiting records in the top 10 / 50 / 100 | 8 / 23 / 33 | 5 / 22 / 34 | 7 / 20 / 33 | 6 / 21 / 32 |
| AP with the CLEF labels | 2.9 | 6.8 | 4.3 | 2.4 |
| AP if the 51 counted as includes | 44.8 | 42.9 | 44.5 | 40.6 |

AP here can differ slightly from the main table: 0.8B is one ranking by the mean score of 3 seeds, not the mean AP of
the seeds, and Jev has tied scores.

**Meaning.** The low qualitative MAP (24.8 to 29.3 for PicoJev) comes largely from the labels of one review, for every
system; it is no evidence that PicoJev fails on qualitative reviews (WSS@95% of the 4B and 9B there: 84.2, the best of
the column). Awaiting assessment means undecided, so the relabelled AP only shows how sensitive the score is; it is
not a corrected result and is not in the paper. Prognosis is one review: LGAR is ahead, but this is no evidence about
the type. That few prognosis (14) and qualitative (1) reviews are in the training data was not tested as a cause.
Paper: two sentences at the end of "Comparison with baselines" (`results.tex`).

## 93. Why the Boolean searches missed all 378 Subtask 1 includes outside them (2026-12-23)

**Superseded by entry 94** (same records, stricter replay: 313 / 49 / 16).

**Why.** Entry 73 and its title-pool rerun (entry 87) explained only the includes among our dense candidates, so the
analysis depended on our own search. This one covers every Subtask 1 include outside the Boolean sets.

**Run.** `release/boolean_replay.py` (method unchanged). It now computes the records from CLEF TAR: abstract-level
includes of the Subtask 1 test labels minus the Subtask 2 Boolean sets, 20 intervention test reviews. No model is
involved. Outputs: `results/boolean_replay/subtask1_all/{records,validation}.csv`.
`release/labels/subtask1_unretrieved_candidates.tsv` is no longer needed and was deleted.

**Result.** The replay retrieves 98.7% of the Boolean sets (41,459 of 41,996), as before.

| Reason | Found by the dense search | Found by neither search | All |
|---|---|---|---|
| Rejected by the query's wording | 215 (72.6%) | 81 (98.8%) | **296 (78.3%)** |
| Indexed for MEDLINE after the search | 48 (16.2%) | 1 (1.2%) | **49 (13.0%)** |
| Retrieved by the replay, unexplained | 33 (11.1%) | 0 | **33 (8.7%)** |
| Total | 296 | 82 | **378** |

By label level (wording / indexed later / unexplained): 230 abstract-only 191 / 18 / 21, 148 content-level 105 / 31 / 12.

**Meaning.** Same message as before, wording is the main reason, with a larger share. 43 of the 82 come from two reviews
(CD012069, CD006468), so little can be said about that group. The number 296 occurs twice by coincidence: includes found
only by the dense search, and includes rejected by wording. Paper: appendix paragraph "Includes outside the Boolean
search".

## 94. Boolean replay by Ovid's own rules instead of a translation to PubMed (2026-12-23)

**Why.** The replay of entries 54, 73, 87 and 93 translated every query part to PubMed syntax. PubMed has no `?` and `#`
wildcards, ignores truncation after fewer than 4 letters and takes no wildcards in proximity searches, so the script used
hand-written word lists and replaced such `adjN` by AND. PubMed's [tiab] also searches author keywords, Ovid's .ab and .tw
do not.

**Run.** `release/boolean_replay.py` (rewritten). Words, phrases and `adjN` are matched on the record text by the rules of the
Ovid MEDLINE database guide (https://ospguides.ovid.com/medline.htm, read 2026-12-23): fields, wildcards, `adjN`, stop
words. MeSH headings, publication types, subheadings and dates are still searched on PubMed. The rules come from the guide;
the recall on the CLEF Boolean sets is a check, not the criterion. Same 378 records (Subtask 1 test labels), no model
involved. Record text: local PubMed baseline 2026. `scripts/boolean_replay_regex.py` compares the steps with the former
script (frozen as `scripts/boolean_replay_pubmed.py`). Outputs: `results/boolean_replay/release/` (release script),
`results/boolean_replay/regex/` (steps; same category and query lines for all 378 records).

**Result.** One change per row:

| Version | CLEF Boolean sets retrieved (micro / macro) | Wording | Indexed later | Unexplained |
|---|---|---|---|---|
| Former script (entry 93) | 98.72 / 98.97 | 296 | 49 | 33 |
| + MeSH lookup fixed | 99.66 / 99.75 | 296 | 49 | 33 |
| + free text matched locally, PubMed's fields | 99.67 / 99.78 | 307 | 49 | 22 |
| + Ovid's fields | 99.67 / 99.78 | **313 (82.8%)** | **49 (13.0%)** | **16 (4.2%)** |

- **Error in the former script:** the lookup of pharmacological actions was case-sensitive, so `exp ANTIDEPRESSIVE AGENTS/`
  found none. CD010753 goes from 84.4% to 99.9%. This, not MeSH changes since 2018, explains the gap in entry 54.
- 17 records move from unexplained to wording, none the other way: 11 matched only because `adjN` was replaced by AND, 6
  only in author keywords.
- Includes found by the dense search (296): 232 / 48 / 16; found by neither search (82): 81 / 1 / 0. Abstract-only (230):
  203 / 18 / 9; content-level (148): 110 / 31 / 7.
- Lowest reviews: CD006468 98.0%, CD011977 99.5%, CD012342 99.5%; all others at least 99.6%.

**No hand-written lists.** Subheading codes, publication types (MeSH branch V) and renamed headings are looked up in PubMed
and MeSH instead of listed in the script. For the 148 headings of the queries the lookup agrees with the former lists (four
differ in hyphens only; `case report/` is no MeSH heading and retrieves nothing, as before). The one list left is Ovid's
stop words, quoted from the guide; without it the totals are the same.

**Limits.** That CLEF ran the queries in Ovid is stated in the 2017 overview; not confirmed for 2019. A hyphen separates two
words, and `:` truncates like `$` (one query, CD006468): our assumptions, not in the guide. Entries 54, 73 and 87 were not rerun, so their counts by query block still come
from the former method.

**Meaning.** The message of entry 93 holds and gets stronger: wording is the main reason. Paper: appendix paragraph
"Includes outside the Boolean search" (313 / 49 / 16, 99.7%).

## 95. Checks after a review: DOI overlap, reranker scores per statement, all significance tests from one file (2026-12-23)

No model run, nothing re-scored.

**DOI overlap.** The paper said the leakage filter matches by PMID, DOI and title, but the release parser never stored
DOIs. `scripts/leakage_doi_check.py` (DOIs from the local PubMed baseline 2026, `results/leakage_doi/report.txt`): 152,383
training PMIDs (both stages, 130,170 with a DOI) against 111,531 PMIDs of the Boolean sets of all val and test reviews
(89,740 with a DOI): 0 shared PMIDs, 0 shared DOIs. Records without a DOI are covered by PMID and title only.

**Reranker, three statements** (val, `runs/screen3/rr_*`): Spearman correlation of the *include* and *exclude* scores within
a review, mean over the 17 reviews: fine-tuned 0.999 at every size (each 0.6B seed too; lowest review 0.997), zero-shot
0.995 / 0.989 / 0.993 (0.6B / 4B / 8B; lowest 0.969). The scores are close, not identical.

**Significance tests.** `scripts/release_per_review.py` collects the per-review values of all tests in the paper into
`release/results/per_review.tsv` and reruns them with `release/screener/significance.py`: 14 families, 613 tests, the
same significant results as the cached test files. Only difference in method: tab:subtask1 is one family of 13 tests, as
the paper states, instead of 5 + 8.

**Meaning.** The findings were about wording and the release; no result of the paper changes.

## 96. Release: search over PubMed, trained adapters, unused functions removed (2026-12-23)

**What.** `release/screener/search.py` and `release/notebooks/5_search.ipynb` hold the dense search of Section 6 (title
query, K = 50,000) in one file, without the HyDE and other variants of `scripts/dense_search.py`. BM25 over PubMed is
not in the release. `scripts/build_release_zip.py` builds `screener-release-code.zip` and `screener-release.zip` (with
the five adapters in `weights/`).

**Checks against the paper's files; no test record was scored again.**
- Embedding: first and last baseline file (34,989 records) identical to the stored embeddings.
- Search over all 39,994,988 records: the 50,000 candidates of all 20 reviews identical, in the same order.
- Rows: 17,822 candidates (from 24 baseline files) identical in review and question.
- Results from the cached score files: all 300 ranking and 360 reading-budget values equal `per_review.tsv`; 39,262 /
  25,130 selected records with 1,073 / 1,084 includes, as in entry 87.

**Meaning.** No result of the paper changes.

## 97. Exact paired randomization test instead of 100,000 random sign flips (2026-12-23)

**Why.** A review of the paper: three Holm-corrected p-values lay at .0498 to .0499, closer to .05 than the Monte Carlo error.

**Run.** `randomization_p` in `release/screener/metrics.py` now counts all 2^n sign flips (meet in the middle: the sums of one
half of the reviews against the sorted sums of the other). Equal to full enumeration for n = 1 to 15, 18 and 20, also with ties
and zeros. Families, Holm correction, bootstrap intervals and per-review values unchanged; nothing was scored. Rerun: the 613
tests of `release/screener/significance.py` and the report scripts behind the paper's cached tests (`results/`: only p-values
changed).

**Result.** Largest change of an uncorrected p: .0043. Three decisions change:

| Comparison | Before | Exact |
|---|---|---|
| 0.8B, dense vs Boolean, equal budget (100%) | .04992 | .05164 |
| 0.8B, union vs Boolean, equal budget (100%) | .04992 | .05164 |
| 4B vs ASReview mxbai, MAP | .04983 | .05426 |

- Every marker of tab:main, tab:main-content, tab:auc and tab:reranker stays. Reranker vs PicoJev, abstract MAP: .047 (0.6B/0.8B) and .045
  (4B), before .046 each. 9B vs mxbai, WSS@95%: .34 (before .33).
- Without the training records, 4B vs mxbai in MAP is significant (.0482), on all records it is not. The appendix said "the
  same differences are significant" and now names this one. The search table and the equal budget (.10 / .09) are as before.
- `scripts/synergyplus_vs_each_asreview.py` no longer rounds p before the Holm correction.

**Ties.** See entry 98.

**Meaning.** The main results hold. For PicoJev-0.8B the gain at an equal reading budget is not significant after correction
(9B: p = .04).

## 98. One tie rule for every ranking: lower record identifier first (2026-12-23)

**Why.** The paper says ties are broken by record identifier; the code had four versions: `record_id` as text (our models, Jev),
BM25 score then PMID (MedCPT, monoT5, BM25: left over from the first Jev experiments, `src/screening.py`), the order of
`torch.topk` (dense search) and dense rank (PicoJev in the search table). User: "always use the same rule".

**Rule.** Records with the same score: lower PMID first, as a number (`metrics.ranked`, `search.nearest`). It is the only one of
the four that applies everywhere without scoring new records: it leaves the 50,000 dense candidates of all 20 reviews as they
are, while text order would swap 3,855 of them. LGAR keeps monoT5 within an LLM grade, which is its method. Nothing was scored.
`scripts/baseline_per_review.py` (new) ranks all five baselines of tab:main from their stored scores.

**Result.** PicoJev, OneJev, LGAR, monoT5, MedCPT, SYNERGY+ and the equal budget: no cell of the paper changes. What changes:

| | Before | Now |
|---|---|---|
| Jev, all reviews, abstract MAP / WSS / TNR (91.5% of its scores are ties: two decimals) | 50.1 / 65.5 / 73.9 | 50.0 / 64.9 / 73.3 |
| Jev by review type, both levels | | at most 0.9 points |
| Jev, per-criterion questions, content MAP | 42.7 | 42.8 |
| BM25, Intervention, abstract WSS / TNR | 33.3 / 39.5 | 33.4 / 39.6 |
| CLEF, 13 epochs (val), abstract / content MAP | 33.0 / 26.8 | 33.6 / 24.8 |

Three of the 613 decisions become significant, all against Jev at the abstract level: 0.8B TNR@95% (all reviews, p = .037), 4B
TNR@95% (.044) and 9B WSS@95% (.046) on Intervention. No marker of a table changes. 0.8B minus Jev: MAP +3.6 [-0.8, 8.4],
WSS@95% +8.3 [3.8, 13.0].

**Caveat.** The rule was unified after the test results were known, and the change favours PicoJev over Jev. The reason is
consistency, and no claim in the paper depends on it. The BM25 rule remains only in scripts whose outputs the paper no longer uses.

**Meaning.** All claims hold; in the abstract, Jev spares 70% of the records at 95% recall instead of 71%.

## 99. Fixed score threshold against a fixed reading depth (2026-12-23)

**Why.** A review of the paper: WSS@95% uses a cutoff a reviewer cannot see, so results at a cutoff fixed in advance belong in
the main text. User: turn it around, state the recall after reading a given part of the list.

**Run.** `scripts/fixed_depth.py` -> `results/test_all/fixed_depth.csv`. PicoJev-9B, cached scores, 31 test reviews (28 at the
content level), macro over reviews; nothing was re-scored. Threshold and depth are both set on the 17 val reviews (95% of the
abstract-level includes kept on average). The other depths are exploratory; nothing was chosen from them.

| Rule | Read (range) | Recall abs | Worst abs | Below 95% abs | Recall content | Missed content |
|---|---|---|---|---|---|---|
| Oracle, 95% abstract-level recall | 18.4% (0.6-59.0) | 97.4 | 95.0 | 0/31 | 99.4 | 13 |
| **Threshold 0.2225 (val)** | 20.5% (1.5-86.3) | **94.9** | 77.9 | 12/31 | 99.1 | 17 |
| Top 17% (val) | 17.1% | 88.9 | 33.3 | 13/31 | 95.0 | 100 |
| Top 20% | 20.1% | 90.7 | 37.8 | 12/31 | 95.9 | 80 |
| Top 30% | 30.1% | 94.6 | 48.9 | 6/31 | 97.7 | 45 |
| Top 50% | 50.1% | 98.8 | 84.4 | 3/31 | 99.6 | 10 |

**Meaning.** The threshold adapts the reading to the review and keeps more includes than a fixed depth at the same mean reading.
It holds the 95% on average, not for a single review. Not in the main text of the
paper; the abstract does not mention thresholds (user, 2026-12-23).

## 100. Recall by reading depth: is WSS@95% a fair proxy? (2026-12-23)

**Why.** A review of the paper: the cutoff of WSS@95% is not visible to a reviewer. User: no threshold is needed, the metric is
a proxy for how much a reviewer has covered when they stop earlier. Checked against the baselines.

**Run.** `scripts/recall_by_depth.py` -> `results/test_all/recall_by_depth.csv`. 31 test reviews, abstract-level labels, macro,
cached scores (nothing re-scored), 0.8B: mean of 3 seeds. Last column: share read until 95% recall.

| Recall after the top | 5% | 10% | 15% | 20% | 25% | 30% | 40% | 50% | Read for 95% |
|---|---|---|---|---|---|---|---|---|---|
| PicoJev-0.8B | 63.0 | 76.9 | 83.3 | 88.2 | 91.2 | 93.7 | 96.3 | 98.4 | 21.8 |
| PicoJev-4B | 65.6 | 80.4 | 86.5 | 90.3 | 92.7 | 94.7 | 96.9 | 98.9 | 18.5 |
| PicoJev-9B | 68.1 | 78.9 | 86.5 | 90.7 | 92.8 | 94.6 | 97.2 | 98.8 | 18.4 |
| LGAR | 64.2 | 76.2 | 84.3 | 88.5 | 90.8 | 92.2 | 94.3 | 96.3 | 26.1 |
| Jev | 59.1 | 74.7 | 80.0 | 84.8 | 88.6 | 91.1 | 95.7 | 97.7 | 30.1 |

**Meaning.** The proxy holds for the 4B and 9B: more includes than LGAR and Jev at every depth, although not every single
difference has a CI above 0 (9B - LGAR at 20%: +2.2 [0.2, 5.1]; at 15%: +2.1 [-0.4, 5.1]). The 0.8B is ahead of Jev at every
depth but level with LGAR up to 25% (-1.2 to +0.7) and ahead from 30%. No significance tests; not in the paper (user, 2026-12-23).
The abstract now states the share read until 95% recall (22 / 18% against 26 / 30%), the same numbers as before turned around.
