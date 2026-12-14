# Paper notes

Working notes for the ACL paper on decision models for title/abstract screening. Experiments and their
results stay in [FINDINGS.md](../FINDINGS.md); this file collects what the paper will say, the related work
it compares against, and decisions about framing. Newest decisions at the top of each section.

## Framing

- **Title (2026-11-30, user):** "Small Decision Models for Medical Systematic Review Screening at Scale" ("Medical":
  all training and test reviews are Cochrane health-care reviews). Earlier working title (2026-11-25):
  "Small Decision Models for Systematic Review Screening at Scale" (variant:
  "Small Decision Models for Title and Abstract Screening at Scale"). "At scale" holds without phase 5
  (throughput, entry 21); "at PubMed Scale" only if the search without a Boolean query works. Open: a
  catch phrase prefix (favourite "Probability, Not Prose:") or a model name if we release the models.
- **Positioning:** Matsui & Takaesu 2026 `[matsui2026jev]` give first evidence (2 reviews) that a decision model
  (Jev) screens as well as generative LLMs at a fraction of the cost. We go further: a standard benchmark,
  small open fine-tuned models, and throughput for PubMed-scale screening.
- **Topic:** small, open decision models (typed question in, probability out) for title/abstract screening
  of systematic reviews, compared with LLM pipelines and classical rankers.
- **Role of the Jev input analysis (FINDINGS entries 1–8):** preparation for fine-tuning, i.e. finding which
  review information the trained models should get. Not a contribution on its own; at most a section or
  appendix on input information.
- Candidate contributions (to decide):
  1. Which review information a decision model needs (review abstract > structured criteria; outcome
     criteria hurt).
  2. Training data: Cochrane distant supervision (final-decision labels at scale) plus a short stage 2 on
     abstract-level labels (CLEF 2018 DTA); the data ablation shows each source's role and that SYNERGY+ is
     redundant (entries 17–19, 25, 29).
  3. Efficiency: 0.8B slot-readout model at ~256 records/s, PubMed-scale screening (entry 21).
  4. Evaluation at both label levels, with thresholds fixed in advance (leave-one-review-out).

  5. Keywordless search: the small model is cheap enough to screen all of PubMed for a review, without a
     Boolean query (see "Experiment: search without a Boolean query").

## Plan

Status 2026-11-22. Phases run in order; each ends with a fixed artefact so later phases cannot change it.

**Phase 1: Freeze the development protocol** (no GPU)
- [ ] Val = 17 CLEF TAR 2019 Intervention train reviews; test = 20 test reviews, touched only in phase 4.
- [ ] One evaluation script for every system (same records, tie-breaking, both label levels, per-review output).
- [ ] Write the decision log below as the paper's "Model development" section; mark every decision that
      rests on one seed.

**Phase 2: Confirm the development decisions on val** (3 seeds each, one factor at a time)
- [ ] Input: redo the review-information choice on val with the trained model (criteria vs review abstract
      without results); training data rendered with the same input.
- [x] Training data ablation, 0.8B, 3 seeds (entry 29, 2026-11-24): DTA only / SYNERGY+ → DTA / Cochrane → DTA /
      SYNERGY+ + Cochrane → DTA. Result: Cochrane → DTA.
- [ ] Confirm the data recipe at 9B: Cochrane → DTA vs the existing SYNERGY+ + Cochrane → DTA 9B (open question 33).
- [ ] Ablation ladder for the final recipe, each step 3 seeds, last checkpoint (see decision log):
      Cochrane → + DTA stage 2 → + review-first slot readout → + chosen input (distillation step dropped 2026-11-25). (Ladder before
      2026-11-24 started from SYNERGY+ only.)
- [ ] Slot model from base Qwen3.5-0.8B (separates OneJev pretraining from the readout change).
- [ ] OneJev 1.6 vs OneJev 1.0 as start weights (0.8B, release recipe, 3 seeds + zero-shot; `runs/onejev16-check.sh`,
      started 2026-11-25). Drop-in (identical config, tokenizer, template, tensor shapes). Decision Index public
      0.8B: 22.0 (1.0) → 48.8 (1.6), but 1.6 adds unreleased "training splits of public decision datasets" (1.0's
      data is public), so contamination with CLEF/Cochrane cannot be audited. **Decided 2026-11-25 (user): stay on
      OneJev 1.0 whatever the check shows**; the check is information only (e.g. a footnote or future work).
- [x] Stage-2 ratio 1:1 vs 1:3 (FINDINGS entry 33, 3 seeds): no ranking gain, worse calibration level. Keep 1:3.
- [ ] Stage 2 at the natural include share (148k rows; `runs/dta-natural.sh`, started 2026-11-25), scored at step
      120 and at the end; compare ranking and calibration with 1:3 and with a prior-corrected 1:3.
- [x] **Closed for the final models (checked 2026-11-28):** the final rows (`data/release/rows/{cochrane,dta}`, rebuilt
      2026-11-26 13:27 by 1_data with the guard) share no record ID and no review ID with val, test or test_other
      (0 of 166,609 and 0 of 14,238 rows); every runs/final model is trained on them. Original note:
      **Leakage gap in the release stage-2 rows (found 2026-11-25):** `data/release/rows/dta` was built on 24 Nov,
      before `test_other` (the other 11 CLEF 2019 test reviews) joined the leakage guard on 25 Nov. It holds 92 rows
      (35 includes) that are papers of those 11 reviews (90 of 92 listed in
      `results/leakage_clef2019_other/shared_papers.tsv`). Intervention val/test are not affected. Every current
      Cochrane → DTA model (0.8B seeds 1–3, 4B, 9B) has seen them: rebuild the DTA rows and retrain stage 2 before
      scoring the 11-review generalisation table.
      **Stage 1 too (checked 2026-11-26):** `data/release/rows/cochrane/train.jsonl` (24 Nov 18:14) predates the
      guarded `release/labels/cochrane_records.tsv` (25 Nov 14:01) and still holds the 478 shared rows (213 label 1);
      every release stage-1 run started after it was built (25 Nov 02:20 onwards) from these rows. A clean
      11-review table needs stage 1 and stage 2 retrained. The stage-2 overlap alone would match the CLEF setup
      (official training topics, papers recur across related DTA topics); the stage-1 overlap is our own Cochrane
      data and has no such argument.
- [ ] 4B and 9B with the same final recipe (9B = quality ceiling; decision 2026-11-25).
- [ ] **CLEF TAR only at matched steps (user, 2026-11-28; val only, no test).** 0.8B, 3 seeds: base → DTA 1:1 rows
      for 2,600 steps (= the two-stage total) vs the final Cochrane → DTA, plus 1 epoch on the same rows.
      `runs/clef-only.sh` (queued 2026-11-28 13:52 CET, ~6 h once both GPUs are free); placeholder in
      appendix.tex `app:clef-only` and one sentence in method.tex "Cochrane pretraining" (`[not]`), to fill from
      `runs/clef-only.compare.txt` + a FINDINGS entry.
- [x] Untuned OneJev asked zero-shot at each size, as the base line for the fine-tuning (Dinzinger et al.: up to 9B,
      decision fine-tuning added nothing over the untuned model on TREC DL/BEIR). **Done 2026-11-28 (FINDINGS 41):**
      all three sizes, release input, vLLM, val + test + test_other, test scored once. Test MAP abs untrained /
      fine-tuned: 0.8B 20.7 / 59.1, 4B 45.9 / 65.4, 9B 54.1 / 68.2. The earlier 9B WSS@95 abs oddity (untuned 75.1 >
      fine-tuned 59.0, old recipe) is gone with the final recipe (val 75.3 < 83.3). In paper/results.tex
      (tab:main) and the Pareto figure.
- [ ] Freeze: final 0.8B and 4B configuration and checkpoints, written here with date and run names.

**Phase 3: Baselines** (see "Baselines"; can run in parallel with phase 2)
- [ ] Must-have baselines on val and test with per-review scores.
- [ ] **Why a decision model and not a reranker (added 2026-11-25; open, not in method.tex yet).** Reviewers will
      cite Dinzinger et al. `[dinzinger2026systemone]`; its abstract (checked 2026-11-25): reranker fine-tuning beats
      decision fine-tuning by 5–29 nDCG@10 at 0.6B–9B; "up to 9B, decision fine-tuning adds nothing over simply asking
      the untuned model"; the calibration advantage depends on the question, and at a fixed threshold the reranker
      fine-tune still keeps the better passages. So "decision models are pretrained, hence better" is not supported.
      Our evidence so far (val, MAP abs): new head on Qwen3.5-4B untrained 7.1 (entry 10), OneJev untuned 0.8B 20.5 /
      9B 54.8 (entries 21, 22), MedCPT cross-encoder zero-shot 25.7 (entry 27). Controls, in this order:
      1. Qwen3-Reranker 0.6B / 4B zero-shot on val (Baselines "must"; weights = large download, schedule at night).
      2. Qwen3-Reranker 0.6B fine-tuned with our recipe (Cochrane → CLEF 2018), 3 seeds (~3 × 2.6 GPU-h): the
         equal-size, equal-data control that answers Dinzinger on our task.
      3. Our recipe from base Qwen3.5-0.8B (phase 2 item): separates OneJev's decision pretraining.
      Then write a short "Why a decision model" paragraph in method.tex §Decision model. Defensible without the
      controls: we are architecturally a pointwise cross-encoder (yes/no readout like monoT5); the difference is the
      start weights, loss (CE + Brier) and input format; the criteria (median ~2,400 characters on val) suit a decision
      question more than a short query, and BERT-size rerankers truncate them (MedCPT cuts 14 of 20 test reviews at
      512 tokens); the choice follows the research question (do small open decision models screen?), not a claim of
      superiority; calibration is measured, not assumed. Draft (rewrite once the controls are in; the last sentence
      holds only if control 2 is run): "Architecturally, our model is a pointwise cross-encoder like monoT5: it reads
      the criteria and the record together and returns one score. What differs is the starting point. Rerankers are
      trained to score a passage against a short query; screening asks whether a record meets several sections of
      eligibility criteria, which is closer to the typed questions decision models are trained on. We do not claim
      this makes a better ranker: on general retrieval, reranker fine-tuning beats decision fine-tuning up to 9B, and
      decision pretraining adds little over the untuned model. We therefore compare with zero-shot and fine-tuned
      rerankers on the same records and measure, rather than assume, how well the probabilities are calibrated."

**Phase 4: Test, once**
- [ ] Frozen models on the 20 test reviews, both label levels; thresholds set leave-one-review-out.
- [ ] Same frozen models on the other 11 CLEF TAR 2019 test reviews (DTA/qualitative/prognosis), after the leakage
      check (`scripts/leakage_clef2019_other.py`) is clean or its overlaps are guarded in training.
- [ ] Generalisation: other CLEF TAR 2019 review types if the scope decision says so. (SYNERGY+ test split dropped
      2026-11-24; SYNERGY only as an appendix comparison with LGAR.)

**Phase 5: Search without a Boolean query** (design below)
- [ ] Before phase 2 ends: reserve held-out Cochrane reviews (not trained on) for this experiment.
- [ ] PMIDs of included/excluded studies for val/test reviews; reachability analysis on val.
- [ ] Pilot retrieval + expansion on one val review, then the 20 test reviews and the held-out reviews.

**Phase 6: Write.** Efficiency table, error analysis (missed includes), limitations.
- [ ] Overview of medical topics per split (added 2026-11-25): Cochrane pretraining (3,436), CLEF TAR 2018 training
      topics (36), val (17), test (20 Intervention + 11 other types). Shows what the models were trained on and
      whether the test topics are covered by the training topics (or new), which supports the generalisation and
      leakage discussion. Source: the Cochrane review group named on each review's page (e.g. "Cochrane Pregnancy
      and Childbirth Group" in `data/raw/cochrane_html/html/`); CLEF 2019 val/test pages still to fetch if not cached.
      Alternative grouping: Chan et al.'s 51 topic areas `[chan2025comprehensive]` or the Cochrane Library topic
      tree, if review groups are too fine (about 50) or too coarse. Form: a table or bar chart in the appendix, one
      sentence in the data section. No GPU; check whether every review has a group before deciding the grouping.

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-14 | **Limitations rewritten: four short paragraphs instead of one (user: "improve the limitations and make it more concise look at limitations from related work as well do not mention the criteria source now"; committed on the user's go); not compiled.** (1) Few test reviews: 31 reviews, 11 not intervention, the CI example, no significance possible in the DTA, qualitative and prognosis columns. (2) One source: trained and tested on Cochrane reviews and PubMed records; other fields and sources only in app:synergy. (3) Retrospective evaluation: agreement with the review authors' decisions, no use in a running review; records outside the Boolean search are labelled only if the review found them; the expert assessment judges 50 records for one register; no stopping rule. (4) Pretraining data: our leakage removal covers only our training data; the base models, Jev and the LLM of LGAR may have seen the test reviews; the gain over the base models is not affected. Cut: the sentence on MAP with few includes and its single-include example (content level, now appendix only), "We report TNR@95% and WSS@95% ...", "These columns describe the reviews we have". Not mentioned (user): that the criteria come from the published review, not the protocol. About 200 words (was 175) | The section had one limitation. The limitations that the closest work states about itself, read on 2026-12-14: medical domain only and data contamination (LGAR, Limitations), one clinical area and cutoffs found on the evaluation data (Matsui and Takaesu), retrospective study and convenience sample (Tran et al., Cao et al.), few reviews per category (Akinseloyin et al.), variation between reviews (Sanghera et al., Chan et al.). Left out because they do not apply or are covered elsewhere: bias amplification (LGAR), prompt sensitivity (input variants are in app:inputs), labels of the full-text stage (we use abstract-level labels). No work is cited in the section, so no evidence file |
| 2026-12-14 | **Table tab:synergy gets a MAP column (user: "in table 12 should we add a map column?", then "yes compute map and add the column"); not yet confirmed, not committed, not compiled.** MAP before WSS@95% as in the other tables. For the ASReview runs MAP is the average precision of the published screening order with the two start records first (the convention of the WSS@95% column, in their favour: 4 to 6 points above removing the start records), median over the ten runs, best of three chosen per metric; conventions fixed before the values were computed (FINDINGS 78). app:synergy: one sentence on how MAP is computed for their runs, with `kanoulas2019clef` (CLEF TAR scored active-learning submissions by average precision; evidence file updated), the MAP differences to the per-review best (0.8B −3.4, p .70; 4B +10.0, p .04; 9B +10.6, p .02) and the caveat that MAP weights the first records, where active learning has seen only its two start labels. The Holm family of the table grows from 3 to 6 tests (rule of the row "One rule for the Holm corrections"): WSS@95% p-values in the text .03 / .76 / .28 become .04 / .76 / .41, same conclusions. Discussion sentence ("PicoJev-9B is on par with published active-learning runs") left as it is: true for WSS@95% and the weaker claim | MAP is the first metric of every other table, and the column shows the fine-tuning gain outside Cochrane; average precision on active-learning orders has precedent in CLEF TAR; the caveat is stated so the metric is not read as a like-for-like advantage |
| 2026-12-14 | **Five appendix captions get back the legend the float needs (user: "when we reduced the table and figure captions i think we overdid it some of them are really short now"); not yet confirmed, not committed, not compiled.** Only captions shortened by the agent in paper commit a0e3e0a, and no clause the user cut on Overleaf. tab:screen3: "A model that follows the statement scores high under Include and low under Exclude." tab:synergy: "best of three: the best of the three on each review". tab:title: what the last row is (PicoJev-0.8B, not retrained, title as the first line of the criteria). tab:qa: back to the user's Overleaf wording of the same day ("combined by their mean", "with the same questions, as published (not rerun), abstract level only"). tab:reranker: "zero-shot and fine-tuned with our recipe and data", content level on 28 reviews. Main-text captions (fig:pareto, tab:data, tab:main, tab:subtask1, fig:search-venn) unchanged: they are at or near the user's own versions and every added line counts against the page limit. Amends the rule of the row "Captions kept as short as necessary": the legend includes how to read a row or column that the float does not explain itself | Without these clauses the reader has to find the paragraph to read the table (which row is the title-as-text variant, what "best of three" is, why the content-level cells cover fewer reviews); the appendix has no page limit |
| 2026-12-14 | **"Study-based register" explained where Section 6 introduces it (user: "i am not sure if all readers would now what a study based register is"); not committed.** One sentence after the first mention: "Such a register keeps one record per study and links all reports of the study to it" with `shokraneh2017studybased` (new bib entry and evidence file). The third contribution bullet of the Introduction says "a curated register of studies" instead of the term, so the term first appears next to its explanation. Same sentence, second half (user: "the readers should know that the task of screening for a review or a study based register is interchangable"): "filling it is the same task as in a review, screening the records of a search for eligible studies", same citation. Costs about two lines against the page limit | NLP readers do not know the term or that a register is filled by the screening a review needs, which is why the pipeline applies to it unchanged, and the next sentence ("20,848 studies, 7,450 of them with a report in PubMed") depends on the difference between a study and its reports |
| 2026-12-14 | **Expert assessment: the register is not maintained by the two experts alone (user: "it is not only these two but they use and partly maintain it"); not yet confirmed, not committed.** Section 6: "a study-based register on schizophrenia" without "that is maintained by two medical experts"; the experts are introduced where they judge ("Two medical experts who work with the register independently judge these 50 records"; user: "partly maintain" is useless information for the reader); the criteria are optimized "on past title and abstract decisions for the register" (was "the experts' past ... decisions"). Open: whose past decisions these are (the two experts' or all maintainers'). Corrects the wording of the 2026-12-11 row ("Two medical experts who maintain a study-based register") | The paper must not overstate the experts' role |
| 2026-12-14 | **Redundant sentences dropped across Sections 2 to 6 (user: "isnt there anything else we can cut?", then "do not move stuff to appendix. only drop redundant stuf", then "can we save some space in section 6?"); not yet confirmed, not committed, not compiled.** Nothing moved to the appendix; each cut repeats something that stays in the main text. About 1,900 characters on top of the row below (2,720 in all against an overflow of about 800). Related Work: "At that cost per record they are run on the few thousand records ..." (Introduction, paragraph 2); the "Thus, although decision models look promising ..." sentence folded into "... two other medical tasks, but to our knowledge not for title and abstract screening"; "These lists hold content-level decisions, so they only approximate abstract-level ones" (Introduction) reduced to "content-level labels". Method: the active-learning sentence of the opening (Related Work and Discussion paragraph 5 keep the pointer to app:synergy); "that read the answer at the last token, so inference engines such as vLLM can leverage prompt prefix caching" (said twice more in the next paragraph and in Implementation details); "We call the model we fine-tune PicoJev" (Introduction); "as the 71 CLEF TAR training reviews are. We take the additional data from Cochrane reviews" (opening of the subsection); CLEF TAR paragraph starts at the split (92 development and 31 test reviews, both label levels and the Boolean search are in Related Work and Setup); the two "No leakage" sentences are one; typo "a intermediate training stage training on" fixed. Setup: "CLEF TAR labels each record with both ..." and "Content-level decisions are made on the full texts, which CLEF TAR does not release" (the second clause was the only place that said the full texts are not released); LGAR "reports the highest MAP ..." (Related Work); "Ablations are evaluated on the validation reviews" (Benchmark paragraph). Results: the prices per 1,000 records (same information as the totals one paragraph above). Section 6: "The search thus needs no Boolean query, only its date range"; MedCPT named once; "embedded with the same encoder"; "MAP rises from 17.5 to 42.4 and 50.9" (in tab:subtask1); "as totals over the 20 intervention test reviews" and "(top 50,000 per review)"; "With the fixed thresholds" and "The human effort thus stays smaller" merged away; "The Subtask 1 labels can only confirm studies that a review already found" (Labels paragraph). Discussion paragraph 3: the timings of one dense search (3 and 26 minutes) are back, since they appear nowhere else. Captions untouched; the expert-assessment protocol untouched (nothing in it is repeated) | The user wants the length to come from repetition, not from moving content out of the main text |
| 2026-12-14 | **Conclusion rewritten and Discussion trimmed for the page limit (user: "the paper is still to long by" the Conclusion from "Screening the test set takes PicoJev-0.8B about ..." on, about 800 characters; then "also create new conclusion"); not yet confirmed, not committed, not compiled (no LaTeX on the server).** Conclusion 204 to 110 words, five sentences: two-stage recipe; PicoJev-0.8B on par with the LLM pipeline and the proprietary decision model "at a fraction of their cost", PicoJev-9B significantly better at the abstract level; screening beyond the Boolean query finds includes it did not retrieve; future work in one sentence (judging the records found there, thresholds per review, full texts: the first three points of "Future work: notes for the paper"); the closing sentence of 2026-12-11 unchanged. Gone from the Conclusion: the cost figures (US$0.22 / 5 / 53; in Results "Speed and cost"), the dense-search sentence and the two open questions in full (both are in Discussion paragraphs 4 and 5, directly above). Discussion: (1) paragraph 1 loses "What the decision format adds is that the model follows the question ..." (Results, "Effect of fine-tuning", says it with the experiment); (2) paragraph 2: the two title sentences are one ("helps PicoJev-0.8B but not PicoJev-9B"); (3) paragraph 3: "cost does not decide between the sizes" and the derived timings of one dense search (3 and 26 minutes) dropped, PubMed 38 against about 350 GPU hours kept. Saved about 890 characters in all. No explicit research questions added (user asked whether ACL needs them): the three contribution bullets of the Introduction do this job | The overflow was almost exactly the part of the Conclusion that repeated Discussion paragraphs 4 and 5 and the cost numbers of Results; every sentence cut from the Discussion has its content in Results. If it is still over after compiling: next cut is "and find includes it did not retrieve" (Conclusion). Open: the expert assessment is named in contribution 3 and in the Discussion ("is a first step") without a result |
| 2026-12-14 | **Discussion paragraph 5 weakened and halved (user: "is it fine that the synergy is only referred in the discussion without a part in methods or results?", then "propose a weakened discussions paragraph since i need to save space", "yes commit it").** Heading "Thresholds depend on the review." (was "Ranking needs no labels of the review; stopping may."); 202 to 102 words. Order: fixed threshold in the search experiment (about 93%, 8 to 9 of 20 reviews below 95%), the per-review score at 95% recall (PicoJev-9B, 0.02 to 0.96, 31 test reviews), "Labels of the review at hand could set this threshold", and active learning as the closing sentence only: "For the ranking itself they seem less needed: on SYNERGY+, PicoJev-9B is on par with published active-learning runs, which use such labels (Appendix app:synergy)." Gone: the 4B and 0.8B statements, "more work than each of the three configurations", "we leave this to future work". Supersedes the paragraph 5 part of the row below; its open points (a) to (c) still hold. Not chosen: two or three sentences on the SYNERGY+ comparison in Results (about 60 words; the paper is over the page limit) | SYNERGY+ appears in the main text only as a pointer (Method, Related Work), so a paragraph heading must not rest on it: reviewers need not read the appendix. The heading now rests on numbers of the paragraph itself, and the active-learning sentence claims only what app:synergy supports at its weakest ("on par": 9B vs the per-review best of three, +3.9, Holm p .28) |
| 2026-12-14 | **Discussion after the user's Overleaf cuts (paper commits 7f82202, 8847ab6; user: "check the changes i made to the paper and further improve the discussions section"); not yet confirmed, not committed.** The user cut every source comment, most cross-references and most numbers from paragraphs 1 to 4; these cuts stay (no number or pointer they removed is back; provenance is in this row and the row below, not in the .tex). Corrected in their text: (1) paragraph 2 said PicoJev outperforms the system of Akinseloyin et al. also with their questions; app:qa supports only "at least on par" (significant only for the 9B on WSS@95%), and "significantly ahead" with all criteria in one question (MAP +14.0 / +19.0 / +21.1). (2) "The smallest model struggles with the long criteria" and "the title is only a form of communicating with less capable models" are interpretations (no experiment varies the criteria length), now marked with "seems"; what is tested: title +4.2 MAP at 0.8B, +0.6 at 9B on val (app:title). (3) Paragraph 4: the first sentence had lost the dense search (fewer records and more includes hold for the dense candidates, not for scoring with PicoJev as such), and "Until they are judged" had lost its antecedent; one sentence without numbers restores it ("Most of the records it selects outside the Boolean search have no relevance judgement"). (4) Typos; "38 GPU hours against about 350". **Paragraph 5 rewritten after the user's TODO** ("i dont like this paragraph. make it more like 'we comared it against active learning and active learning adds nothing in ranking qulaity (picojev is better at zeroshot already) however labeled items might be helpful to derive thresholds since the thresholds are highly revew dependent'"): heading "Ranking needs no labels of the review; stopping may."; the active-learning comparison of app:synergy as stated there (9B above each of the three configurations on average and on par with the per-review best, 4B on par, 0.8B behind); the spread of the per-review score at 95% abstract-level recall, PicoJev-9B, 31 test reviews, Boolean search records: 0.017 to 0.962 (FINDINGS 66, figure-replaced note; `results/test_all/threshold95_per_review.csv`; new in the paper, the figure fig:threshold95 was removed on 2026-12-14); the fixed threshold in the search experiment (about 93%, 8 to 9 of 20 reviews below 95%; `results/dense_search/cont_per_review.csv`, recomputed today); "the first records that a reviewer labels could set the threshold" as future work, not tested. Gone from the Discussion: the 17-of-120 sentence (app:errors is no longer referenced from the main text) and the citation suntoyo2026stopping (its rule stops on the model's own rejections, not on labels). Open: (a) "about 93%" and "8 to 9 of 20" are stated only in the Discussion, search.tex does not give them; (b) dinzinger2026systemone is no longer cited anywhere; (c) the expert-assessment sentence is still a placeholder. Not compiled (no LaTeX on the server); labels checked by grep | The user's version was shorter and reads better, but three sentences no longer matched the appendix or had lost the words they depended on. The new paragraph 5 keeps the decision of 2026-11-24 (active learning is a different setting, not a weaker method): it claims equal ranking quality only for the 4B and 9B, only for WSS@95% on SYNERGY+ and only against the published SVM runs, and gives the review's labels a role where a fixed threshold fails. Defended by: app:synergy (Holm p .03 / .76 / .28), FINDINGS 58, 66, 67; evidence files akinseloyin2024qa, suntoyo2026stopping, dinzinger2026systemone updated |
| 2026-12-14 | **Discussion rewritten around five claims; the criteria point added (user: "the current version is just a placeholder", "propose a better structure", "also add that a well defined selection criteria is more valuable which is also available at protocol stage already. no need for engineering questions or using review title or abstract").** Paragraphs: (1) small models lack task knowledge, not capacity; (2) the selection criteria are enough; (3) size is a cost question only at scale; (4) beyond the Boolean query, retrieval sets the limit; (5) a ranking is not yet a stopping decision. Gone from the Discussion: "Where the small model falls short" (its use folded into (3); the DTA sentence dropped, sciurti2026compact no longer cited in the main text), the cascade sentences, and "cannot fail to answer", which moved to Method "Decision model" (delgado2025transforming, madeyski2026llm4screenlit). Label levels: one sentence in (3) and the 17-of-120 count in (5); review types: none (user asked; see Why). New numbers, derived from the rec/s of tab:main and not elsewhere in the paper: 50,000 candidates take the 0.8B about 3 min and the 9B about 26; all of PubMed about 350 GPU hours for the 9B. Open: (a) per-criterion vs one question (13 to 17 MAP points, tab:qa vs tab:main) is a difference of table values, not tested; (b) the criteria are those of the published reviews, not of protocols (E9 not run); (c) no performance claim about the review abstract: it was never tested with PicoJev, and the zero-shot Jev results favour it (FINDINGS 2-5, chosen on test), so the text only says the criteria exist before the review has an abstract; (d) the title helps the 0.8B (+4.2 on val), so "no need for the title" is claimed for the 9B only; (e) expert-assessment sentence is a placeholder. Added the same day (user: "yes add the subtask 1 sentence"): paragraph 4 ends by recommending Subtask 1 as a benchmark alongside Subtask 2, argued with what Subtask 2 scores and the headroom of tab:subtask1, not with saturation, and with the caveat that its labels measure recall only. Then (user: "we can speculate about why the subtask 1 was not evaluated"): one sentence, marked "We suspect", that cost is one reason for the little use since 2019 and is fading: the one million candidates of our experiment cost about US$640 with LGAR and about US$3 with PicoJev-0.8B at the per-record prices of the Results (derived; LGAR not run on them). The overview gives no reason for the missing runs and the two later studies searched PubMed with lexical retrieval, so cost is offered as one reason, not the reason. Then (user: "the fail to answer thing is not really interesting"): the sentence moved to Method is dropped again; delgado2025transforming and madeyski2026llm4screenlit are no longer cited in the main text. The placeholder version is commented out at the end of discussion.tex. Not compiled; labels and citations checked by script. | The placeholder repeated the Results ("Effect of fine-tuning") and Section 6; the new paragraphs each give an interpretation or an implication and end on the two open questions of the Conclusion. Review types stay out because the Limitations say the DTA, qualitative and prognosis columns cannot confirm a difference. Defended by: results.tex, search.tex, app:clef-only, app:reranker, app:qa, app:title, app:errors, tab:main-content; the evidence files of the four citations updated. |
| 2026-12-14 | **Table tab:synergy: median column dropped (user).** One row per system and one column, the mean over the 23 reviews; the caption says "mean over the 23 SYNERGY+ test reviews". The medians stay in a comment above the table. A grid layout (sizes and representations as columns) to fill the column width was tried and dropped the same day (user: confusing) | The text and its tests use only the mean differences; the median was there because the SYNERGY+ authors summarise by it (their Table 5), but their numbers are not comparable with ours anyway (other WSS@95% formula, 114 reviews). A narrow table is clearer than a compact one that has to be decoded |
| 2026-12-14 | **Captions kept as short as necessary (user: captions too verbose; cuts made on Overleaf had grown back).** A caption says what the float shows, its data and label level, and the legend of symbols and abbreviations the float does not explain itself; nothing else. 16 of the 19 captions shortened (all but the two shortest and fig:search-venn, the user's text of the same day); the 19 together go from 934 to 465 words. "In percent" is said once (Setup, Metrics), not in captions. What only a caption said moved to the body: no PicoJev model significantly worse than a baseline (Results), 10,000 bootstrap resamples (Setup, Metrics), the Holm correction over both main tables (app:content), the ablation seeds of tab:title, tab:clef-only and tab:reranker (appendix text, not the main text), and the explanation of the fig:wording example (app:dense-k). A later change to a figure or table puts new detail into the body text, not into the caption | Readers get the legend from the caption and the argument from the text; the same detail in both places was the main source of length, and captions the user had cut were lengthened again by later edits (fig:request-example, tab:auc, tab:main, fig:pareto, fig:wording, fig:dense-k, tab:title) |
| 2026-12-14 | **Expert assessment: the paper describes the rerun with the pipeline of Section 6 and PicoJev, not the pilot (user: "prepare the lists for both reviewers", "also adapt the text in the paper accordingly").** `search.tex` "Expert assessment": dense search as above (HyDE by Llama-3.3-70B, K = 50,000, records in PubMed up to 2025-01-13), PicoJev-0.8B (seed 1, named before the run) and PicoJev-9B, 30 records per model, 10 shared, 50 together, judged by both experts; reported per model as the number of its 30 records the experts would add. Lists: `runs/register_picojev/reviewer{1,2}_to_assess.{csv,json}` (not committed, they hold abstracts; `scripts/register_to_assess.py`, FINDINGS 74). Both sizes are in the text because the size was still open (2026-12-11); dropping one needs only its sentence parts. Still open, marked CONFIRM in the source: "independently" (the first expert judged 16 of the 50 in the pilot, 6 of them undecided, and sees the earlier note for these 6; the second expert gets all 50 without the first expert's decisions), how disagreements are resolved, register name, GEPA citation | The paper's claim is about its own pipeline and models; the pilot used a one-sentence query, K = 200,000 and a distilled 0.8B that the paper does not describe elsewhere, so it needed a paragraph of differences. Cost of the switch, stated in the text: the 50,000 candidates hold 35% of the register's studies with a PubMed report (pilot: 86% of 200,000), which does not affect the question of the paragraph (records the register does not hold) |
| 2026-12-14 | **One rule for the Holm corrections, stated once (user: "any way of simplifying it or making it more consistent?", then "do not reexplain it again and again").** A family is all tests of one table (Table tab:main: of one column) or, without a table, of one comparison in the text. Setup "Metrics" states the test, the rule, and that every p-value given is corrected; the captions of tab:main, tab:auc, tab:reranker and tab:subtask1 and the texts of app:roc, app:qa, app:reranker and app:synergy no longer repeat "paired randomization test, Holm-corrected over N". Adjusted to the rule: tab:auc now tests against BM25 too (18 instead of 12, marker = better than all three, same markers); PicoJev vs base model on test uses the randomization test (was the bootstrap p; all 18 Holm p .0002); the Akinseloyin comment in Results cites the 30-test family of app:qa (.0003). FINDINGS 77. Family sizes: comment in `sections/evaluation.tex` | The families already followed this rule almost everywhere, but each passage explained its own count, and two claims used a different family or test than the text implied. One paper-wide family was rejected: a few hundred tests, borderline results (reranker, p .046) would go, and every added appendix test would move every other p |
| 2026-12-14 | **Appendix: smaller points fixed and the user's two TODOs applied (user: "fix the smaller points and my two TODOs").** (1) TODO "many different holm corrections here": app:qa states the test once, one Holm correction over its 30 tests (column `p Holm 30`, FINDINGS 76; no conclusion changes). (2) TODO "too much redundant information": the SYNERGY+ WSS@95% paragraph cut to "we use Cohen's definition for every system; their code uses a different formula, which gives higher values" and merged with the set-up paragraph; the details stay in the source comment. (3) Floats `[t]` (three were `[h]`); Table tab:cochrane-funnel back to `[h]` the same day (user: "this looks weird now"): as the first float of the appendix it went to the top of the column in which the references end. (4) Error paragraph: "meaning that the abstract screening might have been overinclusive" removed (counts only, no reasons, user 2026-12-03). (5) fig:wording caption gives the ranks the text announces (dense search 758th; PicoJev-0.8B 19th to 27th, p .957 to .975; PicoJev-9B 11th, .993), replacing "0.966--0.993", which did not match the score files. (6) Wording: sentence fragment in "Criteria", "and run it on PubMed", "the query's wording", "lines 7 and 11 are true", "did not" | One correction over the larger family is stricter and simpler to state; the WSS detail is needed to reproduce the numbers, not to read the table; the other items were errors or inconsistencies found in the structure check |
| 2026-12-14 | **Appendix restructured (user: "restructure the appendix as proposed").** New order: Training data and model input (was "Cochrane training data"; request figure in its own paragraph "Request format", review-types sentence in the first paragraph) / Content-level results / Screening as classification (former appendices "ROC-AUC" and "Error analysis" merged: paragraphs ROC-AUC, Score distributions, Errors at a fixed threshold) / Input variants / Two Stage Training (the user's title) / Decision model or reranker? / SYNERGY+ / Dense search (paragraph "Query" before the prompt figure; "Why the Boolean search did not retrieve these includes" renamed "Includes outside the Boolean search"; unused label app:cochrane-lists removed). All other labels kept. The error paragraph now states the threshold rule itself (highest score at which the val reviews keep on average 95% of their abstract-level includes, 0.22 for PicoJev-9B) instead of pointing to Section 6, which states no rule. Section 6 gets a pointer to the Boolean-replay paragraph. Not done: no rule sentence at the top of the appendix, Input variants stays merged, float specifiers and wording slips untouched | Sections grouped by purpose and in the order the main text cites them: setup, further views of the main test result, ablations in the order of the Results, the other setting, search. The two classification sections shared a theme and one was a single paragraph; the dense-search section opened with a float and its replay analysis had no pointer from the main text |
| 2026-12-14 | **Binary decision-model vs reranker comparison reported on the 31 test reviews instead of the 17 val reviews (user: "rerun the Holm tests and draft the passages", then "commit").** Table tab:reranker, Appendix app:reranker "Binary screening", Results "Effect of fine-tuning" and Discussion "Training matters more than size": "ties" / "ranks as well" becomes "comes close" / "within 2 to 4 MAP points" (PicoJev − fine-tuned reranker, abstract MAP +4.1 / +2.0 / +3.2; Holm over 18: .046 / .046 / .85; WSS@95% and TNR@95% not different; FINDINGS 75; `results/reranker_ablation/markers_test.csv`, `rows_test.tex`). One sentence keeps the val tie. The three-statement comparison (Table tab:screen3) stays on val, exploratory. Open: the zero-shot Reranker-8B row is empty on test (11 reviews not scored; run not started, user to decide). Supersedes "val only" for this table (2026-12-01) and "the Discussion cites only the validation tie" (2026-12-02) | It compares frozen models, each scored once on test (FINDINGS 46, 51), and nothing in PicoJev was chosen from it, so by our own rule it belongs on test; the test scores were on disk and differ from the val tie, in PicoJev's favour. The families start from different base models, so the lead is not credited to the output format |
| 2026-12-14 | **Section 6 and its appendix use only the Subtask 1 labels (user: "we always use the subtask 1 data now"; "drop the table and rerun the replay").** Recall-vs-K figure on the Subtask 1 training labels of the val reviews (FINDINGS 72; text says K was fixed on the Boolean includes); sentence on the 267 reference-list matches removed; Table tab:cochrane-lists and its paragraph dropped; query replay rerun on the 294 Subtask 1 includes (FINDINGS 73: 212 / 49 / 33, was 202 / 53 / 39); Discussion share "about 1%" from Subtask 1; release copy uses labels/subtask1_unretrieved_candidates.tsv. | One label source across the section; the reference-list matches agree on 267 of 294 records but are our own approximation, the Subtask 1 labels are the official ones. |
| 2026-12-14 | **Model names made consistent; app:title and app:qa merged into one appendix section (user).** PicoJev / "the base model(s)" (OneJev only as name and in tables) / "the base models and PicoJev" / "the decision models" everywhere in the paper instead of "our models", "the model of the main text", "the fine-tuned/base model" (rules: section "Writing conventions: model names"); fine-tuned table rows under OneJev now read PicoJev-X (tab:reranker, tab:screen3, tab:qa, tab:synergy). New section app:inputs "Input variants" with a two-sentence lead and the subsections "Adding the review title" (app:title) and "One question per criterion" (app:qa, moved up before app:reranker); labels kept, so no \ref changes | One name per thing; the reader of an appendix no longer has to work out which model "ours" or "the main text" means. Not compiled |
| 2026-12-14 | **Per-criterion questions (app:qa) are not part of the decision-model vs reranker comparison (user).** The sentence "Our models also answer per-criterion questions they were never trained on (app:qa)" removed from the reranker paragraph of results.tex ("Effect of fine-tuning"); app:qa stays the comparison with the published QA framework and fine-tuned vs base. Rerankers on the Akinseloyin questions (FINDINGS 60) not in the paper; supersedes the 2026-12-03 proposal of one sentence in app:qa | A different question from the reranker comparison; next to the reranker sentence the line implied an advantage over the reranker that FINDINGS 60 does not show (Reranker-4B fine-tuned 45.8 vs 41.8 abstract MAP, not significant) |
| 2026-12-14 | **The user's two TODOs of paper commit 97b5962 applied; Section 6 uses one label source (user: do all three).** (1) Fixed threshold: one sentence in sec:search (rule incl. dense variant) plus the footnote with the disclosure that the rule changed after a first test evaluation (its number dropped); Appendix app:threshold (fig:threshold95, tab:threshold, BM25 fixed share) and the threshold sentences of the score distributions removed; Error analysis kept (user), pointing to sec:search. Discussion now cites the search experiment only (about 93%; 8 to 9 of 20 reviews below 95%). (2) Reranker sentence in Results: narrowed to what app:reranker tested, links app:reranker and app:qa. (3) Figure fig:search-venn and the paragraph "Records the Boolean search did not retrieve" count includes outside the Boolean search with the Subtask 1 labels instead of our reference-list matches (D-only regions 12 / 230 / 16 / 36; selected abstract-level includes 1,084 and 1,091 vs 937; 84 includes retrieved by neither search); reference-list matches stay in app:cochrane-lists (267 of 294 agree). | The user wants Figure 2 understandable without the threshold detail; one label source per section avoids mixing two sets of 294 different records; numbers from scripts/dense_cont_report.py (new columns s1_abs, s1_content in results/dense_search/cont_regions.csv), no re-scoring. |
| 2026-12-14 | **Appendix app:training (Training details) dropped (user: unnecessary, the code is released).** Its seeds paragraph repeated the implementation details; the ablation seeds (three at the smallest size, 0.6B for the reranker) went into the captions of tab:clef-only and tab:reranker, not the main text (user: how appendix experiments are run is said only in the appendix), and the reason for the 32-bit output layer (bf16 ties, FINDINGS 22) into the scoring paragraph. Training precision (bf16, fp32 LoRA weights) no longer stated; it is in the code. | Scoring precision changes the metrics for anyone reusing the adapters, so it stays in the main text; training precision does not. |
| 2026-12-11 | **The QA framework of Akinseloyin et al. is not rerun, and the paper argues it with their published per-review results (user; options offered: LGAR's rerun ranks it below LGAR, published per-review results, not reproducible as published, cost, run it).** Results "Comparison with baselines": "because its authors publish its results for each of the 31 test reviews", then PicoJev-0.8B minus published, abstract level: MAP +14.0 [9.4, 19.1], WSS@95% +14.7 [10.2, 19.4], and "Their record sets differ slightly from ours" with the pointer to app:qa. Appendix app:qa: one sentence with all three sizes (MAP +14.0 / +19.0 / +21.1, WSS@95% +14.7 / +18.0 / +18.1, at least 28 of 31 reviews, all Holm p .0001 over 3 sizes x 2 metrics). New: `results/akinseloyin_ablation/vs_published_single.csv` (`scripts/akinseloyin_ablation.py`), FINDINGS 71, evidence file updated | Their supplement (Appendix C) gives MAP and WSS@95% per review, so the paired test over reviews that we use for the rerun baselines is possible without a rerun. Limits, stated in the paper: copied numbers; record sets differ slightly (their label level is inferred, records without an abstract apparently left out); no TNR@95% and no cost; the row is not in Table tab:main, whose baselines are all rerun on the same records. Not used: LGAR's rerun with Llama-3.3-70B (45.1 MAP on the 31 reviews, still below LGAR's 50.6), which a reviewer may raise. Not compiled (no LaTeX on the server) |
| 2026-12-11 | **The user's four TODOs in Results "Speed and cost" applied (paper commit e528a5e; user: apply all four proposals).** (1) Interval on the MAP difference of the sizes, none on the speed: PicoJev-9B minus PicoJev-0.8B, abstract MAP, +7.1 [4.3, 10.4], better on 25 of 31 reviews (new family "size" in `results/test_all/paired.csv`, `scripts/test_all_report.py`; not one of the paper's Holm families, so the text does not say "significantly"). (2) How cost is compared (API fees; our GPU time at the rental price) and both footnotes moved to Setup, Metrics; the Results keep the numbers. GPU time is now the measured seconds of the scoring runs (`results/test_all/gpu_time.csv`: 289 s, 1,457 s, 2,631 s) instead of 82,421 divided by the mean rec/s, so the cost is US$0.22 / $1.09 / $1.97 (was $0.21 / $1.08 / $1.92); Conclusion updated to $0.22; "about 1/250 and 1/25" in abstract and introduction still hold (1/244, 1/24.6). (3) LGAR's US$52.61 are the OpenRouter fees only; the text now says "in API fees" and that the GPU time of monoT5-3B is excluded, with a footnote "about 1.7 GPU hours in our run, which was not tuned for speed". (4) The sentence on the QA framework of Akinseloyin et al. moved to the end of the first paragraph of "Comparison with baselines" as the pointer to Appendix app:qa; its cost half is dropped. Wording change that follows from (3): "Per 1,000 records, Jev and LGAR cost" for "this is" | (1) Speed is a measurement on fixed hardware (seeds 290.0 / 292.1 / 291.0 rec/s); across reviews it ranges from 207 to 418 with text length, and a bootstrap over reviews ([274, 309]) would read as measurement precision. (3) monoT5 was never timed: 65.5 min (20 intervention reviews, 2026-11-23) + 38.4 min (11 others, 2026-11-28) = 1.73 GPU hours from the log start and cache-file times, about US$4.70 at $2.69/h, LGAR about $57 (+9%); PyTorch fp32, batch 16, loading included, 10.7 vs 17.5 rec/s, so only an estimate, and the API fees stay as a lower bound for LGAR. 99.94% of the records share their LLM grade with another record, so the re-ranker scores practically all. (4) We did not run their system and have no cost figure for it; without the sentence app:qa was unreferenced. Open: the server's cards are the Max-Q edition, the footnote and the Runpod price name the card without "Max-Q". Not compiled (no LaTeX on the server); braces and \ref checked by script |
| 2026-12-11 | **Confidence intervals in square brackets, labelled once per paragraph (user: do we always need to write the 95%, is there an easier notation; then: note the conventions down and check the paper).** `7.6 points (95\% CI [3.3, 12.2])` at the first interval of a paragraph, bare `[lower, upper]` after it; rules in the section "Writing conventions: confidence intervals" below. Changed in the paper: all 29 intervals (results.tex, search.tex, appendix.tex, Limitations in acl_latex.tex) from "95\% CI a to b"; the definition in Evaluation; no plus sign on bounds (app:clef-only); the difference added where only two values were given (PicoJev-0.8B vs base 9B: TNR@95% $+$5.9, MAP $+$4.2, from `results/test_all/per_review.csv`); the Limitations example now gives the difference with its interval ($+$3.5 MAP points, 95% CI [$-0.9$, 8.4]). Same day (user: simplify): the sentence "tested against Jev alone, only the WSS@95% difference remains significant" is now "PicoJev-0.8B's abstract-level WSS@95% is significantly better than Jev's (by 7.6 points [3.3, 12.2]) but not than LGAR's (4.3 points [$-0.1$, 8.7])"; TNR@95% against Jev is no longer mentioned there (Holm p = 0.054). No number changed. Not compiled | Shorter to read where several intervals follow each other; the bracket form is the majority form in a sample of nine recent ACL papers, but none of them drops the label, so it is repeated per paragraph |
| 2026-12-11 | **The user's eight inline TODOs in the paper handled (user: check the todos; not yet confirmed).** (1) Setup: sentence on reviews left out of content-level evaluations moved to app:content. (2) Metrics: "We additionally evaluate it as classification" and "mainly" cut instead of moved to the Results (this supersedes the merge row below: the sentence is out again). (3) Baselines: LGAR is run as its authors propose (Llama-3.3-70B, review title, research questions, the authors' extracted criteria, monoT5-3B for equal grades); our run reproduces its published Intervention MAP 56.8. (4) Seeds paragraph moved to the new Appendix app:training; caption of Table tab:main says the 0.8B row is the mean of three seeds. (5) Training precision: bfloat16 with fp32 adapter weights (runs/final/*/args.json), stated in app:training. (6) "Near-identical title" defined in app:cochrane (equal after normalisation, truncation, or word-set Jaccard >= 0.85; scripts/cochrane_negatives.py). (7) Score-distribution claim checked and made exact (93 to 96% of the lost includes score above 0.01; "excludes peak at 0.001 or below"); scripts/class_hist_test.py writes the two new numbers. (8) Discussion TODO answered by FINDINGS 69, written as the paragraph "Abstract-only includes" in app:content | (2) Section sec:search already introduces the threshold with one sentence of result and the pointer to app:threshold, so a sentence in Metrics or Results would repeat it. (4) Without the Setup sentence the main text would not say that the 0.8B numbers are means, hence the caption. (8) In the appendix, not the Discussion, because the main text no longer reports the content level. Defended by: code and cached results for (3) to (7); evidence/jaumann2025lgar.md for (3), with Section 3.1 fragments from arXiv v2 that still need a check against the ACL PDF. Not compiled |
| 2026-12-11 | **Paper: local changes rebased onto the user's commit "Improvements" (827aba2, 15:18 CET).** Two conflicts. (1) evaluation.tex, Metrics: the user's sentence is kept ("We evaluate screening mainly as ranking ... We additionally evaluate it as classification (Appendix app:threshold). %TODO maybe move to results"), so the classification sentence that the row "Fixed threshold only as the selection rule of Section 6" below reports as cut is back in a shorter form; open, the user's TODO. (2) methods.tex: the user's new opening of the request paragraph, with the p_yes and p_no definition of the row above. Everything else of the user's commit is unchanged (abstract, Benchmark, Metrics wording, OneJev paragraph without "We chose decision models ...", training-data sentence, "At the content level the two are on par" commented out) | The user's commit is the newer text and written by hand, so it wins where both changed the same sentence. No undefined \ref after the merge (checked by script); not compiled |
| 2026-12-11 | **Method notation: p_yes and p_no defined once, from the logits (user: z_yes and p_yes inconsistent).** methods.tex, where the score is introduced: "the probabilities of the two options are the softmax over them, p_yes = σ(z_yes − z_no) and p_no = 1 − p_yes, and the score is p(include) = p_yes". The loss paragraph no longer re-defines p_yes from p(include); it only adds y_yes = y and y_no = 1 − y. Loss formula (sum form, 2026-12-04) unchanged | The score was introduced as p(include) = σ(z_yes − z_no) and renamed p_yes 55 lines later, so the same quantity had two names and the subscript appeared first on a logit and then on a probability without a link. Now every per-option quantity (z, p, y) carries the option as its index, and p(include), the name used in Evaluation and the figures, is tied to p_yes once. Not compiled |
| 2026-12-11 | **Table tab:landscape dropped from the paper (user).** `\input{sections/landscape_table}` and `\usepackage{rotating}` commented out in acl_latex.tex; the first sentence of "Baselines" in evaluation.tex ("Results of screening studies are hard to compare across papers, because they differ in reviews, metrics and label levels") cut, so the paragraph opens with "We run every baseline ourselves on the same records and score it with the same code." Kept in the repo: sections/landscape_table.tex, scripts/landscape_table.py, paper/landscape/*.json and the evidence files. Three references were cited only in the table and leave the bibliography: cohen2009crosstopic, thomas2021rct, agarwal2026carf | After the 22-study counts were cut from Related Work, only half a sentence referred to the table; it has no column for label level or for use of the evaluated review's labels, which that sentence claimed; its caption says "not a systematic sample"; 352 cells of claims about other papers for a choice (running every baseline ourselves on the same records) that needs no defence. Not compiled |
| 2026-12-11 | **Fixed threshold only as the selection rule of Section 6 (user: it does not fit the main story line).** Cut from the main text: the Results paragraph "Screening as classification" (commented out in results.tex) and the Metrics sentence that announced classification as a second evaluation view ("mainly as ranking" is now "as ranking"). Moved: the paragraph "Fixed threshold" with the label `sec:threshold-rule` and the footnote on the pooled rule, from Experimental Setup to `search.tex`, between "Pipeline" and "Labels". New there: the reason (WSS@95% and TNR@95% need the labels of the review, and most dense candidates have none), the dense variant of the rule (from the Pipeline paragraph) and one sentence of result (standard setting, PicoJev-0.8B: 94.2% of the abstract-level includes kept, 76.1% of the records removed). Footnote: "in the standard setting" added. Unchanged: Appendix app:threshold, the Discussion paragraph "Probabilities and stopping" and the open question in the Conclusion; the appendix references to `sec:threshold-rule` now point to Section 6. No number changed. | Transfer of a threshold across reviews is a different question from the story (training substitutes for size; cheap enough to screen beyond the Boolean query). The rule cannot leave the main text: outside the Boolean search there are no labels, so the counts of Section 6 (records read, includes found) need a cutoff fixed in advance. The footnote stays with the rule because those counts depend on a rule that was changed after a first test evaluation. The limitation (single reviews below 95%; 12 of 31 for the 9B) is now stated in the main text only in the Discussion, without the count, which is in the appendix. Not compiled (no LaTeX on the server); labels and references checked by script. |
| 2026-12-11 | **No Wang et al. 2022 baseline (user).** The fine-tuned BioBERT ranker is not run as a baseline; the related-work sentence stays (Wang et al. fine-tune BERT-based rankers on the CLEF TAR training reviews; LGAR reports 7 to 10 points more MAP than its replication of such a ranker). Nothing was run or downloaded | Already justified by LGAR's own comparison (jaumann2025lgar Section 5.5.4), and LGAR is a baseline of ours on the same records. A run would have been a reimplementation (no released code found, learning rate and per-subset training not stated in the paper) with an expected result of about 46 MAP on the intervention reviews, below LGAR |
| 2026-12-11 | **Related work revised (user: improve the section; not yet confirmed).** "Neural screening models" split into "Zero-shot screening" (prompted LLMs, LGAR, cost per record, decision models, Jev) and "Trained screening models" (active learning as a different setting with a pointer to app:synergy; Wang et al. 2022, BERT-based rankers fine-tuned on the CLEF TAR training reviews, with LGAR's own result of 7 to 10 points more MAP than its replication of such a ranker; Bio-SIEVE, Chan et al.; MedJev, TrialJev; the gap sentence). First heading back to "Datasets". "Search without a Boolean query" ends with what we do in that setting. Caption of Table tab:landscape says how its 22 studies were chosen (the literature search for this paper, November 2026, not a systematic sample; scripts/landscape_table.py), which answers the TODO in the section. Section grows from 489 to 574 words. Left as decided earlier: no scoping-review quote, no readout or monoT5/RankLLaMA sentence, no query-formulation or RCT-classifier work, no suntoyo2026stopping, Lagopoulos & Tsoumakas without their reranking and feedback steps | The one paragraph mixed zero-shot and trained systems, although training against size is the paper's argument; "few studies train screening models on other reviews" left out the one that does so on our benchmark (wang2022neural, known to IR reviewers, compared in LGAR); active learning was only named in Method; the search paragraph did not relate the two studies to our work. Defended by: every added claim has a verbatim excerpt (evidence/wang2022neural.md, jaumann2025lgar.md Section 5.5.4, vandeschoot2021asreview.md); LGAR's comparison is why the fine-tuned BioBERT ranker is not a baseline of ours. Not compiled; citation keys checked against custom.bib and evidence/ |
| 2026-12-11 | **Paper structure and story (user).** One line: training substitutes for size, and the resulting model is cheap enough to screen beyond the Boolean query. Method gets a subsection "Training" (sampling, one adapter through both stages, loss; from Implementation details), the reason for a decision model (from the Discussion) and the leakage paragraph after the data paragraphs. Experimental Setup gets the role of the validation reviews, ranking as the main view, and a paragraph "Fixed threshold" (rule, footnote and BM25 rule from Results; label `sec:threshold-rule`). Results: "Comparison with baselines" split from "Effect of fine-tuning"; order baselines, fine-tuning, speed and cost, classification. New Section 6 "Screening beyond the Boolean query" (`latex/sections/search.tex`, label `sec:search`): pipeline and proxy labels from the Setup, results paragraph and Venn figure from Results, plus the Subtask 1 labels and Table tab:subtask1 (FINDINGS 64, 68). Cut (commented out, not deleted): the 22-study counts in Related Work (one sentence in Baselines instead, table stays) and the Discussion paragraph "Comparing screening systems" (its last sentence closes the Conclusion). Appendices app:qa and app:synergy now referenced from the main text. Introduction: one problem (cost), headline result with Figure 1, "challenging the need for one" removed. Related Work: one sentence on the difference to Chan et al. 2025 and Bio-SIEVE. | Method and Setup were mixed (recipe under Implementation details, threshold rule defined in Results, a pipeline under Setup); the headline comparison had no paragraph of its own; the search experiment was spread over four sections. Defended by: every moved sentence is unchanged unless a `% 2026-12-11` comment says otherwise; no number changed. Not compiled (no LaTeX on the server): labels, references, citations and environments checked by script. |
| 2026-12-11 | **Wording (user).** (1) Abstract level is the primary label level: stated in Setup, abstract level first and content level in parentheses in abstract and Results. (2) "base" instead of "untrained" for the OneJev models we start from (text, Table tab:main, Figures 1 and class histogram, and the three scripts that write them; internal system names unchanged). (3) "not retrieved" instead of "missed" for what a search does not return. | (1) Avoids leading with whichever level looks better. (2) The OneJev models are pretrained. (3) The 294 listed records outside the Boolean search were found by the reviews through other sources, so "missed" overstates it. |
| 2026-12-11 | **Subtask 1 labels in the paper (user: research them).** The official CLEF TAR 2019 Subtask 1 test labels (CLEF-TAR/tar, positives only) are the Task 2 includes plus 378 abstract-level includes outside the Boolean searches; 267 of our 294 reference-list matches are among them (FINDINGS 68). Table tab:subtask1: MedCPT order against PicoJev order of the 50,000 candidates on all 20 intervention test reviews, both label levels, paired tests. The Lagopoulos & Tsoumakas numbers stay out of the main text. | Gives the search experiment judged labels outside the Boolean search, a standard metric and a baseline in its own setting. L&T: different reviews, inputs and PubMed snapshot, and numbers copied from papers go only in the related-work table (AGENTS.md). |
| 2026-12-11 | **Expert assessment planned (user); method in the paper, results pending.** Two medical experts who maintain a study-based register judge the 30 highest-ranked records that PicoJev identifies and the register does not yet hold. User decisions: no blinded comparison with another ranking, no leakage check for the register. Open, marked TODO/CONFIRM in `search.tex`: name and topic of the register, model size, whether the experts judge independently, and whether records are limited to those in PubMed before the register's last search. | Tests the one claim the CLEF data cannot: studies that a curated collection does not yet hold. Reported as a count of records the experts would add, not as a rate. |
| 2026-12-11 | **Content level out of the main table and Figure 1 (user).** Table tab:main shows the abstract level only; its content-level block is Table tab:main-content in the new Appendix app:content, with a short text on the content-level comparison (markers.csv, group All). Figure 1 has two panels (MAP and TNR@95%, abstract level) instead of four. Later the same day (user): Figure 1 is one column wide (figure, not figure*; panel titles without the label level, legend on two lines); its second panel is WSS@95% instead of TNR@95% (user: the established metric; Cohen et al. 2006, official CLEF TAR measure; TNR@95% stays in the table). Numbers and significance markers are unchanged (Holm still over the 90 comparisons of both levels per column group). `scripts/main_table_tex.py` writes one rows file per level; `scripts/test_all_report.py` draws the two panels and also writes the figure to paper/latex/figures. Defence: the abstract level is the primary label level stated in Setup, and one table per level keeps the main comparison readable; every content-level number stays in the paper. |
| 2026-12-11 | **Fixed threshold to the appendix; abstract in plain terms; Figure 1 on page 1 (user: half a page over the limit).** (1) The evaluation at the fixed threshold (measures, BM25 rule, the paragraph "Screening as classification", Figure fig:threshold95, Table tab:threshold) is the new Appendix app:threshold. The main text keeps the rule with its footnote on the pooled rule (Setup) and two sentences of result (94.2 / 98.0 / 76.1; 12 of 31 reviews below 95% for the 9B), because Section sec:search and the Discussion use the threshold; so it is moved, not dropped. (2) Abstract: instead of MAP and the threshold numbers, the share of a review's ranking a reviewer reads to find 95% of the relevant records (95 - WSS@95%, abstract level, macro over 31 reviews): PicoJev-0.8B 22%, LGAR 26%, Jev 29%, PicoJev-9B 18% (significantly less than both), and the cost ratio 1/250 and 1/25. (3) Figure 1 (one column) sits after the second paragraph of the introduction so that it floats to the top of the right column of page 1. |
| 2026-12-09 | **Threshold rule: macro instead of pooled (user); supersedes the rule of 2026-11-29 everywhere.** The fixed threshold is the highest score at which the 17 val reviews keep, on average, 95% of their abstract-level includes (`scripts/threshold_rule.py`; dense setting: unretrieved includes count as missed). BM25's fixed share is set the same way (top 82.1% instead of 84.5%). New thresholds: 0.8B 0.271 / 0.228 / 0.258, 4B 0.288, 9B 0.222 (pooled: 0.329 / 0.273 / 0.311, 0.336, 0.308); dense 0.8B 0.238 / 0.212 / 0.250, 9B 0.196. Redone from the cached scores (no new scoring): fixed_threshold_test/metrics, plot_threshold95, fixed_cutoff_bm25, class_hist_test, error_analysis, dense_search report (DENSE_SET=cont), dense_cont_report; paper: results (threshold paragraph, Figure fig:threshold95, dense section and Venn figure), discussion, abstract, appendix (tab:threshold, score distributions, error analysis). **Test evaluated a second time** with the changed rule; the paper says so in a footnote with the pooled numbers. The rule was chosen on val (all four candidates compared there: pooled, macro, mean and median of the per-review thresholds; FINDINGS 67), but after the pooled test result was known | The reported sensitivity is macro over reviews, so the threshold should target the macro mean; pooling lets the val reviews with many includes (up to 112) set the threshold, and the pooled rule misses 95% already on val (91-94%). Mean/median of the per-review thresholds are intuitive but miss further (87-91% on val), because a review above the threshold can keep at most 100% while one below can lose much more |
| 2026-12-08 | **Table tab:main markers against all five baselines (user).** ▲ = fine-tuned model significantly better than every baseline of the table (Jev, LGAR, monoT5-3B, MedCPT, BM25), ▼ = significantly worse than at least one; same randomization test, Holm over the 90 comparisons of each column group (3 sizes × 3 metrics × 2 levels × 5 baselines) instead of 36 (`scripts/test_all_report.py`, `results/test_all/markers.csv`; caption of tab:main). Result: the same 8 ▲, no ▼; largest Holm p against monoT5/MedCPT/BM25 in a marked cell 0.0009. Untrained OneJev rows are not baselines here (fine-tuned vs untrained stays its own family of 18). Checked the same day by recomputing from the raw score files with release code only (labels from the qrels): all 150 table cells of the fine-tuned, Jev and LGAR rows and all markers reproduce (BM25 per-review values from the cache, its Intervention scores are not stored) | Stronger claim than "both API systems" at no cost in markers; the larger family is stricter, so changing it after test scoring cannot add a marker |
| 2026-12-08 | **No "first results on CLEF TAR 2019 Subtask 1" claim; related work gets a paragraph "Search without a Boolean query" (user).** CLEF TAR 2019 Subtask 1 (No Boolean Search) got no runs at the lab, but two later studies used its topics: Clipa & Di Nunzio 2020 (Terrier, QE + pseudo-RF, fusion; 2018 + 2019 T1 topics merged) and Lagopoulos & Tsoumakas 2020 (arXiv; BM25 from title + objectives, LambdaMART, relevance feedback from the review's own labels; 16 of our 20 intervention test reviews). Found by a sweep of the 95 papers citing the 2019 overview (Semantic Scholar). Paragraph at the end of latex/sections/related_work.tex, bib keys clipa2020ranking, lagopoulos2020protocol, evidence files written. Our numbers in L&T's metrics on their reviews and labels (R@5000 98.1 / 98.9 vs their 72.4-82.3): FINDINGS 64, not in the paper yet | A reviewer who knows either paper would reject "first"; the two studies are the only prior results on the setting and position our search (zero-shot, neural, no labels of the review) |
| 2026-12-04 | **MedJev: scored zero-shot on val, not reported; related work cites Zhang et al.'s MedJev (user).** Reopened the 12-01 "No MedJev" for a zero-shot val check (`runs/medjev-val.sh`, `scripts/score_medjev_val.py`, `scripts/score_medjev4b_val.py`, outputs `runs/final/{medjev_0.8B,medjev_4B,qwen3.5_4B_text}/vllm/`, 17 val reviews, test not scored). Four unrelated projects share the name: Ma (junma/MedJev-Qwen3.5-0.8B@e2eb4054, clinical-variable extraction, software release without a paper, TrialJev's initialization), helloimsaif/medjev-4b-lora (4B general QA incl. PubMedQA and finance, no paper), Zhang et al. (Karl28/MedJev-4B, vision-language, arXiv 2611.20992), Simonlee (MLX 9B, no medical training). Val, abstract-level labels: Ma 0.8B MAP 7.4 / WSS@95% 24.1 (p > 0.5 for 75% of records); helloimsaif 4B 48.6 / 67.6 vs its base Qwen3.5-4B with the same prompt 45.7 / 62.3 (MAP +2.9 [-1.9, +6.8]); PubMedQA leakage of helloimsaif not checked. Zhang et al.'s and Simonlee's not scored (image model; MLX weights). Paper: related work cites zhang2026medjev (the one with a paper) instead of ma2026medjev, and says neither MedJev nor TrialJev matches screening; no MedJev numbers in the paper (the scored model is not the cited one) | Ma's MedJev is the one TrialJev uses and the one we scored, but it has no paper; the result matches TrialJev's (collapse to "eligible") and adds nothing the untrained OneJev rows do not show |
| 2026-12-04 | **Three-option task: decision model vs reranker, both asked the three options (user), fixed before scoring.** The decision models and the rerankers are trained on the same data (Table tab:reranker); the question is which is better on the three-option task. Val only (17 reviews). Rerankers (Qwen3-Reranker 0.6B zero-shot + fine-tuned seeds 1-3, 4B and 8B zero-shot + fine-tuned seed 1) are asked once per option: the tab:reranker format with the instruction "Given the selection criteria of a systematic review, judge whether this statement is true of the study record (title and abstract): {option text}", option texts exactly those of the decision model, Query = criteria, Document = record; per option the log-odds logit(yes) - logit(no), softmax over the three (`scripts/screen3_score_reranker.py`). Decision models: the 3-option scores of entry 63, unchanged. Same metrics and rankings as entry 63 (abstract level 1 - P(exclude), content level P(include); AUROC content-level vs abstract-only includes by P(include)/(P(include)+P(unclear))). Comparison per size, untrained vs zero-shot and fine-tuned vs fine-tuned (0.8B vs 0.6B, 4B vs 4B, 9B vs 8B), paired randomization test over reviews, Holm over all decision-vs-reranker tests of this comparison. Test only after this, for a design frozen afterwards | Entry 63 compared the 3-option decision model with the reranker's single binary score, two factors at once; here only the model differs: same options, same records, same training data |
| 2026-12-04 | **Per-statement AUROC for the three-option task into the appendix (user): app:screen3, Table tab:screen3.** Chosen after the reranker 3-option scores were seen (FINDINGS 63 update), so exploratory and val only, said so in the text; per model and statement the AUROC of abstract-level includes by that statement's score, mean over the 17 val reviews (`scripts/screen3_report.py` -> `results/screen3/statement_auroc.csv`). Claim: the reranker gives the same score whatever the statement says; the decision model follows it. Not yet done: statement in the Query (second wording), fixed metric and one test run | The design ranking (1 - P(exclude)) shows that the reranker fails, the per-statement view shows why; the table reads with no inverted metric |
| 2026-12-04 | **TREC Clinical Trials out of the paper (user: another topic).** Removed before commit: appendix app:trec (Table tab:trec), the TREC sentence in the discussion, the bib entry roberts2022overview. The three-option screening result (app:screen3) stands on its own and does not refer to TREC. FINDINGS 59 and results/trec_ct/ stay as records; paper/evidence/roberts2022overview.md is no longer cited | The paper is about screening; patient–trial matching is a different task |
| 2026-12-04 | **One reranker section in the appendix (user).** app:screen3 merged into app:reranker "Decision model or reranker?": message first (as good as a decision model on the binary question, but does not follow the statement; a decision model does, so it can be asked non-binary screening questions), then Setup, Binary screening (tab:reranker), Following the question (tab:screen3). Label app:screen3 removed | One argument in one place: the binary tie and the three-statement failure answer the same question |
| 2026-12-04 | **Discussion: decision models follow the question (user).** After the binary-tie sentence in "Training matters more than size": our models answer each of the three statements, the rerankers give all three the same score on val (app:reranker), so a decision model can be asked non-binary screening questions | Second half of the app:reranker message in the main text; "on the validation reviews" kept because the per-statement view is exploratory |
| 2026-12-03 | **Screening as a three-option question, val check before any training (user), fixed before scoring.** Frozen untrained and fine-tuned models (0.8B seeds 1–3, 4B, 9B), no training, the 17 val reviews only; test only for a configuration frozen afterwards. One Choice per record: include ("meets all inclusion criteria and none of the exclusion criteria") / unclear ("may meet the criteria, but its title and abstract do not give enough information to decide; the full text is needed") / exclude ("does not meet the inclusion criteria, or it meets an exclusion criterion"); state, record and readout as the binary rows (`scripts/screen3_score.py`, `runs/screen3-val.sh`). Label map: content-level include → include, abstract-only include → unclear, abstract-level exclude → exclude. Measured on the same records against each model's binary P(yes): MAP / WSS@95% / TNR@95% at the abstract level ranked by 1 − P(exclude) and at the content level by P(include); AUROC content-level vs abstract-only includes among the abstract-level includes, per review, by P(include) / (P(include) + P(unclear)) vs P(yes). Training with three classes (Cochrane excluded studies as the middle class) only after this, and only after asking | The TREC CT check (FINDINGS 59) shows a decision model's gain where a question has more than two answers; screening's own triage has three. Not TREC's options: abstract-only includes are mostly records the abstract cannot settle, not on-topic records failing a criterion (those are abstract-level excludes) |
| 2026-12-03 | **Review title: 0.8B title model as an extra row of tab:main, all sizes in appendix `app:title` (user).** Row "0.8B + title" under PicoJev (fine-tuned), not part of the significance tests (markers unchanged); one sentence in Method (input) and Results (Fine-tuning); Table tab:title (val all variants, test the two main ones). rec/s of the row pending a clean timing run (runs/timing-title.sh). FINDINGS 61. | Chosen on val: only the 0.8B gains (MAP abs +4.2 [+1.0, +8.1], content +5.2); 4B/9B no MAP gain and lower abstract WSS@95%. Test scored once before this decision but not used for it. |
| 2026-12-03 | **HF adapters checked and title adapters uploaded (user).** `josh-oo/screener-{size}` verified (fresh download, sample of 6 test reviews; FINDINGS 62); `josh-oo/screener-0.8B` stays public (user); title adapters seed 1 to private `josh-oo/screener-{size}-title`. | Byte-identical weights; score differences are vLLM run-to-run noise. |
| 2026-12-03 | **TREC CT 2022 into the paper (user): appendix `app:trec` "Where a decision model does better", Table `tab:trec`, one sentence in the Discussion; new citation roberts2022overview (evidence file).** Rows: decision models and rerankers with the eligibility instruction (main row fixed before scoring, 2026-12-01); the relevance instruction in the text; tests: paired randomization over the 50 patients, Holm over 12 (FINDINGS 59). The TREC-trained ablation stays out. Same day: the rerankers asked the Akinseloyin per-criterion questions tie with our models (FINDINGS 60, 4B; 0.6B one-seed test); not in the paper yet (proposed: one sentence in app:qa) | Table tab:reranker shows a tie on binary screening, so it does not answer "why not a reranker"; the three-way eligibility question is where a single relevance score falls short, and the setup was fixed before scoring |
| 2026-12-03 | **SYNERGY+ test split scored and compared with the published ASReview runs (user); appendix `app:synergy`, Table `tab:synergy`.** All three sizes, untrained and fine-tuned, frozen, scored once (FINDINGS 57). Comparison on the 33,001 records their runs screened (FINDINGS 58), **generous to them, strict to us (user)**: per-review median over their 10 runs plus the per-review best of their three representations; ours zero-shot, last checkpoints, 0.8B mean of 3 seeds. **One WSS@95 definition for every system (user, same day): Cohen et al. 2006 (all records, recall over all includes), not their notebook's**, which divides by the include count without the start include (5–11 points more for them; no reason given in their paper, which cites Cohen 2006). Result: fine-tuned 9B +3.9 vs the per-review best (Holm .28), 4B −1.2 (.76), 0.8B −10.1 (.03) | The split was dropped as a benchmark on 2026-11-24 (post-full-text labels, mixed domains); the dataset authors' runs are the only published results on it. Their per-review runs are a copy of their system, so appendix only, with the setting difference (labels of the review vs none) stated. Mixing two WSS definitions in one column would not be comparable |
| 2026-12-03 | **Correction: no test review has a Cochrane update after the CLEF TAR version.** Appendix paragraph "Unjudged candidates on the Cochrane reference lists" (sections/appendix.tex) no longer claims three updates from 2020–2024 (CD012069, CD009642, CD012551); our lists come from the versions published April 2018 – March 2019, and Crossref has no later version DOI for any of the 20 (FINDINGS 43 caveat rewritten). Results comments updated | The earlier claim had no source in the data; checked against the parsed pages and Crossref |
| 2026-12-03 | **Error analysis started (user): appendix draft `app:errors` (sections/appendix.tex), FINDINGS 55; one sentence in Results "Fixed threshold" (user: counts only, no claim that the reason to include is missing from the abstract, which needs domain experts). Appendix cut the same way (user, same day): counts and the four examples, no "Why" column, no explanations. Reference lists only from the review version current for CLEF TAR 2019: 29 of the 31 test reviews; CD011686 (pub3, 2024) and CD012768 (pub4, 2025) were updated later and are left out, so "excluded after full text" is 60, not 68. Same day: evaluation.tex (dense-search lower bound) said "newest version" and "the newest version can list studies that the version in CLEF TAR missed"; now "the reference lists of the review" without any version (user), the version stays in app:cochrane-lists.** Post-hoc reading of the cached test scores of the frozen fine-tuned models and Jev, nothing re-scored or chosen. Draft: counts of missed includes (9B, val-fitted threshold) by cause, plus a table of four examples: a missed include needing product knowledge (CD011977), one included for content only in the full text (CD012069), a false positive that violates a participant criterion (CD006468), and a CLEF label error (CD009069). Draft for the user to cut or keep | Phase 6 promised an error analysis of missed includes; a qualitative appendix example shows where the one-question design fails |
| 2026-12-03 | **Name: PicoJev (user).** The fine-tuned models are PicoJev-0.8B, -4B and -9B; the untrained starting points stay OneJev. Introduced in abstract, introduction and Method; used in results, discussion, conclusion, Table tab:main group headers ("PicoJev (fine-tuned)", "OneJev (untrained)"; scripts/main_table_tex.py) and the Figure 1 legend (scripts/test_all_report.py). Title (user, same day): "PicoJev: Small Decision Models for Zero-Shot Medical Literature Screening at Scale". Appendix and generic "our models" unchanged. "System One" (TypeSafe's vendor term, also in the OneJev README and Dinzinger et al.) mentioned once in Related Work where decision models are defined; "decision model" stays the paper's term. The name is explained (intro) as after PICO, on which Cochrane intervention reviews base their criteria (mckenzie2024criteria, Handbook ch. 3 Key Points and 3.1); Method notes that the four criteria sections follow PICO. DTA, qualitative and prognosis reviews use other schemes (not claimed) | A short name for the released models |
| 2026-12-03 | **Paper: speed and cost; 0.8B as a cheap baseline (user).** Results paragraph renamed "Speed and cost": GPU time for all 82,421 test records (0.8B ~5 min, 4B ~25, 9B ~45; from the rec/s of tab:main) and the fees of Jev (US$5.31, $0.06/1k records) and LGAR (US$52.61, $0.64/1k; plus monoT5-3B on a GPU), Akinseloyin's QA framework: one LLM question per criterion (5 for 30 of 31 test reviews, supplement Appendix A; not run, no published cost). Discussion (Comparing screening systems) and Conclusion: the 0.8B, on par with Jev and LGAR, proposed as a cheap baseline new systems should beat | Cost was promised in the contributions ("including the cost of screening") but only rec/s was reported. Follow-up (user, same day): Jev and LGAR were used through paid APIs, so speed is not comparable and their dollar cost is reported; our GPU time is converted at Runpod Secure Cloud on-demand US$2.69 per RTX PRO 6000 hour (www.runpod.io/pricing, accessed 2026-12-03, footnote; Community Cloud $1.69): 0.8B $0.21, 4B $1.08, 9B $1.92 for the test set. On-demand Secure Cloud chosen as the conservative (higher) rate |
| 2026-12-02 | **Published per-criterion questions saved (user): Akinseloyin et al. 2024 (`akinseloyin2024qa`), JAMIA supplement Appendix A, in `data/raw/akinseloyin2024qa/` (docx + `questions.json`, `criteria.json`, `SOURCE.md`; converter `scripts/akinseloyin_questions.py`).** 31 CLEF TAR 2019 test reviews, 154 GPT-3.5 questions (4–5 per review) from the abstract's criteria paragraph; no val review covered | Possible external question set instead of our Haiku questions (`results/critq/questions_haiku*.json`, val only). Not usable for development; only as a fixed set scored once on test with a frozen model (robustness to who writes the questions, one factor). Their aggregation is the mean over questions (Eq. 4), not the conjunction of Eq. eligible |
| 2026-12-02 | **Paper: formal task definition (user).** New Method subsection "Task" (sec:method-task) replaces the opening paragraph: criteria c = (I, E), eligibility y(s) = all inclusion and no exclusion criteria (Eq. eligible, the wording of our question), screener estimates p(include \| c, r) = P(y(s)=1 \| c, r), ranking or threshold τ, abstract- vs content-level labels, zero-shot definition (unchanged). States that the criteria text is not split into single criteria, so the model answers the conjunction in one question | Makes the probabilistic output and the question wording precise; no new claim needing a citation or experiment |
| 2026-12-02 | **Paper: cascade removed (supersedes "moved to the appendix" of the same day; user).** Gone from Figure 1 (scripts/test_all_report.py no longer draws it), the Results, the appendix and the Conclusion; one sentence in the Discussion (dense-search paragraph): a 0.8B→9B cascade screens the test reviews at about the 4B model's speed with the 9B model's MAP, not pursued since one review is cheap to screen, could matter at PubMed scale. Same edit: "API systems" replaced by "Jev and LGAR" in the text (user dislikes "API" for LGAR); appendix no longer reports the reranker test numbers or the ROC curves, so the Discussion cites only the validation tie for the reranker | Page limit; the cascade is untested where it would matter (dense search, PubMed scale) |
| 2026-12-02 | **Paper: cascade moved to the appendix, Table tab:search dropped, Conclusion drafted (user TODOs of 2026-12-02, page limit).** Results "Speed and quality": speed-quality trade-off plus one sentence on the 0.8B→9B cascade (9B MAP at 64 rec/s, faster than the 4B alone at 57); selection rule and numbers in appendix app:cascade. Dense-search results rewritten around Figure fig:search-venn (user's framing: workload vs full Boolean screening, Cochrane-listed candidates as a lower bound), with the Boolean-search model selections (300 / 220 per review) kept as the fair comparison; the 100k robustness paragraph dropped by the user. The 294 Cochrane-listed candidates are abstract-level includes (included, excluded, awaiting, ongoing lists), 106 on the included lists. sections/conclusion.tex: draft with future work | User: the cascade gain is small for the space it took; page limit |
| 2026-12-01 | **Decision model vs reranker on patient–trial matching (TREC Clinical Trials 2021/2022), fixed before any scoring (user: show that a decision model is worth having, not only a reranker).** Data: every judged (patient, trial) pair, 2021 (75 topics, 35,832 pairs: 5,570 eligible / 6,019 excluded / 24,243 not relevant) and 2022 (50 topics, 35,394: 3,939 / 3,036 / 28,419); trials from the 2021-04-27 ClinicalTrials.gov snapshot of the track; labels are the TREC assessors' (0 not relevant, 1 excluded, 2 eligible). **2021 = development** (only use: choose each reranker's instruction, see below), **2022 = test, scored once per frozen model.** No training on TREC. Framing as in screening: trial = criteria side (title, conditions, sex/age/healthy-volunteer fields, eligibility criteria text), patient = record side. Decision models (untrained `base_*_seed0`, fine-tuned 0.8B `_dta_cont` seeds 1–3, 4B, 9B): one 3-option Choice (eligible / excluded / not relevant, option texts from the TREC 2021 assessor instructions), state = trial, instructions = patient. Rerankers (Qwen3-Reranker 0.6B/4B/8B zero-shot and fine-tuned with our recipe, entry 51): model-card format, Query = trial, Document = patient, two instructions (relevance; eligibility), the better on 2021 MAIN metric per model is the one compared on 2022. Prompts > 8,192 tokens: end of the eligibility criteria cut, count reported. **Main metric:** per topic, AUROC eligible vs excluded among relevant pairs (decision: p(eligible)/(p(eligible)+p(excluded)); reranker: its score), mean over topics with both classes, paired bootstrap over topics; comparison at matched size (0.8B vs 0.6B, 4B vs 4B, 9B vs 8B), fine-tuned vs fine-tuned and untrained vs zero-shot. Secondary: AUROC relevant vs not relevant (decision 1 − p(not relevant)), NDCG@10 over judged pairs with gains 2/1/0 (decision ranks by 2 p(eligible) + p(excluded)), P@10 eligible (decision ranks by p(eligible)). Scripts: `scripts/trec_ct_rows.py`, `scripts/score_trec_ct.py`. Pilot on one 2021 topic first; full run only after the user agrees on the GPU time | A reranker returns one relevance score; the TREC labels separate patients the trial excludes from eligible ones, which a typed 3-option decision answers in one pass. Judged-pairs-only reranking (no first-stage retrieval) keeps all systems on the same pairs; NDCG on judged pairs is not comparable with official TREC runs. Choosing the reranker instruction on 2021 favours the reranker, so a decision-model advantage on 2022 is conservative. Not in the paper unless decided after the result |
| 2026-12-01 | **TREC CT: test year 2022 only, nothing chosen on 2021 (user), replaces the instruction choice above.** Every model scores the 2022 judged pairs once (`runs/trec-ct-test.sh`). Rerankers: both fixed instructions are scored and reported, none selected; **main reranker row = the eligibility instruction**, fixed by argument, not by data: it is the screening instruction (`scripts/score_baseline_vllm.py` TASK: "meets all inclusion criteria and none of the exclusion criteria") carried over to trials, and the fine-tuned rerankers were trained with it. A 2021 check (0.8B decision models, 0.6B rerankers seed 1, both instructions) was scored and looked at before this decision; its scores stay on disk (`runs/trec_ct/*/2021_scores.jsonl`) and are not used; nothing in the setup was changed after it | No tuning on any TREC data, so no development split is needed; the relevance-instruction row shows the result does not hinge on the reranker instruction |
| 2026-12-01 | **TrialJev in related work (user).** One sentence in related_work.tex "Decision models" (after the screening sentences): TrialJev (ibrahim2026trialjev, arXiv 2611.10145v1) fine-tunes open decision models on TREC CT 2021 for eligible vs excluded and reaches 80.97% accuracy at 27B on TREC 2022 vs 79.87% for a generative LLM fine-tuned on the same data. Evidence: paper/evidence/ibrahim2026trialjev.md (excerpts checked verbatim against the arXiv HTML). Their numbers are not comparable with our TREC CT check (binary task, trained on TREC 2021, pair-pooled metrics; ours three options, no TREC training, per-topic means); on the same 6,975 relevant 2022 pairs our untrained / fine-tuned 0.8B reach pooled AUROC 0.667 / 0.669-0.675 vs their MedJev-initialised 0.8B 0.786 and MedJev as released 0.562 | Closest prior work for the TREC CT check; it has no reranker comparison, so the decision-vs-reranker question stays open |
| 2026-12-01 | **TREC CT training-data ablation (user), fixed before training.** One factor: stage-2 data rows/dta vs rows/dta_trec = DTA (14,238) + 14,238 TREC CT 2021 rows (scripts/trec_ct_train_rows.py: pairs with a trial judged in 2022 removed, then all eligible 4,659 + all excluded 5,002 + 4,577 sampled not relevant, seed 0; the 3-option format we evaluate with). Same stage-1 adapters and recipe, last step, seeds 1-3. Decision 0.8B and the equal-data control Reranker-0.6B (TREC rows with the eligibility instruction, yes = eligible, the screening analogue). Measured: screening val (must not drop) and TREC 2022 once per model. Main models unchanged unless decided after the result. Run: runs/trec-ablation.sh after runs/trec-ct-test.sh (GPU 0) | TREC 2022 becomes in-domain (as TrialJev), so this measures what in-domain data adds to each format with equal data; the transfer result stays the untrained/ft rows |
| 2026-12-01 | **No MedJev (user).** MedJev adapters are neither used as an initialization nor scored zero-shot; the only addition to the training data is the TREC CT 2021 trial-matching rows of the ablation above. The started MedJev zero-shot runs were stopped before any full result (only a 50-record val pilot existed); nothing from them is reported. |
| 2026-12-01 | **PubMedQA transfer check (user): fine-tuned vs untrained, all three sizes; design fixed before any scoring.** PQA-L official 500-item test split (276 yes / 169 no / 55 maybe; github.com/pubmedqa/pubmedqa master, fetched 2026-12-01), reasoning-required setting (question + abstract sections without the conclusion). One 3-option Choice question (state and option texts as Madrid-García & Merino-Barbancho 2026, arXiv 2609.34024v4 Suppl. S2, Jev 1.13 zero-shot on the same 500 items: state {"Abstract": "HEADING: text" per section}, instructions = the PubMedQA question verbatim, options yes / no / maybe with their one-sentence descriptions; changed to theirs before any scoring, so their released per-item outputs can be compared; evidence: paper/evidence/madridgarcia2026jev.md), argmax prediction, fp32 readout of the 3 letters (`scripts/pubmedqa_rows.py`, `scripts/score_vllm_pubmedqa.py`, `runs/pubmedqa.sh`). Same frozen models as the paper tables (0.8B `_dta_cont` seeds 1–3, 4B and 9B seed 1; untrained `base_*_seed0`), scored once, no prompt tuning, the other 500 labelled items unused. Metrics: accuracy and macro-F1 (PubMedQA's), top-label ECE (10 bins), AUROC correct vs incorrect, Brier, AUROC of p(yes)/(p(yes)+p(no)) on the 445 yes/no items; paired bootstrap over items. Leakage: 12 test abstracts are training records (9 Cochrane stage 1, 3 DTA stage 2), as screening records only (no QA label); all 500 scored, metrics also without them. OneJev's own pretraining data is not checked for PubMedQA. Not in the paper unless the user decides so after the result | Tests whether the screening fine-tuning transfers to (or harms) another biomedical decision task. Prior work evaluates decision models on PubMedQA only zero-shot (Jev 1.13, preprints, not yet read or cited); none fine-tunes. Choice with 3 options keeps the official task and metric; trained models only saw 2-option Noul questions, so the format itself is part of the transfer |
| 2026-12-01 | **Dense-search section on the continued-adapter models (FINDINGS 50); 8B reranker in the appendix (FINDINGS 51).** Table tab:search, Figure fig:search-venn and text of results.tex "Screening without a Boolean query" now from `scripts/dense_cont_report.py` (0.8B seeds 1–3 and 9B on the same frozen top-50k rows, thresholds by the 2026-11-29 rule, test scored once per frozen model). The 100k robustness paragraph and the effort-vs-K draft keep the earlier 9B (user, 2026-11-30: K = 50k only); the paper names it as an earlier 9B. Discussion numbers updated (91–92% / 97–99% recall at the threshold; 919–1,313 vs 220–300 records). Text change: the 9B now cuts the extra reading by a third (was "most"), reads for 95% 424 vs 945 on 10 of 18 reviews (was 366 vs 1,053, 14 of 18) | Recipe change of 2026-11-29 applies to every reported model; the 0.8B and 9B rows must match the main-table models |
| 2026-11-30 | **Appendix figure: score distribution per class, untrained vs fine-tuned per size, 31 test reviews (user).** In appendix "ROC curves and ROC-AUC" after Figure fig:roc (fig:classhist; paper/latex/figures/class_hist_test.tex by scripts/class_hist_test.py; FINDINGS 49). Abstract level, raw scores, val-fitted threshold (rule of 2026-11-29) per model, for the untrained models on their own val scores; kept/removed share per panel. No Jev (and no confusion matrix at 0.5: arbitrary cutoff for models trained at 1:1) | User wanted to see whether confidence matches failures; main text has no claim that needs it and ROC already holds the class separation, so appendix only. It shows why the fixed threshold falls short (Discussion): lost includes sit near the threshold, not confidently rejected |
| 2026-11-30 | **Training stages are called "Cochrane stage" and "CLEF TAR stage", not "pretraining" / "main training" (user feedback, paper commit ac0cafb).** Whole paper (abstract, intro, related work, methods, evaluation, discussion, appendix). Methods "Training data" reordered: CLEF TAR first, Cochrane second; the validation split is argued by the test composition (20 of 31 test reviews are intervention reviews); the 1:1 sampling is stated once in Training for both stages; the Cochrane negative filters are named in the text; Table tab:data caption cut to one sentence; Appendix app:clef-only no longer referenced from Methods | "Pretraining" suggests language-model pretraining, but the base models are already pretrained; the literature term for stage 1 is intermediate-task training (pruksachatkun2020intermediate). Naming the stages by their data is the clearest |
| 2026-11-30 | **Related-work feedback (user, paper commit 316a74b).** Dropped: the scoping-review quote (lieberum2025scoping), the readout sentence (tang2026typed, dinzinger2026systemone), the monoT5/RankLLaMA pointwise sentence, the MCC/confusion-matrix sentence (madeyski2026llm4screenlit, still in Discussion), the "removes the dependence on the query" claim. Rewritten: why generative systems stay on the Boolean set (cost per record x records). Moved: Bio-SIEVE's overlap with our test reviews to evaluation.tex Baselines (why it is not a baseline). "Search without a Boolean query" dropped (follow-up, user: cite only what fits): scells2020automatic and wang2023chatgpt automate the Boolean query, so they still depend on one, no longer cited; the RCT-classifier sentence (thomas2021rct, marshall2020trialstreamer) dropped too (user: a different task); the evaluation limit (only Boolean-search records judged) stays in Results, not in related work. "Readout" no longer used in the text (methods heading "Decision model") | The decision model beats a same-recipe Reranker-0.6B on test (53.6 vs 49.6 MAP abs) but ties on val and differs in backbone (FINDINGS 46): not enough to claim a better output format in related work; claim it in Results/Discussion with CIs once the fine-tuned 4B/8B rerankers are in. Query-formulation work still yields a Boolean query; RCT classification is a different task |
| 2026-11-30 | **Figure colors: matplotlib/scikit-learn tab10 palette in every figure, replacing Okabe-Ito (user).** 0.8B #1F77B4 (blue), 4B #FF7F0E (orange), 9B #2CA02C (green), cascade 0.8B->9B #9467BD (purple), dense search (Venn) #D62728 (red); Boolean search and reference systems in grays. Set in scripts/test_all_report.py (Figure 1), scripts/roc_test.py (ROC) and the Venn figure in results.tex. **Figure 1 moved to the introduction** (top of page 2); legend explains only marker shapes (fine-tuned, untrained, larger cascade diamond); model names stay at the points, reference systems at the dashed lines; no cascade label in the panels | User: same colors for each model in all figures, the familiar tab10 scheme; same hue per model as before, so only the shades change. Figure 1 is the headline result and a figure* cannot appear on page 1 in two columns |
| 2026-11-30 | **(Superseded by the tab10 row above) Figure colors: Okabe-Ito palette in every figure (user).** 0.8B #0072B2 (blue), 4B #E69F00 (orange), 9B #009E73 (bluish green), cascade 0.8B->9B #CC79A7 (reddish purple), dense search (Venn) #D55E00 (vermillion); Boolean search and reference systems in grays. Set in scripts/test_all_report.py (Figure 1), scripts/roc_test.py (ROC) and the Venn figure in results.tex | User: Figure 1 colors not consistent; use a scientific color scheme. Okabe-Ito is the standard colorblind-safe palette |
| 2026-11-30 | **Discussion section added (user), draft.** sections/discussion.tex after Results: training matters more than size (readout not the source, dinzinger/tang; reranker on same data untested); where the 0.8B falls short (content-level top ranks, DTA; sciurti regime contrast); probabilities and stopping (no failed records, delgado/madeyski; val threshold undershoots 95%; consecutive-exclude stopping, suntoyo); beyond the Boolean query (complement, not replacement, until unjudged records are judged); comparing systems (leakage, non-LLM baselines). Only numbers already in the paper | User: points cut from related work belong in a discussion |
| 2026-11-30 | **Related work: "LLMs for screening" and "Decision models" merged (user).** One paragraph "Neural screening models" (heading renamed same day, user: more general), ordered status -> gap -> what we do: prompted large closed LLMs and LGAR (text per record, confined to the Boolean query); decision models (Jev cheap but proprietary); few trained screeners on full-text Cochrane labels, Bio-SIEVE leaks into CLEF TAR test; we fine-tune open decision models in three sizes with two-stage training and a leakage guard; readout caveat, pointwise scoring, prefix caching, cascade. About 300 instead of about 620 words. Dropped from the section (still in the landscape table): delgado2025transforming, sciurti2026compact, cohen2009crosstopic, suntoyo2026stopping | User: too long and detailed, no red line |
| 2026-11-30 | **Introduction framing (user).** Motivation and problem only; prior work moved to Related Work. Three points: (1) efficiency (LLM screeners are costly and therefore confined to a Boolean query's records); (2) screening so far stops at the Boolean query's boundary, our models screen dense-search candidates from all of PubMed; (3) abstract-level decisions are rare, Cochrane inclusion lists plentiful but post-full-text: two-stage training uses both. Contributions: models + two-stage recipe; evaluation on CLEF TAR 2019 with cost (PubMed "in principle": 37 h is extrapolated from throughput, we never score all of PubMed); search beyond the Boolean query. Ablations are appendix material, not a contribution. The comparison bullet no longer claims "classical rankers" or "thresholds fixed in advance" | User: too much related work in the introduction, comparison claim too strong, PubMed claim beyond the setup (we screen the dense top 50k) |
| 2026-11-30 | **Significance in Table tab:main (user; baselines extended to all five on 2026-12-08, above).** Markers in every column (All 31 and each review type): ▲ = fine-tuned model significantly better than both Jev and LGAR, ▼ = significantly worse than either. Test: two-sided paired randomization test over the reviews of the column (sign flips; exact for n ≤ 16, else 100,000 flips; `scripts/test_all_report.py`), Holm over the 36 comparisons of each column group (3 sizes × MAP/WSS@95%/TNR@95% × 2 levels × 2 baselines). Replaces the bootstrap p of the first version (same day): a bootstrap p is meaningless for the 1- and 2-review columns. CIs stay bootstrap (`paired.csv`). Result (`results/test_all/markers.csv`): ▲ 4B abs All MAP/WSS/TNR; 9B abs All MAP/WSS/TNR and Intervention MAP abs and content; no ▼ anywhere; 1- and 2-review columns cannot reach p < 0.05. Lost vs the bootstrap version: 4B content WSS, 9B content WSS/TNR (now significant against one API system only); 0.8B abs TNR vs Jev p_Holm .054 (WSS .046) | No single baseline is picked by hand: Jev and LGAR each lead on different columns. Randomization test: valid at any n (Smucker et al. 2007 recommend it for IR; add evidence file before citing). Fixed after test scoring, so not pre-registered; the families cover every fine-tuned–API comparison in the table. Seeds: 4B/9B single seed, the test covers review variation only |
| 2026-11-29 | **No prompted-LLM baselines (user).** Qwen3.5 prompted for yes/no is not a baseline of the paper; the 4B/9B runs are cancelled, the 0.8B result stays in FINDINGS 44 only | Not needed: the reranker controls (zero-shot and fine-tuned, 0.6B/4B/8B) answer what screening training adds and whether the decision-model start matters |
| 2026-11-29 | **One threshold rule for both models in the dense setting (user).** The threshold is the score that keeps 95% of the abstract-level includes of the 17 val reviews (pooled); in the dense setting, val includes the dense search (top 50k) does not find count as missed (3 of 416). It needs only each model's val scores of the includes, not of the other dense candidates (a record's score does not depend on which search found it). 9B dense threshold: 0.217 (from its val Boolean-set scores), replacing the borrowed Boolean threshold 0.248 of the pre-declared run; 0.8B unchanged (its frozen dense thresholds 0.262/0.225/0.270 follow the same rule, fitted on its val dense scores). Fixed before applying it to the 9B test scores (existing scores, no new scoring); the 9B dense test row is evaluated a second time and the paper says so | 0.8B and 9B were cut by different rules (dense-fitted vs Boolean-fitted), so Table 5 and the search figure did not compare them fairly. The 9B val dense scores are not needed: the threshold depends only on the scores of the val includes and on which of them the search finds |
| 2026-11-29 | **Stage 2 continues the stage-1 LoRA adapter, for every model (user).** No merge between the stages: one adapter on the base model is trained through both stages (`scripts/stage2_continued.py`); the 0.8B (3 seeds), 4B and 9B are retrained in stage 2 (`runs/stage2-continued.sh`, `runs/retrain-continued.sh`), then test, dense scoring and paper numbers are redone; the fine-tuned reranker follows the same recipe (`scripts/train_reranker.py`, `runs/retrain-test.sh`); the stage-2 lr ablation is not redone (internal only, not in the paper); PubMed/dense scoring postponed (user). Supersedes "new adapter on the merged model" (since FINDINGS 23; methods.tex to update) | Cleaner to describe: one adapter, no merge step. Cost, stated: on val (0.8B, 3 seeds, FINDINGS 45) level at the abstract level (MAP 60.2 vs 60.2) and slightly worse at the content level (MAP −1.2 [−2.5, +0.0], WSS@95% −0.5 [−0.9, −0.1], 2/16 reviews better) |
| 2026-11-29 | **The paper says "cascade", not "pyramid" (user).** Results text, Figure 1 caption and legend use "screening cascade"; code, result paths (results/pyramid/) and FINDINGS keep "pyramid" | "Cascade" is the established term (cascade ranking, FrugalGPT) and matches the related-work sentence |
| 2026-11-29 | **Screening pyramid only as a side result; Figure 1 cleaned up (user).** Results report the 4B→9B pyramid chosen on val in one paragraph after Figure 1 plus its diamond in the figure; not a contribution. Figure 1 drops the grey cloud of pyramid designs and their frontier line; shared y ranges (MAP 0–70, TNR@95% 30–100) in all panels | On the Boolean candidate sets the 9B alone takes ~1 min per review, so a 1.4× speed-up (42.5 vs 30 rec/s, MAP unchanged) does not carry the "at scale" story; it would only matter on the no-Boolean-query candidate sets, where the pyramid is not run. The frontier is read off the test reviews and would sit next to a val-chosen point; showing only the val-chosen design keeps the test rule visible. Different y ranges per panel made panels hard to compare |
| 2026-11-29 | **The test set is all 31 CLEF TAR 2019 Task 2 test reviews; no separate Intervention / other-type results (user).** Every test number in the paper (main table, text, Figure 1) is the macro over all 31 reviews (content level: 28 with content-level includes); review types appear only in one per-type table (tab:by-type, MAP abs/content per type). Numbers: `results/test_all/report.md` (`scripts/test_all_report.py`, from the cached per-review scores, no re-scoring). Figure 1 is pgfplots code generated by the same script (`paper/figures/pareto_test.tex`). Supersedes "main results stay on the 20 Intervention reviews" of 2026-11-25; the set itself was fixed then, before any of the 11 was scored | One default test set, as LGAR reports; splitting it suggested the other 11 were an afterthought. Caveat kept in the per-type table: DTA is the review type of stage 2; qualitative (2) and prognosis (1) are single reviews |
| 2026-11-28 | **Screening speed in the paper = mean over reviews of the per-review speed (user).** Each review timed alone with vLLM: prefix cache reset, all its records in one call (they share the review prefix), as when screening one review (`scripts/score_vllm.py`, per review in `runs/final/<run>/vllm/speed_reviews.jsonl`). Measured on the test scoring of the final models, one model alone per GPU | Matches the use case (one review at a time); a split-wide batch would mix reviews and overstate it |
| 2026-11-28 | **Last checkpoint for all sizes; no checkpoint selection (by the criterion fixed beforehand).** 0.8B checkpoint study (runs/final/ckpt-study/summary.txt, 3 seeds, stage 2 from every stage-1 checkpoint): best stage-1 checkpoint vs last after stage 2, val MAP abs −1.1 [−2.5, +0.4], content −2.2 [−3.8, −0.7]; stage-1 val does not predict post-stage-2 val (Spearman over checkpoints +0.03 / −0.09 / +0.37); oracle +0.6 [−1.4, +3.1] MAP abs. Supersedes the 2026-11-27 selection row below; method.tex updated | Stage 2 recovers the stage-1 dip (4B val MAP abs 56.0 → 67.3, 9B → 69.2). Keeps one rule for all sizes and honest val numbers |
| 2026-11-27 | **SUPERSEDED 2026-11-28 (last checkpoint kept). Was pending the 0.8B checkpoint study (runs/ckpt-study-0.8B.sh, result Saturday ~08:30 CET; user: decide on 0.8B first whether to select or take the last checkpoint because stage 2 recovers it). **Decision criterion, fixed 2026-11-28 00:50 CET before the study result and before any test score: switch to selection only if "best stage-1 checkpoint" beats "last" on val MAP abs (mean over 3 seeds, paired 95% CI over reviews excluding 0); otherwise the last checkpoint stays for all sizes.** Test scoring of the last-checkpoint models is queued for after the study (runs/test-final.sh). 4B and 9B: stage-1 checkpoint selected on val (user).** Rule (fixed before scoring, scripts/ckpt_select.py): score every saved stage-1 adapter (every 352 steps) and the last step on val; stage 2 from the one with the best val MAP abs (ties: later step); final model = the better of that and stage 2 from the last step, by val MAP abs (ties: last). Test scored once on the selected models. The 0.8B keeps the last checkpoint (no intermediate saves; flat val curve from step 882, 3 seeds). Paper: method.tex "Training", val numbers of 4B/9B called optimistic. Supersedes "last checkpoint, never chosen on val" (D5, AGENTS.md) for these two sizes | Both stage-1 runs at lr 1e-4 peaked on val around step 882 of 2,395 and fell afterwards (4B step 882 → 2,205: MAP abs 64.7 → 55.8, content 69.3 → 61.8; 9B 67.2 → 64.8 at step 1,323), the 4B below the 2026-11-25 4B at lr 2e-4. Early stopping on the dev set is standard and keeps test clean. Caveat: one seed, so the choice partly fits checkpoint noise (about 4 MAP at 0.8B); saves every 352 steps do not match the evals every 441, so the step-882 peak itself has no adapter (setting copied from the 1,764-step runs; future runs: save_every = eval_every) |
| 2026-11-27 | **One learning rate for both stages: 1e-4 (user).** Stage 1 lr 1e-4 instead of 2e-4; stage 2 stays 1e-4; everything else as before. Final models: 0.8B `runs/final/0.8B_cochrane_lr0.0001_dta_seed{1,2,3}`, 4B and 9B `runs/final/{4B,9B}_cochrane_lr0.0001_*` (started 2026-11-27). Supersedes the stage-1 lr of 2026-11-24 | The two rates had no documented reason: stage 2's 1e-4 was set in entry 23 without one, and no cited source supports a separate second-stage rate. 0.8B, stage-1 v2 data, 3 seeds, val: stage-1 lr 1e-4 vs 2e-4 gives MAP abs +3.7 (mean over seeds) after stage 1 and +1.4 after stage 2 (higher for every seed), WSS@95% abs −1.0. Stage 2 is insensitive to its rate (5e-5 vs 1e-4: MAP abs −0.1, content +0.9). Against the 2026-11-26 best (entry 37, old stage-1 data, lr 2e-4) the final 0.8B is level: MAP abs −0.8 [−3.4, +1.6], content +0.4 [−2.8, +3.3], WSS@95% abs −2.0 [−5.4, +0.4] (several factors: data, lr, warmup). FINDINGS entry still to write |
| 2026-11-26 | **Explicit zero-shot framing (user).** The paper calls our setting *zero-shot* and defines it per review: no relevance label of the screened review is used to train the model or build its input; training on other reviews is allowed (leakage guard). Defined in method.tex, used in introduction.tex and abstract.tex; results tables group "zero-shot (no labels of the target review)" (ours, LGAR, MedCPT, Jev, untuned OneJev, BM25) apart from "uses labels of the target review" (CLEF feedback runs, active learning). Intro cites Konzett et al. 2026 (ML screening tools evaluated for EULAR RA guideline reviews) as practice context | Our fine-tuned models were otherwise described only by paraphrase, while "zero-shot" was used for the baselines alone, which suggested ours are not. Defining it per review (as LGAR uses the term while relying on a pretrained LLM) preempts the objection that fine-tuned models cannot be zero-shot, and builds on the active-learning decision of 2026-11-24 |
| 2026-11-26 | **Stage-1 warmup = 3% of the steps (user).** warmup_frac 0.03 instead of 0.0346 (which was 60 of 1,764 steps); stage 2 unchanged (10%) | The QLoRA code default (warmup_ratio 0.03), together with its lr 2e-4: a literature default, no tuning to defend |
| 2026-11-26 | **Distillation is not part of the paper; removed from the release (user).** release/notebooks/3_distill.ipynb, data.soft_targets, the kd runs of reproduce.sh and the README recipe row removed; notebooks renumbered (3_evaluate, 4_serve_vllm). FINDINGS entries on distillation stay as history | Not reported, so not shipped |
| 2026-11-26 | **Stage-1 review rules v2 (user).** Keep every review type; drop the four-section rule, the 20-character core-section rule, the 300-8,000 character limits and the post-hoc-notes filter; at least 1 (not 3) included study with a PubMed ID; exclude by ID all 49 val/test reviews and the stage-2 topics. Kept: free full text latest version, no methodology reviews, full criteria section (not abstract-only), >= 1 positive with abstract and >= 1 negative. Each section keeps its own heading. 7,550 -> 5,208 reviews before the record steps (prepare_cochrane_data.py --v2, data/processed/cochrane_v2). PubMed data from the local 2026 baseline (option B); NCBI only for similar-article links (110.6 MB at 0.24 MB/s) and records newer than the baseline | Every remaining rule has a reason we can state (appendix); the dropped ones removed valid reviews (e.g. "RCTs." as types of studies; documented post-hoc changes, ~10% of reviews, which match the included studies); DTA is a main aspect now. Not ablated: fewer and more principled rules, checked in the final retrain |
| 2026-11-26 | **No title-only training rows (user).** Records without an abstract stay out of training in both stages (as now); at evaluation they are still scored on the title (never drop records) | Considered: a title-only view of training rows (same share per class) for the 5–10% title-only eval records and 28% of PubMed; not done. Adding the dropped title-only positives alone would teach a 'no abstract' shortcut (val include rate 0.41% title-only vs 1.61% with abstract) |
| 2026-11-26 | **Scope: not intervention reviews only (user).** DTA is a main aspect too (stage 2 is DTA; 8 DTA test reviews); the line "Interventional reviews are the primary scope" is removed from AGENTS.md. Open: DTA validation (all 71 DTA dev topics are stage-2 training) and the stage-1 review filters (four-section rule etc.) | Stage 2 trains on DTA, so restricting the paper's scope or the pretraining to intervention reviews no longer fits |
| 2026-11-26 | **Stage 2 = the 71 cleaned DTA topics of the CLEF TAR 2019 development set at 1:1 (user).** 7,119 includes, 14,238 rows, nested sampling, tables removed, strict guard (FINDINGS 37) | Balanced classes (the common default); 1:3 gave the same ranking on val (1:1 − 1:3 MAP abs −0.2 [−1.1, +0.7], content +0.6 [−0.3, +1.6]) at twice the steps; calibrated after the prior-shift correction (O/E abs 1.09). The final retrain (0.8B ×3, 4B, 9B) uses 1:1. The check whether Cochrane pretraining still helps ran on the 1:3 rows only (runs/dta71-nopretrain.sh; FINDINGS 38: without it −15.0 MAP abs [−21.9, −7.9], −16.7 MAP content); by decision it is not repeated at 1:1, since the two ratios rank the same. Report it as run at 1:3 |
| 2026-11-26 | **Two leakage rules (user).** (1) Stage 1 (Cochrane pretraining) must always avoid leakage: no shared review or paper with any val/test review, as in D10. (2) Stage 2 should be as similar as possible to the official CLEF TAR 2019 Task 2 training data (72 DTA topics = 2017/2018 + 20 Intervention topics). Details of rule 2 still open (which topics, paper overlaps, the Intervention training topics that are our val): see "Data" | Stage 1 is our own data, so the strictest guard costs little; stage 2 is the benchmark's own training data, so following its setup keeps us comparable with the 2019 participants |
| 2026-11-25 | **Three model sizes: 0.8B (PubMed scale), 4B, 9B (quality ceiling); distillation probably dropped from the paper (user).** All three are trained on the same final recipe (Cochrane → DTA, criteria input) with hard labels; the 9B is a reported model, no longer only a teacher. Supersedes the 2026-11-22 two-size decision and the 2026-11-23 teacher decision (D8, D9) | The 9B is the best model on val (entry 22), so it gives the ceiling the 0.8B is measured against: if the 0.8B comes close, small is enough; if not, the paper shows what speed costs. It also answers Dinzinger et al. (reranker fine-tuning beats decision fine-tuning up to 9B) at the largest size we can train. The 4B shows how quality grows with size. Costs: the recipe check at 9B (open question 33), 9B seed noise unknown (one seed per 9B run: claim only "no large change"), 9B throughput as a slot model still to measure. Without distillation the 0.8B loses the +6.0 MAP abs of entry 28 (1 seed); the ablation ladder drops that step |
| 2026-11-25 | **Report all 31 CLEF TAR 2019 Task 2 test reviews.** Main results stay on the 20 Intervention reviews (all development there). Secondary generalisation table: the other 11 (DTA 8, Qualitative 2, Prognosis 1) per type next to LGAR Table 7, plus the macro over all 31 next to LGAR Table 3. Frozen models only, no tuning, scored once, same label levels as Intervention. Decided before any of the 11 was scored. CLEF 2017/2018 DTA test sets are not added. Leakage check: `scripts/leakage_clef2019_other.py` | Comparability: LGAR, the closest comparison, reports all 31; reporting only the Intervention slice would invite "why not the rest". Cheap (11 reviews, frozen models). Fixing the set before scoring rules out picking the types that look good. Caveats to state: DTA is a type seen in stage 2 (CLEF 2018 DTA training topics), so only Qualitative and Prognosis are unseen types; those 3 reviews are anecdotal (no claims). 2017/2018 DTA would add more of a seen type and no comparability |
| 2026-11-25 | **Register linking (Meerkat reports → PubMed): keep the rule-based linking as the method; Splink as an independent check, not a replacement.** Rules (`scripts/gepa_pubmed_search.py` `cmd_registry`): stored PMID (confirmed by title or bibliographic data), DOI, exact title, bibliographic data, near-identical title, near-identical abstract. Check (`scripts/splink_register_check.py`, results in `results/gepa_pubmed/splink/`): Splink 5.0.0 (Fellegi–Sunter; m/u estimated without labels by EM on all 14,121 kept records × 31,054 Meerkat reports; DOI, title, first author, year, volume, first page, ISSN). In the paper: cite Fellegi & Sunter 1969 and Linacre et al. 2022 (IJPDS; check both references before citing), report the agreement and that the disagreements were hand-checked | On the kept records (P ≥ 0.5), Splink at P(match) ≥ 0.5 agrees with the rules on 7,734 of 7,856 linked records (7,732 to the same report); rules only 83 (30 identical titles, 50 near-identical titles, 2 stored PMIDs, 1 abstract), Splink only 39 (first ones checked are false: same author and page, different paper). Splink models "same record"; a title match with a different year or journal (conference abstract vs article of the same study) counts against it, but we need "belongs to a Meerkat study". Switching would need a full-PubMed rerun and change the reported numbers for a method that misses known-true links. Splink found no link for any of the 30 records listed in the register-check report (all P(match) < 0.03); 2 of them look like further reports of Meerkat studies (PMID 39743973 ↔ study 34231, PMID 19996727 ↔ study 9995), which no record-linkage tool can decide. Still open: hand-check of the 83 + 39 disagreements to give a precision per method |
| 2026-11-24 | **Input: selection criteria, not the review abstract (D1 closed without a new experiment).** Final models (0.8B, 4B, 9B) are trained and scored with the criteria | Criteria are the standard review information in prior work on this benchmark (LGAR, CLEF TAR protocols), so no ablation is needed. Entries 1–8 (Jev input analysis, chosen on test) are not reported as a decision; at most as zero-shot context, redone on val |
| 2026-11-24 | **Hyperparameters follow literature defaults; no sweeps.** Run experiments only where we deviate from common practice or where a reviewer needs evidence for a claim. Stage 1 lr 2e-4, stage 2 lr 1e-4, LoRA r16, short warmup, cosine to 0, 1 epoch, last checkpoint; the 4B uses the same values as the 0.8B. In the paper: cite the defaults and state that they were not tuned | Saves GPU time (a 3-seed lr sweep is ~16 GPU-h at 0.8B, days at 4B). Untuned defaults applied equally are also the fairest setup against untuned baselines (LGAR as published, Jev zero-shot). Sources checked 2026-11-24: the QLoRA paper (arXiv 2305.14314) states no warmup, a constant schedule (App. B.2) and "We halve the learning rate for 33B and 65B" (Sec. 5.1); its code (github.com/artidoro/qlora, `qlora.py` defaults and `scripts/finetune_guanaco_7b.sh`) uses lr 2e-4, `warmup_ratio 0.03`, constant schedule; Stanford Alpaca's README (full fine-tuning) uses `warmup_ratio 0.03`, cosine, lr 2e-5. Our warmup is 60 of 1,764 steps = 3.4%: cite it as close to the 0.03 of the QLoRA/Alpaca code (not the QLoRA paper). Kept at 60 steps, not switched to exactly 0.03 (53 steps): switching would change the recipe of every existing run. The paper's hyperparameter table was not read verbatim: check before citing its lr values. The warmup also has its own evidence (entries 11, 13; D5) |
| 2026-11-24 | **Training data = Cochrane (stage 1) → CLEF 2018 DTA (stage 2); SYNERGY+ is not trained on.** Final models (0.8B, 4B, 9B; no teacher since 2026-11-25) are retrained on this recipe | Ablation on the 0.8B, 3 seeds (FINDINGS entry 29): Cochrane → DTA = SYNERGY+ + Cochrane → DTA on every metric (paired CI of MAP abs −2.0 to +1.5). SYNERGY+ and DTA both supply abstract-level labels; DTA does it better with a third of the rows. Fewer sources, each with a clear role (Cochrane: criteria at scale; DTA: abstract-stage calibration). To confirm at 9B (open question 33; see "Validity issues") |
| 2026-11-24 | **SYNERGY is not a main benchmark.** Reported only in an appendix, in LGAR's setting (original 26 reviews), for comparison with LGAR, with the critique that its labels are mostly post-full-text. Replaces the planned "SYNERGY+ test split" generalisation test | Its labels measure the full-text stage, not title/abstract screening (entry 19 shows how much the two differ); it was built for active-learning simulation; mixed domains outside the interventional scope. Not using it in training keeps the 26 reviews clean for the comparison (FINDINGS open question 35) |
| 2026-11-24 | **Active learning is framed as a different setting, not as a weaker method.** It needs the review's own labels during screening; our models rank zero-shot, which is what makes PubMed-scale screening and search without a Boolean query possible. Presented as complementary (zero-shot ranking removes the cold start); active-learning results only in a separate "uses labels" group | A performance argument does not hold: the Amsterdam CLEF runs reach 56.7–59.7 MAP abs (entry 26), our 0.8B range. Their low WSS@95% (~50) is on test, ours on val, so not comparable until the frozen models are scored on test |
| 2026-11-23 | Stage 2 (abstract-level adaptation) on the CLEF TAR 2018 Task 2 *training* topics (36 Cochrane DTA reviews), not on the val reviews; the 30 2018 *test* DTA topics and the 2019 DTA/qualitative/prognosis reviews stay held out | Same gain as cross-fitting on val (+9 WSS@95% abs; FINDINGS entries 23, 25) and val stays clean. Cost: the 2018/2019 DTA tests become "new reviews of a type seen in stage 2"; only qualitative and prognosis (3) stay unseen types |
| 2026-11-23 | ~~Teacher for distillation: OneJev-9B (step 423) after DTA stage 2; students 0.8B, then 4B~~ superseded 2026-11-25 (distillation probably dropped; 9B is a reported model) | Best model on val (entry 22); the teacher sees no val/test labels, so students stay zero-shot. FINDINGS open question 32 |
| 2026-11-22 | Search without a Boolean query on PubMed: dense retrieval from the review description, model screening, expansion via similar articles with a stopping rule; evaluated on CLEF TAR test reviews and held-out Cochrane reviews | Cheap enough at 0.8B; PubMed is the standard source and easy to retrieve; expansion avoids a full scan. Date limit per review (agreed). Design below |
| 2026-11-22 | ~~Two model sizes: 4B for quality (and as teacher), 0.8B for PubMed-scale screening~~ superseded 2026-11-25 (three sizes) | Throughput; see decision log D8 |
| 2026-11-21 | Review first in the input, slot readout, so the review prefix is cached once per review | Entries 20–21; see decision log D6–D7 |
| 2026-11-22 | Input analysis is preparation for fine-tuning, not a headline result | User decision |
| 2026-11-22 | LGAR stays the main prior-work comparison, but not the only baseline | Same benchmark, same records, ACL venue, public code; see "Baselines" |

## Model development: decision log

Every design decision, with the question it answers, the evidence, and what is still needed for a paper.
"Paper-ready" = decided on val only, ≥3 seeds (or a difference far beyond the ~4 MAP seed noise of entry 13), one
factor changed. Entries refer to FINDINGS.md. Val = 17 CLEF TAR 2019 Intervention train reviews.

| # | Decision | Alternatives tried | Evidence (val) | Paper-ready? | Missing |
|---|---|---|---|---|---|
| D1 | Review information for the trained models: full-text criteria (current); review abstract w/o results is the candidate | LGAR criteria, review abstract, criteria per section (Jev, entries 1–8) | Jev: review abstract +9.9 MAP content over LGAR input, but chosen on **test** | No | Redo on val with the trained model; Cochrane train data needs the same input |
| D2 | Backbone: Qwen3.5 decision model (new head / slot readout), not Laya | Laya multilingual (entry 9) | Laya 24 MAP vs Qwen3.5-0.8B 54 MAP abs (entries 9, 11) | Yes (gap ≫ noise) | – |
| D3 | ~~Train reviews: all 92 SYNERGY+ train reviews~~ superseded by D11 (2026-11-24) | 46 reviews; only title/abstract-labelled reviews (entries 11, 14) | More reviews ≈ same; dropping final-label reviews worse on every metric | – | – |
| D4 | Add 3,436 Cochrane reviews as distant supervision (included studies vs PubMed similar articles) | SYNERGY+ only (entry 17) | +7.1 MAP abs, +12.2 MAP content, 3 seeds; abstract-level WSS@95 −3.3 (entry 19: final-decision labels) | Yes for MAP; WSS@95 abs trade-off to report | Title/abstract-level Cochrane labels (Chan et al. 2025) could address entry 19 |
| D5 | Schedule: warmup 60 steps, 1 epoch, learning rate decaying to 0, report last checkpoint | No warmup (collapse, entry 11); longer training; best-step selection | Warmup prevents collapse (entry 13); decaying schedule ends at best checkpoint (entry 18) | Yes | Warmup evidence is from the older setup (new head, SYNERGY+); learning rates are literature defaults, not tuned (decision 2026-11-24) |
| D6 | **Review first in the input** (prefix shared by all records of a review) | Record first (Unsloth default) | Trained review-first ≈ record-first (−1.3 MAP abs, within noise; entry 20c, 1 seed). A model must be served in its training order (20a) | No (1 seed) | 3 seeds review-first vs record-first |
| D7 | **Causal slot readout** (answer from A/B logits at the last token; OneJev code) instead of the Clef all-token head | Clef head; block-bidirectional slot model; several articles per request (entry 21) | Clef head cannot use vLLM's prefix cache. Slot model 256 vs 133 rec/s (1.9×), MAP abs 58.4 vs 55.3 (1 seed); WSS@95 abs −2.8 | No (1 seed, several factors at once) | Seeds 2–3; run from base Qwen3.5-0.8B |
| D8 | **Three sizes: 0.8B (PubMed scale), 4B, 9B (quality ceiling)** (2026-11-25; was two sizes, 4B as teacher) | 9B ceiling run with the old recipe (entries 22, 25) | 0.8B with Cochrane ≈ 4B without (entry 18); PubMed pass 37 h (0.8B slot) vs ~17 days (4B, Clef) | Partly | 4B and 9B with the final recipe; throughput of 4B and 9B as slot models; optional cascade (0.8B over PubMed, larger model on the top-k) |
| D9 | ~~Distillation from a larger model (target 0.5 × label + 0.5 × teacher)~~ probably dropped from the paper (2026-11-25); evidence kept for reference | Hard labels; constant soft targets (entries 15–16) | 4B → 0.8B: +2.6 MAP, gain is the teacher's knowledge. 9B + DTA → 0.8B with Cochrane: +6.0 MAP abs, +7.9 WSS@95% abs (entry 28) | Yes without Cochrane; 1 seed with | Teacher on the D11 recipe; 3 seeds; combine with D12 for the student (open questions 33–34) |
| D11 | **Training data: Cochrane → DTA stage 2, no SYNERGY+** | DTA only; SYNERGY+ → DTA; SYNERGY+ + Cochrane → DTA; each stage 1 without DTA (entry 29) | Cochrane → DTA = SYNERGY+ + Cochrane → DTA (MAP 59.7 / 57.4 vs 59.8 / 56.9, paired CIs around 0); DTA only 41.7, public-only 51.3 MAP abs | Yes at 0.8B (3 seeds, one factor per comparison) | Confirm at 9B |
| D12 | Stage 2 on CLEF 2018 DTA training topics (abstract-level labels) | None; cross-fit on val (entries 23, 25) | +4 to +7 MAP abs, +3 to +17 WSS@95% abs in every data setting; seed SD 2.6 → 0.2 (entry 29); 9B +3.6 MAP abs (entry 25, 1 seed) | Yes at 0.8B | – |
| D10 | Leakage guard: drop train reviews/papers overlapping val/test (same title, >20% shared records, same PMID/DOI/title) | – | Checked at train time (0 overlaps). Extended 2026-11-25 to the 11 other CLEF TAR 2019 test reviews (`scripts/leakage_clef2019_other.py`): 478 Cochrane stage-1 records (213 Cochrane positives; 6 test includes) and 90 stage-2 rows (5 CD012768 includes trained as positives, from topic CD009593) leaked. Removed from `release/labels/cochrane_records.tsv` (originals in `data/release/labels_backup_2026-11-25/`); stage 2 removes them at build time (36 topics, 8,214 rows); release/notebooks/1_data asserts both. **2026-11-25 (user): the >20% review-share rule is dropped for the final (release) data**: guard = same review ID + every shared paper (PMID, DOI, title), any label. The rule came from the SYNERGY+ builder (2026-11-17) for sibling datasets (Kerschbaumer_2024a/Webers_2022 vs _2024b); it dropped 0 Cochrane reviews and its only other hit was a false positive (stage-2 topic CD010339, bile duct stones, 26% of CD012233's search pool, gallbladder polyps; 5 trained papers, no include). Cochrane updates keep their CD number, so the ID check catches versions; removing a different review on a nearby topic removes topic knowledge, not leakage. The 20% threshold was never argued | Yes | Models trained before 2026-11-25 contain these papers: retrain or disclose before scoring them on the 11 reviews; PubMed experiment |

For the paper: one "model development" table (rows D2–D9 as an ablation ladder on val, 3 seeds each), plus a
paragraph on D6–D7 that explains why serving cost drove the architecture.

## Experiment: search without a Boolean query (PubMed)

**Claim to test:** the 0.8B model is cheap enough that a search no longer needs a hand-built Boolean query:
retrieve candidates from the review description and let the model screen them. It should find included studies a
Boolean query misses, at a comparable reading workload.

**Current pipeline (2026-11-28; replaces the similar-articles graph below, FINDINGS entries 30–31):**
1. **Query:** one hypothetical included-study title + abstract (HyDE) written by an LLM from the review's selection
   criteria only (no title, objectives, labels or records), encoded with the MedCPT Article Encoder
   ([scripts/expansion_dense.py](../scripts/expansion_dense.py) `hyde`, `search`). The review title through the
   MedCPT Query Encoder is the no-LLM reference.
2. **Retrieve:** exact dot product against our own MedCPT embeddings of the PubMed baseline 2026 (39,994,988 records,
   `data/processed/pubmed_medcpt/`, INFERENCE.md), restricted to the review's CLEF Entrez-date range; about 20 s for
   all queries on one GPU. No E-utilities calls.
3. **Cut:** a fixed top K per review, fitted on the 17 val reviews and frozen before test
   ([scripts/dense_cutoff.py](../scripts/dense_cutoff.py), `results/expansion_dense/cutoffs.json`). A fixed K, not a
   MedCPT score threshold: rank beats the score at equal budget for HyDE, and scores do not transfer across reviews
   (entry 30). The macro ceiling is 99.5% abstract-level, because CD006715 has one include outside its date range.
   Val, abstract-level macro recall of the Boolean-set includes (in-sample fit / LORO estimate of the same rule):

   | Query | K for 95% | K for 99% | Recall at K = 30k | Recall at K = 50k |
   |---|---|---|---|---|
   | HyDE Llama-3.3-70B | 10,680 (95.0 / 92.9) | 648,048 (99.5 / 97.3) | 98.6 | 98.7 |
   | HyDE Opus 5.5 | 10,580 (95.5 / 93.9) | 28,787 (99.2 / 98.5) | 99.3 | 99.3 |
   | Review title | 28,282 (95.6 / 93.3) | 106,277 (99.5 / 98.8) | 96.1 | 98.1 |

   Llama's large K for 99% comes from one of CD011380's 8 includes (rank > 200k). At 50k the gap to Opus is that
   include (0.7 points macro). Screening is cheap at these sizes: 50k records take about 3 min per review with the
   final 0.8B (258 rec/s, results/pyramid/speed_*.json), about 1 h for 20 reviews. So choose K for recall, not cost.
   **Proposal (2026-11-28, not decided): K = 50,000 for every query**, a round number above the 99% cut of the best
   query (Opus 28,787); against the full 1M list it loses 0.2 points (Opus), 0.8 (Llama) and 1.4 (title).
4. **Screen** the top K with the 0.8B in vLLM; rank by P(include); a reading cutoff from the model's leave-one-review-
   out threshold on val, or a model-score stopping rule (screen in rank order, stop after a window with no predicted
   include; not run yet). Check one val review in vLLM first (entry 31 used the PyTorch path).
   **Run 2026-11-28 (FINDINGS entry 43, frozen setting, test once):** test sensitivity at the val threshold equals
   the Boolean setting (91.4 vs 91.0 abs); 1,437 vs 308 records kept, 80% unjudged. Open: judge a sample of the top
   unjudged records; stopping rule.
   **Pre-declared 2026-11-29, before scoring (user):** final 9B on the top 100k of the 20 test reviews
   ([runs/dense-9b-100k.sh](../runs/dense-9b-100k.sh)). K = 50,000 stays the frozen setting; the 9B at 50k is read off
   the same scores (subset). The 100k result is a robustness row, reported whatever it shows, and is not used to change
   K.
- **HyDE generator (decided 2026-11-29, user: Llama-3.3-70B is reported in method and results; Opus only as the val
  comparison of entry 30, no Opus run on test). K = 50k is argued in the paper as "recall flat from 30k to 50k" (Llama
  98.6 → 98.7 on val), not as Opus's 99% cut.** Earlier note (2026-11-28): entry 30 found no clear difference between Llama-3.3-70B and Opus 5.5
  on 17 reviews. Proposal: Llama-3.3-70B as the reported generator (open weights, so the query step can be rerun
  later, also locally; Opus snapshots get retired), Opus as a robustness row on the same reviews.

**Earlier pipeline (proposed 2026-11-22, superseded by dense retrieval on 2026-11-24, entry 30):**
1. **Seeds:** first-stage retrieval with the review's selection criteria (or review abstract) as the query.
   PubMed's own search ANDs the terms of a long query and returns little or nothing, so use a dense retriever:
   MedCPT query encoder against NCBI's precomputed MedCPT article embeddings of PubMed
   (https://ftp.ncbi.nlm.nih.gov/pub/lu/MedCPT/pubmed_embeddings/: 38 chunks of `.npy` embeddings + PMIDs + text,
   last chunk 2024-03, so it covers the CLEF search dates; public domain), searched offline with FAISS. Or PubMed
   Best Match with the review title as a second source. Take the top k (e.g. 1–5k). The query encoder is trained on
   short queries (64 tokens in NCBI's example), so long criteria need splitting (e.g. one query per criterion or
   PICO element, scores fused) or the review title + objectives.
   LitSense 2.0 (NCBI web/API, same encoder family) is not used for the reported runs: sentence/paragraph hits
   rather than articles, and a live index that cannot be pinned; result cap and date filtering not checked. Fine
   for quick manual checks.
2. **Screen** the seeds with the decision model; keep those above threshold t (leave-one-review-out threshold for
   95% sensitivity on val).
3. **Expand:** fetch PubMed similar articles (E-utilities `elink`, `pubmed_pubmed`; code exists in
   `scripts/cochrane_negatives.py`) of every kept article, apply the date limit, screen the new ones.
   Best-first: expand the highest-scoring kept articles first.
4. **Stop** when an expansion wave adds no new article above t for p consecutive waves (proposal: p = 2), or at a
   budget cap. Choose t and p on val reviews only.
- Reference conditions: the CLEF Boolean candidate set (with and without model re-ranking) and, on 1–2 reviews, an
  exhaustive scan of date-limited PubMed (ceiling: how much does retrieval + expansion lose?).
- Stopping-rule baselines reviewers will know: fixed budget; knee and target methods (Cormack & Grossman);
  statistical stopping (Callaghan & Müller-Hansen 2020). Compare at least against a fixed budget.
- Note: the Cochrane training negatives are PubMed similar articles of included studies, so the expansion frontier
  is exactly the hard-negative distribution the model was trained on. Probably an advantage; say so.

**Cheap check before any model run, reachability:** for each val/test review, the share of included studies
reachable from the seeds within 1, 2, 3 hops of the similar-articles graph. This is the recall ceiling of the
expansion. If it is low, expansion cannot work regardless of the model.

**Corpus and date limit:** every candidate (seed or neighbour) must have entered PubMed before the review's search
date (the date limit in the CLEF TAR query; `after` filter in `scripts/cochrane_negatives.py`).

**Labels outside the Boolean candidate set (problem 1: unjudged records):**
- Cochrane reference lists, already parsed in `data/processed/cochrane/references.jsonl`: *included* studies
  are positives however they were found; *excluded* studies were excluded after full text, so they passed
  title/abstract screening (abstract-level positives); *awaiting classification* / *ongoing* as a separate group.
- Later versions of the same review: a study included in an update but published before the original search
  date was missed by the original search, so it is an extra positive.
- Judge a sample of top-ranked unjudged records (e.g. 50 per review on 5 reviews) by a person; an LLM judge with
  the full criteria as a scalable second signal, validated on that sample.
- Report two bounds: unjudged = irrelevant (lower bound) and unjudged removed (condensed lists).

**Fair comparison with the Boolean query (problem 2):** measure recall on the review's included studies with a
PMID (from all sources), split into "in the Boolean set" and "missed by the Boolean set". Workload = number of
records the model flags vs size of the Boolean candidate set.

**Feasibility check (2026-11-22, from the parsed reference lists):** the 20 test reviews have 600 included studies;
only 142 have a PMID in the parsed lists (11 reviews have none: PMIDs missing in the HTML, so DOI/title matching
as in `scripts/cochrane_negatives.py` is needed). Of those 142, **131 are in the CLEF candidate set and 11 outside**
(7 reviews). Some parsed versions are newer than the CLEF version (e.g. CD000996.pub3), so some of the 11 may be
after the search date. So on CLEF alone, "finds what Boolean misses" rests on very few studies.

**First API-only check on val (2026-11-22, FINDINGS entry 24, no model):** LitSense seeds (4 queries, top 100
passages each, date-limited) reach 16.5% macro abstract-level recall with ~130 seeds per review; adding one hop of
PubMed similar articles (top 50 per seed) reaches 67.9% (content 70.9%) with ~3,400 unscreened candidates per review,
about 2× the Boolean set. 59% of LitSense hits are after the search date; the participants query is useless.
**Unguided 2 hops (2026-11-23):** 87.4% abstract-level (88.8% content), 9 of 17 reviews at 100%, with ~44k
candidates per review (27× the Boolean set, ~3 min of 0.8B screening per review). So the cheap model can afford
to screen the whole 2-hop neighbourhood, and expansion need not be guided to stay affordable. Reachability ceiling
is a seed problem: CD012521 0/2 even after 2 hops. **Unguided 3 hops:** 95.9% abstract-level (92.9% content),
13 of 17 at 100%, ~448k candidates per review (274× Boolean, ~29 min of 0.8B screening vs ~37 h for all of
PubMed). Next: model-guided third hop, end-to-end recall with the model, MedCPT dense retrieval at the same budget,
includes outside the Boolean set, a stopping rule.

**Dense retrieval (2026-11-24, FINDINGS entry 30) replaced the graph:** at the same per-review budgets HyDE + MedCPT
reaches about 90% at the 1-hop budget (graph 68%) and about 99% at the 2-hop budget (graph 87%), including CD012521,
which the graph never reached. The graph is kept only as the history of the design. **Pilot with the model (entry 31,
CD005139, top 40k):** about 1.9k reads for 95% recall vs 1.0k in the Boolean setting if every unjudged record counts as
irrelevant; on judged records alone the same as Boolean (917 vs 997). 2 title/abstract-relevant records that the
Boolean search missed were found and kept (Cochrane reference lists).

**Future work (2026-11-24): trained asymmetric retriever** (selection criteria → included studies, query side only,
frozen MedCPT article embeddings, Cochrane → DTA stages). Not pursued now: dense HyDE retrieval + cheap 0.8B screening
leave little headroom (FINDINGS entry 30); details and design caveats in FINDINGS open question 36. Mention in the
paper's future work; relevant if the screener is the 4B/9B or to drop the LLM HyDE step.

**Larger evaluation: held-out Cochrane reviews.** Reserve a few hundred of the Cochrane reviews from training
(**decide before the final training run**, phase 2). For each, run the pipeline over date-limited PubMed and
measure recall of its included studies (well defined without a candidate set) and the number of flagged records.
Baseline workload: the number of records the review actually screened (PRISMA numbers in "Results of the
search"). This takes the claim from 20 reviews to hundreds; CLEF stays the setting with a Boolean comparison.

**Risks / checks:**
- Title-only records (11.7M) rank worse (MAP abs 51.9 vs 67.0 on val sample, entry 21).
- Off-topic false positives: 4B flags 0.4% of off-topic records at its 95%-sensitivity threshold. A larger K adds
  near-misses ranked between the includes (entry 31: reading cost for 95% about doubles if unjudged = irrelevant).
- Leakage: held-out and test reviews must be absent from training, including their included studies (guard D10).
- Contamination: MedCPT was trained on PubMed search logs; the HyDE LLMs have read the literature (entry 30 caveats).
- Unjudged records: test qrels only cover the Boolean set, so test recall is of Boolean includes plus the few known
  includes outside it; report the two bounds of "Labels outside the Boolean candidate set".

**Steps (updated 2026-11-28):**
1. ~~Reachability on val (graph, 1–3 hops)~~ done (entry 24), superseded by dense retrieval (entry 30).
2. Freeze the HyDE generator and K on val (`scripts/dense_cutoff.py`; proposal above).
3. Pilot: one val review through the vLLM 0.8B on the top K; then all 17 val reviews, choose the reading cutoff or
   stopping rule on val.
4. Resolve PMIDs of the included/excluded studies of the 20 test reviews (DOI/title matching); recount inside vs
   outside the candidate set, with the date limit.
5. Test: HyDE documents for the 20 test reviews (one API call each), search, top K, screen; scored once with the frozen
   setting. About 1 h of GPU at K = 50k.
6. Held-out Cochrane reviews (if reserved before the final training run) and an exhaustive PubMed scan for 1–2 reviews
   as the ceiling (about 37 h of 0.8B per review).

## Planned evaluations (proposed 2026-11-25, not decided)

User's ideas, structured, with comments. All are designed on val and run once on test with frozen models.

**E1. Retrieval depth from the included studies' scores.** Idea: score all included studies, take the lowest score
as the cutoff for dense retrieval, instead of a fixed k.
- As a *method* this uses the review's labels (zero-shot rule) and in practice a review does not know its includes
  before the search. The minimum is set by the single hardest include (entry 31: the last 2 includes cost 18k reads
  vs 1.9k for 95%), so the depth would vary a lot.
- Keep it as an *oracle analysis* and figure: per review, the retrieval rank/score of every include (strip plot or
  recall-vs-depth curve), with the depth needed for 95% and 100%. This is the recall ceiling of the dense stage and
  shows where the hard includes lie. Entry 30 has most of the data already.
- Usable version without labels: (a) a cutoff on a per-review normalised score (rank fraction or similarity relative
  to the top hit) chosen on val, leave-one-review-out; or (b) a few known studies given by the user (realistic: the
  reviewers usually know key trials), depth = lowest of those minus a margin chosen on val, reporting recall on the
  *other* includes only. (b) is a different setting (seed studies); say so.
- Since the 0.8B is cheap, a deep fixed k (e.g. 40k) may simply be good enough; compare against it.

**E2. Screening cascade 0.8B → 4B → 9B.** Standard multi-stage ranking (Wang, Lin & Metzler 2011, cascade ranking;
Nogueira et al. 2019, multi-stage BERT reranking; check both before citing).
- Parameters: per stage a keep rule (threshold on P, or keep the top fraction). Objective: least GPU time subject to
  end-to-end sensitivity ≥ 95% on val (leave-one-review-out). Simple first rule: each filter stage keeps records with
  P above its val threshold for ~99% sensitivity (losses compound); the last stage ranks. Then a small grid over the
  two keep thresholds, giving a cost/recall curve rather than one point.
- Report the includes lost per stage, and the cost per stage from measured rec/s (same GPU, vLLM).
- Checks: cascade vs 9B on everything (cheap on the Boolean candidate sets, so this works on CLEF without PubMed);
  final score = last stage only vs mean of the stages' logits. All stages share the training data (and the 0.8B/4B
  would share the 9B's errors if distilled), so their errors are correlated: good for filtering, small gain from
  ensembling. Is 4B in the middle worth it, or 0.8B → 9B?
- The 9B is a reported model since 2026-11-25 (D8). Needs its throughput as a slot model.
- **Is the 4B middle stage worth it? (plan 2026-11-26)** The 0.8B passes M records; c₄, c₉ = cost per record
  (1/rec/s, same GPU); the 4B keeps a fraction f. 0.8B → 9B costs M·c₉, 0.8B → 4B → 9B costs M·c₄ + f·M·c₉, so the
  4B only saves compute if **f < 1 − c₄/c₉**: at ~99–100% sensitivity it must drop more than c₄/c₉ of the 0.8B
  survivors (e.g. 26 vs a hypothetical 8 rec/s → > 30%). Per record (cost-sensitive cascade view): c₄ <
  P(drop)·c₉ − P(drop ∧ include)·λ; λ (a lost include) is large, so fix recall ≥ 95% as a constraint instead.
  - Measure the 4B's specificity on the **0.8B survivors** (hard negatives, correlated errors), not on all records.
  - If the final score is the 9B's alone, the 4B cannot improve the ranking at a fixed M; it only trades compute for
    lost includes. So compare at **equal GPU budget**: 0.8B → 9B with a larger M vs 0.8B → 4B → 9B.
  - Procedure: score all val records once with 0.8B, 4B, 9B; simulate every cascade offline (grid over each stage's
    keep rule); plot cost vs end-to-end recall / TNR@95 for 2- and 3-stage designs. The 4B is worth it only if
    3-stage points dominate the 2-stage frontier. Thresholds leave-one-review-out on the 17 val reviews; test once
    with the frozen cascade.
  - Expectation: on CLEF Boolean sets (a few thousand records per review) 9B on all survivors is cheap, so the 4B
    likely does not pay; the question matters at PubMed scale. Needs: 9B slot-model throughput, 4B specificity on
    0.8B survivors.
  - Cited (2026-11-26): FrugalGPT `chen2023frugalgpt` (arXiv v1) in related_work.tex, evidence in
    paper/evidence/chen2023frugalgpt.md. Its problem = ours inverted (max quality s.t. average cost ≤ budget; we
    minimise cost s.t. recall ≥ 95%). Open: TMLR version unverified; full passages from the PDF.

**E3. Do long criteria make the models overconfident?** All three models once trained.
- Define first: criteria length in tokens; "overconfident" = calibration (ECE, Brier, reliability curve) and the
  share of P near 0/1; state the label level (calibration differs between abstract and content level). The direction
  is open: more conditions may push includes *down* (overconfident exclusion) rather than up.
- Across reviews, length is confounded with topic and prevalence (ECE depends on prevalence). Stronger design,
  one factor at a time: the same review with criteria variants of different length and the same content (short
  summary / original / LLM-expanded or with redundant bullets), same records. Entries 4–5 (detailed criteria rank
  worse) motivate it.
- Check first: are long criteria truncated at training or serving time, and what is the length distribution of the
  Cochrane training criteria (long criteria may simply be out of distribution)?

**E4. Speed vs accuracy Pareto plot.** Likely the main efficiency figure (contribution 3).
- x: records/s on one GPU (vLLM, same hardware), log scale; for API systems (Jev, LGAR) cost per 1k records in a
  separate panel or marked, since hardware differs. y: screening quality at both label levels.
- y metric: WSS@95% is fine to show, but Kusa et al. 2023 argue WSS is not comparable across datasets and
  propose TNR@95% (normalised); use TNR@95% or both. Points: BM25, MedCPT, 0.8B/4B/9B, cascades (E2), truncated
  inputs (E5), LGAR, Jev, CLEF runs.

**E5. Effect of article length.** Entry 21: title-only records rank worse (MAP abs 51.9 vs 67.0 on a val sample),
and PubMed has 11.7M title-only records.
- Natural length is confounded (RCTs have long structured abstracts and are more often included), so use an
  intervention: truncate the abstracts of the same records to 0 (title only), 64, 128, 256 tokens and full; plot
  MAP/TNR@95% against the cutoff. Also gives speed points for E4 (shorter input = faster).
- Secondary: per-record score separation by natural length bin within reviews.
- Comment (2026-11-25): secondary. Answers "does the model need the abstract", not "is it a usable zero-shot
  screener". Short form (title-only vs full, already in entry 21) may be enough; full truncation curve only if E4
  needs the speed points.

Analyses closer to the claim "usable as a zero-shot screener" (added 2026-11-25):

**E6. Does a threshold fixed in advance hold on a new review?** The main practical question: a zero-shot user has no
labels to set a cutoff. Fix the threshold on val (one global P, leave-one-review-out), apply it unchanged to each test
review: per-review sensitivity and workload (records to read), how many reviews fall below 95% and by how much.
Compare with a fixed reading fraction and with a stopping rule. Strongest single argument for usefulness, and nobody
reports it on this benchmark (see "No published threshold-fixed-in-advance" in related work).

**E7. Which includes does the model miss, and why?** Hand analysis of every include below the threshold (val first):
title only, conference abstract, secondary report of an included trial, criteria ambiguous, label debatable
(abstract-level include excluded only on full text). A reviewer's main worry is missed studies; showing that most
misses are other reports of studies already found (CLEF counts per report, entry 31) or label noise matters more
than a metric point. Add study-level recall (a study counts as found if any report is) next to report-level.

**E8. When does it fail: per-review variation.** Scores per review against review properties (number of includes,
prevalence, candidate-set size, topic, criteria length → links to E3, review year vs training cutoff). Tells a user
which reviews to trust it on. Only 17 + 20 reviews, so descriptive, no regression claims; the held-out Cochrane
reviews (Phase 5) give hundreds of reviews for this.

**E9. Robustness to who writes the criteria.** Zero-shot use means the criteria come from the user's protocol, not
from the published review. Same records, criteria from: the review's own text / a short protocol-style version /
LLM-written from the review question only (entry 32's GEPA is the optimized end). If quality holds with rough
criteria, the screener is usable at protocol stage. One factor at a time.

**Order and priority (proposal, revised 2026-11-25):** E6 and E7 are the core evidence for zero-shot usefulness;
E4 is the efficiency figure, with points from E2. E1 as an oracle figure in the search section. E3, E8, E9 as
analyses once all three models are frozen. E5 only as title-only vs full unless E4 needs it.

## Validity issues to settle before writing

- **Inputs were selected on the test reviews.** Entries 2–8 used the 20 CLEF TAR test reviews (the
  "subset" is 10 of them). For the paper: repeat the input choice on the 17 val reviews, fix configurations
  and checkpoints in advance, score test once.
- **Fine-tuned models are not yet scored on test.** Only val numbers exist (55–60 MAP abstract-level).
- **WSS@95% vs LGAR:** best Jev input beats LGAR on MAP (61.2 vs 56.8) but not on WSS@95% (68.1 vs 70.7).
  Report all metrics, not only those we win.
- **Seeds and statistics:** 3 seeds per trained setup; paired bootstrap over reviews; correct for multiple
  comparisons. Done for the main test table (randomization test, Holm per column group; Decisions 2026-11-30); ablations on val stay unadjusted CIs.
- **Ablations on the 0.8B, final models at 4B/9B (2026-11-24).** Choosing data on a small proxy model and training
  the large one on the result is common practice, but data effects can change with scale (a larger model may use
  extra or noisier data better). What we can claim: ablations at 0.8B (3 seeds), the recipe-level decisions confirmed
  at 9B with one paired run each. Evidence so far that effects transfer: DTA stage 2 helps both (0.8B +9 WSS@95% abs,
  9B +5; entry 25); Cochrane helps 0.8B and 4B (entries 17–18). Needed: 9B Cochrane → DTA vs the existing 9B with
  SYNERGY+ (open question 33). 9B seed noise is unknown; one 9B seed can only show "no large change", so say so.

## Data (final models, status 2026-11-26)

Source of truth: `release/labels/` and `release/notebooks/1_data.ipynb`. **Final data (2026-11-26):** stage 1 = v2
rules, 4,980 Cochrane reviews of every type, 166,609 rows (83,694 positives, 82,915 negatives; decision 2026-11-26
"Stage-1 review rules v2"); stage 2 = 71 DTA topics of the CLEF TAR 2019 development set, 1:1, 14,238 rows (7,119
includes). The table below is the first version (3,436 / 36 topics), kept as history: every model trained before
2026-11-26 used it (before 2026-11-25 the uncleaned sets, 122,994 / 8,420 rows).

**Training (first version, superseded)**

| Stage | Source | Reviews | Rows | Labels |
|---|---|---|---|---|
| 1 | Cochrane intervention reviews (criteria from the review pages) | 3,436 | 122,516: 61,535 included studies (1), 60,981 PubMed similar articles of them in none of the review's reference lists (0) | Final decisions after full text; negatives unscreened (distant supervision) |
| 2 | CLEF TAR 2018 Task 2 *training* topics (Cochrane DTA; criteria from the review pages) | 36 | 8,214: all 2,160 abstract-level includes + 3 sampled excludes per include | CLEF TAR abstract-level qrels |

- Stage 1 keeps only reviews whose criteria have the four standard intervention sections (studies, participants,
  interventions, outcomes), so it contains no DTA reviews. Stage 2 is the only DTA data.
- The 36 stage-2 topics are a subset of the official CLEF TAR 2019 DTA *training* split (72 topics = 2017/2018
  topics), i.e. the benchmark's intended training data for its DTA test, not an extra source. 6 of the 42 2018
  training topics have no usable criteria page and are not used (CD009925, CD011548, CD011549, CD011975, CD011984,
  CD012019). The 30 2018 test topics are never read; one of them, CD011686, is also a 2019 DTA test review (CLEF
  lists it in both the 2019 DTA training and test split).
- SYNERGY+ is not trained on (since 2026-11-24; D11).
- **Official 2019 development set (checked 2026-11-26 against github.com/CLEF-TAR/tar):** the overview calls the
  92 non-test reviews a *development set*: "72 DTA systematic reviews used in the 2017 and 2018 versions of the lab
  [...], as well as 20 different Intervention reviews were also collected and made available to the participants as
  a development set" ([evidence/kanoulas2019clef.md](evidence/kanoulas2019clef.md)). The 2019 DTA qrels
  (`full.train.dta.{abs,content}.2019.qrels`) are the union of 2017 and 2018: 80 topics = all 50 2017 topics + the
  30 2018 test topics, labels and candidate sets identical topic by topic to the 2018 `full.*.2018.qrels` files we
  read; nothing relabelled. 8 of the 2017 topics (CD007431, CD010771, CD010772, CD010775, CD010783, CD010860,
  CD010896, CD011145) are in the qrels but have no topic file from 2018 on; the README counts 72. Use the 72.
- **Our split of the development set (rule 2, decision 2026-11-26):** DTA part → stage-2 training; Intervention part →
  val. Paper wording: "we train on the DTA part of the official development set and develop on its intervention
  part". Val is not changed: it is the benchmark's intended development data, and every decision since November
  was made on it.
- **Stage 2 under rule 2, decided 2026-11-26 (user):** (a) use every DTA review of the 2019 development set (72 topic
  files, minus CD011686, also a test review); (b) fetch the criteria of the 11 topics missing them, leave out only
  those that cannot be found; **done 2026-11-26** (`scripts/fetch_dta_criteria.py` →
  `data/processed/cochrane_criteria_dta_extra.jsonl`, same source and parsing as the main file): all 11 found; 8 with
  the full methods criteria, 3 only with the abstract's "Selection criteria" (CD009925 paywalled; CD011548, CD011549
  page access "not-found"), as for 1 of the 36 topics used so far. Current review versions, as for the others. So
  stage 2 = 71 topics (72 − CD011686); **update:** the 5 abstract-only topics (CD008122, CD008691, CD009925, CD011548,
  CD011549) now have the full methods criteria from their free PMC copy of the same review version (PMC6532563,
  PMC7177243, PMC7086392, PMC6464762, PMC6464848; pages in `data/raw/cochrane_pmc/`, 3 saved by hand because PMC
  shows a reCAPTCHA to scripts; `fetch_dta_criteria.py --pmc`, criteria_source "pmc_full", 2,300–4,300 chars, CD008691
  13,183 incl. an embedded table). All 71 topics have full criteria. Embedded tables in criteria (stage 1: 64 of
  3,436 reviews, 1.2% of chars; stage 2: 8 of 71, ~10%; val: 0): **decided 2026-11-26 (user): removed in both stages, CLEF format** (CLEF's
  criteria files hold only the text of the sections, no tables; CD006715 1,982 chars in CLEF vs 46,649 on its Cochrane
  page). Both parsers (`scripts/fulltext_criteria.py`, `release/screener/cochrane.py`) skip elements whose id contains
  "-tbl-"/"-tblf-"; re-parsed from the cached pages: 195 of 7,550 criteria texts changed; stage 1: 64 of 3,436 reviews,
  1.0% of the criteria text (the other 3,372 reproduce the stored sections and hashes exactly), hashes updated in
  `release/labels/cochrane_reviews.tsv`; stage 2: 5 of the 36 old topics changed (CD008054, CD008691, CD009591,
  CD010542, CD010632). Old files backed up in the session scratchpad. `dta_reviews.tsv` is rewritten with the 71
  topics at the stage-2 rebuild. Paper: method.tex "Cochrane pretraining" and evaluation.tex "Benchmark" (the CLEF
  files are the published review's criteria, not protocols); (c) strict: remove every development-set record that is a record of a val or test
  review (D10), stricter than CLEF; the test set is never changed. Described in method.tex "Screening decisions"
  ("we take the development set as released, with cleaning ..."); counts there are placeholders until the rebuild.
  Original options, for the record: (a) all 72 DTA topics instead of the 36 2018-training ones: 25 of the
  30 2018 test topics have criteria, minus CD011686 (also a 2019 test review) → 60 topics; (b) the 11 topics
  without criteria in `data/processed/cochrane_criteria.jsonl` (CD009925, CD011548, CD011549, CD011975, CD011984,
  CD012019; CD011431, CD012165, CD012179, CD012281, CD012599): fetch criteria or leave out; (c) paper overlaps with
  other topics: keep them as CLEF does (needs a stage-2 exception to D10 and to the AGENTS.md rule) or remove them
  as now. Topic duplicates of test reviews stay out in any case.

**Evaluation (CLEF TAR 2019 Task 2; every record kept, title only where there is no abstract)**

| Set | Reviews | Records | Includes abs. / content | Use |
|---|---|---|---|---|
| Val: Intervention training reviews minus CD011571, CD012164 (also test) and CD008201 (no criteria) | 17 | 27,870 | 416 / 269 | All development decisions |
| Test: Intervention | 20 | 41,996 | 937 / 510 | Main results, scored once per frozen model |
| Test: DTA / Qualitative / Prognosis | 8 / 2 / 1 | 30,521 / 6,537 / 3,367 | 440 / 113 / 192 abs. (372 content in all) | Generalisation table, no tuning (decision 2026-11-25) |

- In the paper, state per table which labels a metric uses (abstract or content level).
- Related test reviews: qualitative CD011787 (parents' views on childhood vaccination) shares 862 records (40 of
  its 111 includes) with Intervention test review CD010038 (face-to-face vaccination education for parents). No
  training leak, but the two scores are not independent: mention when reporting the macro over all 31.
- **Two Intervention test reviews are also in the official development set** (checked 2026-11-26 on the official
  qrels): CD011571 is identical (146 records, 15 abstract-level includes in both); CD012164 has 55 records / 6
  includes in the development set and 61 / 7 in test (all 55 also in test). The overview calls the development
  reviews "different", so this looks like an organisers' error; not explained in the excerpts we have. We exclude both
  from val, so our models never see them. Any 2019 participant that trained or tuned on the Intervention development
  set saw (nearly) the test labels of these two. **When comparing with participant runs (FINDINGS entry 26), report
  the test macro over all 20 (official) and over 18 without CD011571 and CD012164** (robustness note; per-review
  scores are cached, so no extra scoring).

**Leakage guard (D10; release version since 2026-11-25)**

- Against every record (any label) of all 49 CLEF TAR 2019 reviews used for val/test (18 val including CD008201,
  20 test, 11 other types): no training review has the ID of a held-out review, and no training record is a
  held-out paper (same PMID, DOI or normalized title ≥ 30 characters). Asserted in `1_data.ipynb`.
- Removed on 2026-11-25 for the 11 other test reviews (`scripts/leakage_clef2019_other.py`,
  `results/leakage_clef2019_other/`): 478 stage-1 records (213 label 1, 265 label 0), dropped from
  `release/labels/cochrane_records.tsv`; in stage 2, 97 rows (90 by PMID, 7 by title; 35 includes, among them 5
  includes of test review CD012768 from the related topic CD009593), removed before negative sampling, so the
  excludes are a fresh sample (4,527 of the old 8,420 rows are unchanged). The Intervention reviews needed no
  change (guarded since 2026-11-21).
- The >20% shared-records rule is not used for the final data (decision in D10).
- Paper wording: "No training review is an evaluation review, and no paper of any evaluation review (any label)
  appears in the training data."

## Scope

- Decided 2026-11-25 (Decisions): interventional reviews stay the primary scope (all development decisions there);
  the other 11 CLEF TAR 2019 test reviews (DTA 8, qualitative 2, prognosis 1) are a held-out generalisation test
  with no tuning, compared per type with LGAR (table below). CLEF 2017/2018 DTA test sets are not used.
- Training data is mixed: stage 1 is interventional only, stage 2 is DTA. So "interventional only" holds for
  evaluation, not training. DTA is a review type seen in training (stage 2); qualitative and prognosis are unseen.
  (SYNERGY+, with its non-medical domains, is no longer trained on since 2026-11-24.)
- Leakage guard extended to the 11 other test reviews on 2026-11-25 (see "Data").

## Related work: draft (2026-11-25)

From a literature search on 2026-11-25 (four areas; all new entries in references.bib are UNVERIFIED until checked
against the paper). Numbers below are from abstracts or publisher pages; recheck before they go into the paper.
LGAR is one comparison among several, not the anchor.

### Draft structure (four paragraphs + positioning)

**1. LLMs for title/abstract screening.** Most work prompts large closed generative models for an include/exclude
label on a few reviews and reports sensitivity/specificity at one operating point, often with prompts tuned on the
same reviews `[guo2024automated, tran2024sensitivity, oami2024performance, matsui2024threelayer, cao2025prompt,
delgado2025transforming]`; ensembles `[sanghera2025ensembles, hilkenmeier2026agreement]`; end-to-end pipelines
`[cao2025ottosr]`. Syntheses: pooled sensitivity 0.81 `[kim2025metaanalysis]` to 0.92 `[xie2026metaanalysis]`;
"not yet ready for use", 89% of studies use GPT `[lieberum2025scoping]`. Known problems: sensitivity, prompt and
criteria wording sensitivity `[delgado2025transforming, dennstadt2024title]`, run-to-run variability even at
temperature 0 `[hida2026variability]`, dropped records `[delgado2025transforming, forbes2026mechascreener]`.
Reporting recommendations `[madeyski2026llm4screenlit]`.
Score outputs instead of labels: Likert / 0–100 / ordinal scores `[dennstadt2024title, sciurti2026compact,
forbes2026mechascreener]`, token probabilities `[mitchell2026tokenprob]`, none calibrated. Small or fine-tuned
models are rare: compact 8–9B prompted models, up to ~4 h per review locally `[sciurti2026compact]`; instruction-
tuned 7B `[robinson2023biosieve]`; 1.2B fine-tuned per review on that review's labels `[yamoah2026finetuning]`.
Only two LLM screening papers report on CLEF TAR `[wang2024zeroshot, jaumann2025lgar]`.

**2. Decision models.** Typed decision models return a probability over caller-defined options in one forward
pass, without generating text `[almeida2026jev, tang2026typed, onejev2026]`. Screening with Jev: two reviews, as
good as GPT-5 mini / GPT-6 Astra at ~1/13–1/170 of the cost `[matsui2026jev]`; 128 reviews with a dev/held-out
protocol, AUC 0.966, within 0.011 AUC of Claude Opus 5.5 at ~1/700 of the cost, a fixed threshold missed 95%
recall in 3 of 28 reviews `[jo2026labelfree]`; embedding-ordered screening with a stopping rule at corpus scale
`[suntoyo2026stopping]` (names open local models as future work). All three use a proprietary API.
Open Jev-like LoRA models `[weng2026ownjev]`. Caveats from the literature: no accuracy advantage of the typed readout
shown yet, gains are latency and cost `[tang2026typed]`; Jev's probabilities are not coherent
`[li2026beyondcalibration]`; reranker fine-tuning beats decision fine-tuning by 5–29 nDCG@10 at 0.6B–9B (tie at
27B), decision models better calibrated from 4B `[dinzinger2026systemone]`.

**3. Screening as ranking, and search beyond the Boolean query.** Pre-LLM: classifiers `[cohen2006reducing,
omaraeves2015using]`, active learning `[cormack2014evaluation, cormack2016scalability, vandeschoot2021asreview,
mao2024goldilocks]`, seed-driven ranking `[lee2018seed]`, neural and dense rankers `[wang2022neural,
mao2024dense]`, query generation `[wang2023generating]`, stopping `[cormack2016engineering, callaghan2020stopping,
li2020stop, lewis2021certifying, sneyd2021stopping, repke2026stopping]`; benchmarks `[kanoulas2017clef,
kanoulas2018clef, kanoulas2019clef, scells2017collection, kusa2023csmed]`. All rank the pool a Boolean query
returns. Building the query automatically `[scells2020automatic]` or with LLMs `[wang2023chatgpt]` loses recall
(0.33–0.50 vs 0.83 for expert queries on CLEF 2017/18), and reproducibility is disputed
`[staudinger2024reproducibility, wang2025reassessing]`; seed-based search needs real seeds `[wang2022seed]`.
Screening a whole database exists only for one fixed question, "is it an RCT?" `[thomas2021rct,
marshall2020trialstreamer]`, or as a one-month pilot `[tran2025directscreen]`. Dense biomedical retrieval
`[jin2023medcpt]`.

**4. Pointwise LLM scorers and efficient serving (NLP/IR).** Yes/no-logit readout `[nogueira2020monot5]`,
scalar head at the last token `[ma2024rankllama]`, ranking losses `[zhuang2023rankt5]`, graded labels
`[zhuang2024beyond]`. (Distillation `[sun2023rankgpt, schlatt2025rankdistillm, laitz2024inranker, hofstatter2020margin]`: not
cited since 2026-11-25.) Calibration `[guo2017calibration, zhao2021calibrate, kadavath2022know]`.
Shared-prefix serving `[kwon2023vllm, zheng2024sglang]`. Training without human labels `[dehghani2017weak]`;
our negatives come from PubMed related articles `[lin2007pmra]`.

**Positioning (what we add).**
- Open, small (0.8B to 9B) decision models instead of a proprietary API (all three Jev screening papers) or prompted
  8B+ models.
- Trained without labels of the target review: distant supervision from Cochrane inclusion lists.
- Evaluated on a shared benchmark with per-review ranking metrics at both label levels and thresholds fixed in
  advance; almost none of the clinical LLM screening literature reports CLEF TAR results.
- Fast enough to screen all of PubMed for an arbitrary review question (prior whole-database screening: RCT filter
  only), enabling search without a Boolean query (if phase 5 holds).

### What the search changes for us

- **Dinzinger et al. must be answered.** Their result directly challenges a decision readout at 0.6B–9B. Options:
  a reranker fine-tune (same data, same backbone, scalar/yes-no head) as an ablation; argue calibration for fixed
  thresholds and stopping; report calibration (ECE) ourselves. Add to Baselines / ablation ladder.
- **Do not claim the readout is better by nature** `[tang2026typed]`. Argue efficiency and domain adaptation; measure calibration rather than assume it `[li2026beyondcalibration]`.
- **Jo et al. 2026 is the closest prior work** (Jev, 128 reviews, held-out protocol, cost comparison). Read it in
  full; check whether its reviews overlap CLEF TAR 2019 and whether it gives per-review scores.
- **Run the Tang & Zheng 14-item checklist** against our paper before submission.
- **Metrics:** TNR@95 next to WSS@95 `[kusa2023wss]`; report the share of reviews below the 95% recall target at a
  fixed threshold `[repke2026stopping, jo2026labelfree]`; content-level recall is what changes review conclusions
  `[kusa2023outcome, norman2019impact]`. Human reference: single screening misses 13%, dual ~2.5%
  `[gartlehner2020single, wang2020error]`.
- **Framing for practice:** prioritisation / second screener under human oversight; the Cochrane Handbook does not
  yet recommend automatic exclusion `[lefebvre2025handbook, flemyng2025position, page2021prisma]`.
- **Contamination statement:** CLEF 2019 reviews and Cochrane reviews may be in Qwen3.5 / OneJev pretraining
  `[forbes2026mechascreener, madeyski2026llm4screenlit]`; state it alongside our leakage guard.
- **To check:** Bio-SIEVE training data (Cochrane?); Liu et al. arXiv:2512.11261 (possibly CLEF reviews);
  Mitchell et al. content (only the record was seen).

## Related work: comparable results

**CLEF TAR 2019 Intervention, 20 test reviews, 41,996 records, abstract-level labels, macro over reviews.**
Same setting as ours: LGAR's Table 1 gives 41,996 records and 5.49% mean inclusion rate, which is exactly
the macro inclusion rate of our `abs.qrels` (content-level: 2.92%). Values in percent. Machine-readable copy:
[related_results_tar2019.csv](related_results_tar2019.csv).

| Group | System | Model | Training | MAP | TNR@95 | R@10% | R@20% | WSS@95 | WSS@100 | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| Floor | Random order | – | – | 6.8 | 10.2 | 10.5 | 20.0 | 6.6 | 7.6 | LGAR T7 |
| Lexical | BM25, Boolean query | – | – | 15.4 | – | 26.4 | 41.7 | 28.9 | 26.4 | Wang '23 T2 |
| | BM25, review title | – | – | 21.1 | – | 39.9 | 55.4 | 35.1 | 29.6 | Wang '22 T1 |
| | BM25, review title (ours) | – | – | 22.3 | 39.5 | 46.2 | 60.7 | 33.3 | 28.7 | FINDINGS 1 |
| | BM25, title + research questions | – | – | 24.9 | 44.6 | 48.1 | 62.3 | 41.0 | 31.7 | LGAR T7 |
| | Best CLEF 2019 run (Sheffield) | – | – | 29.3 | – | 54.2 | 72.3 | 45.8 | 38.1 | Wang '22 T2 |
| Zero-shot neural | BERT cross-encoder | BERT-base | none | 16.0 | – | 32.8 | 50.4 | 36.2 | 33.3 | Wang '22 T1 |
| | monoT5, title query | T5-3B | MS MARCO | 36.0 | 63.7 | 62.6 | 76.8 | 59.0 | 53.8 | LGAR T7 |
| Dense | Dense retriever, no feedback | BioLinkBERT | CLEF train | 38.8¹ | – | – | – | – | – | Mao '24 T1 |
| Fine-tuned | BioBERT cross-encoder, title query | BioBERT | CLEF train (20 reviews) | 45.6 | – | 73.7 | 84.2 | 64.6 | 57.9 | Wang '22 T2 |
| | Same, LGAR replication | BioBERT-large | CLEF train | 45.9 | 70.8 | 73.3 | 84.2 | 66.8 | 53.6 | LGAR T7 |
| | Same, Boolean + ChatGPT query fusion | BioBERT | CLEF train | 44.6 | – | 65.1 | 78.9 | 57.8 | 52.9 | Wang '23 T2 |
| LLM zero-shot | QA framework, published | GPT-3.5 | none | 45.0 | – | 69.7 | 80.8 | 59.2 | 51.9 | LGAR T7 |
| | QA framework, re-run, abstract criteria | Llama-3.3-70B | none | 47.1 | 67.1 | 71.1 | 82.8 | 62.7 | 54.2 | LGAR T7 |
| | QA framework, re-run, LGAR criteria | Llama-3.3-70B | none | 50.4 | 68.4 | 73.2 | 83.8 | 65.2 | 49.8 | LGAR T7 |
| | LGAR (title, monoT5) | Llama-3.3-70B | none | 55.0 | 75.0 | 76.9 | 88.9 | 68.6 | 63.2 | LGAR T7 |
| | **LGAR (title + RQ, monoT5)** | Llama-3.3-70B | none | **56.8** | **75.0** | **78.6** | **88.4** | **70.7** | 61.9 | LGAR T7 |
| | LGAR + CoT | Llama-3.3-70B | none | 54.3 | 74.2 | 76.6 | 89.0 | 69.1 | 62.2 | LGAR T7 |
| Ours | Jev, LGAR input | jev-1.14 | none | 57.9 | 74.7 | 77.8 | 86.8 | 66.3 | 62.1 | FINDINGS 1 |
| | **Jev, review abstract w/o results** | jev-1.14 | none | **61.2** | **76.8** | 78.3 | 88.1 | 68.1 | **64.8** | FINDINGS 3 |

¹ AP only; label level not stated. With simulated relevance feedback 41.0 (uses labels, not zero-shot).

**Other CLEF TAR 2019 review types** (MAP / TNR@95%, LGAR Table 7):

| System | DTA (8) | Qualitative (2) | Prognosis (1) |
|---|---|---|---|
| BM25 (title + RQ) | 16.7 / 50.5 | 6.9 / 38.3 | 9.2 / 15.3 |
| monoT5 | 20.4 / 64.0 | 15.0 / 64.2 | 18.5 / 43.9 |
| BioBERT fine-tuned | 35.4 / 76.0 | – | – |
| QA framework, re-run (LGAR criteria) | 35.9 / 77.5 | 22.4 / 66.6 | 57.5 / 71.8 |
| LGAR (title + RQ) | 38.1 / 76.8 | 29.1 / 86.6 | 67.9 / 83.6 |

LGAR on all 31 test reviews, by LLM (MAP / TNR@95%, Table 3): Llama-3.1-8B 42.3 / 69.6; Qwen2.5-32B
47.6 / 73.4; Qwen2.5-72B 50.2 / 73.0; Llama-3.3-70B 50.6 / 76.5; Mistral-123B 48.4 / 70.8. Cost: ~7,345 A40 +
~3,664 A100 GPU hours for all LGAR experiments (Appendix A.5).

**Not comparable (do not put in the table):**
- Wang et al., ECIR 2024: binary metrics only (balanced accuracy, recall, WSS at their threshold), 40
  intervention topics (train + test).
- LGAR's SYNERGY results (40.7 MAP): old 26-review SYNERGY. Comparable only if we score the same 26 reviews
  (appendix, decision 2026-11-24).
- Matsui & Takaesu 2026 (`[matsui2026jev]`, Jev zero-shot): two bipolar-disorder reviews, 4,527 records,
  sensitivity/specificity at a 50% cutoff only.
- Akinseloyin et al.'s own BM25 and Sheffield rows: different runs from Wang's; use Wang's tables.

**Gaps we can claim:**
- No published content-level (finally included studies) results on this benchmark.
- No published LLM-based screener below 8B parameters; no throughput or cost figures except GPU hours.
- No published threshold-fixed-in-advance sensitivity/specificity on this benchmark.

**Verification:** LGAR Table 7 checked against the PDF text; Wang '22 Tables 1–2 and Wang '23 Table 2 from
the papers' HTML versions; Mao '24 from its HTML version. Wang '22 fine-tuned BioBERT (45.6) agrees with LGAR's
citation of it.

## Baselines

Status: proposed (2026-11-22), not decided. Run every baseline ourselves on the same records with
the same tie-breaking, keeping per-review scores, so they get CIs and paired tests. Copied numbers only go in the
related-work table.

| Baseline | Question it answers | Priority | Status |
|---|---|---|---|
| Random, BM25 | Floor | must | done |
| Official CLEF TAR 2019 runs (Sheffield zero-shot; Padua, Amsterdam with feedback) | Best shared-task system, per-review and content-level | must | done, test only (FINDINGS 26) |
| MedCPT cross-encoder and bi-encoder (zero-shot, title query) | Is a biomedical reranker enough? | must | done, val + test (FINDINGS 27) |
| Qwen3-Reranker 0.6B / 4B (zero-shot) | Same input/output shape and size as our models, general relevance training: what does screening training add? | must | **Done (FINDINGS 44, 46).** Earlier status: **running (2026-11-29):** `runs/baselines-qwen.sh` (download 23:00 UTC, then val + all 31 test reviews once), scorer `scripts/score_baseline_vllm.py reranker` (model-card format, task instruction fixed before scoring, fp32 yes/no readout). Outputs `runs/baselines/qwen3-reranker-{0.6b,4b}/vllm/` |
| Qwen3.5 instruct, prompted yes/no probability | Same backbone without fine-tuning | **dropped (user, 2026-11-29)** | Not needed for the paper. The 0.8B was scored (val + test 31, FINDINGS 44: MAP abs 16.9 test) and stays on record; 4B / 9B not run (night job stopped during the Qwen3.5-4B download, partial file removed). `runs/baselines-qwen.sh` restarted for Qwen3-Reranker-4B zero-shot only |
| LGAR re-run from released code (Llama-3.3-70B) | Per-review scores and CIs for the main prior work | must | done, test (FINDINGS 28): 56.8 MAP abs as published; LLM via OpenRouter CoreWeave fp16. Other 11 test reviews (DTA/qualitative/prognosis) done 2026-11-28 with LGAR's own info.json per type, $25.69 (FINDINGS 42) |
| One frontier API LLM (binary + graded) | Upper reference with cost | must (subset if costly) | dropped (2026-11-29): Jev and LGAR (Llama-3.3-70B) cover large zero-shot models on the same records; a subset would break same-records comparison |
| Jev zero-shot | Commercial decision model reference | must | done (test) with the LGAR input and the review abstract (entries 1, 3), not with our models' request. **Done, test (2026-11-28, FINDINGS 40):** MAP 53.8 abs / 62.0 content, $3.19; other 11 test reviews done too (FINDINGS 42, $2.12) (`scripts/jev_release.py`, cache `results/jev_release/test/`, one record per call, one run; Jev is not deterministic, FINDINGS 39): test once with the release request (full-text criteria as state, record in the question; `data/release/rows/benchmark/test.jsonl`, est. $4.3 at one record per call). **Val is not rerun now (user, 2026-11-28):** entry 9 used the old request (record in the state); rerun val ($1.6 est.) with the release request if a Jev val/test pair in one format is needed |
| monoT5-3B | LGAR's re-ranker | nice | done, test (FINDINGS 28): 37.2 MAP abs |
| PubMedBERT/BioBERT cross-encoder on our train data | Older supervised approach given the same training data | nice | dropped (2026-11-29) |
| Qwen3-Reranker fine-tuned on our train data | Equal-size, equal-data control | nice | **Done (2026-12-01, FINDINGS 46, 51):** 0.6B (3 seeds), 4B and 8B (seed 1), continued-adapter recipe, val + all 31 test reviews; ours ranks better on test at every size (MAP abs −4.1 / −2.0 / −3.2 for the reranker, CIs exclude 0), ties on val; paper appendix app:reranker. Zero-shot Reranker-8B not scored (open, ~1 GPU-h). Earlier status: **running (2026-11-29, user):** 0.6B, our recipe (Cochrane → DTA, lr 1e-4, LoRA r16, CE + Brier, last step), 3 seeds, `runs/reranker-ft.sh` → `scripts/train_reranker.py`; differs only in start weights and input format (reranker model-card format, no augmentation). Val in vLLM; test once after the val check. **Update 2026-11-29 (user): retrained with the continued-adapter recipe, 3 seeds, then test once (`runs/retrain-test.sh`).** Earlier: GPU time went to the continued-adapter check of stage 2 (`runs/stage2-continued.sh`, 0.8B, 3 seeds, val only: stage-1 LoRA trained further vs merged + new LoRA, which was never justified) |
| QA framework (Akinseloyin) | Per-criterion questions (cf. entry 8) | optional | not rerun (decision 2026-12-11): compared with its published per-review results (FINDINGS 56, 71; app:qa). LGAR re-ran it |
| Active learning (ASReview / CAL), separate table | Practitioner standard; uses labels. Framed as a different setting, complementary (decision 2026-11-24) | optional | CLEF 2019 feedback runs scored (FINDINGS 26) |

## Possible extra data

- **Chan et al. 2025 (Research Synthesis Methods):** >8,600 Cochrane reviews, ~540k abstracts, three-level
  labels (excluded at title/abstract, excluded at full text, included). Could give title/abstract-level labels for
  Cochrane training (entry 19) or a second test set. Check overlap with CLEF TAR and our Cochrane train set, and
  whether their model is released.
- **CSMeD (NeurIPS 2023 D&B):** meta-dataset of 325 reviews, includes CLEF collections.

## Evaluation notes

- Report both label levels (CLEF TAR abstract-level, content-level) and name them in every table.
- Ranking metrics as in LGAR (MAP, TNR@95%, R@k%, WSS@95/100%), plus sensitivity/specificity at a threshold
  set leave-one-review-out, plus missed finally-included studies (lost evidence, cf. LLM4SCREENLIT).
- Efficiency: records/s and cost per review for every baseline; MAP vs throughput plot.

## Writing conventions: model names (2026-12-14)

User: "the model of the main text", "our model" etc. made consistent. Applied to the whole paper on 2026-12-14.

- **PicoJev** (with the size when it matters: PicoJev-0.8B, -4B, -9B): our fine-tuned models with the final recipe,
  the models of Table tab:main. Replaces "our (fine-tuned) models", "the fine-tuned model", "the model of the main
  text", "the criteria-only model", "the 0.8B model".
- **the base model(s)** in the text for the untrained starting models (user, same day: "base model" over OneJev):
  "the base model of the same size", "the 9B base model". The name OneJev only where the model is introduced
  (Method), as a starting point ("Qwen3 and OneJev on Qwen3.5") and as table row labels (OneJev-0.8B, group header
  "OneJev (base)"); captions link them ("the base models (OneJev)"). In tables, the fine-tuned row under OneJev-X is
  labelled PicoJev-X (not "fine-tuned").
- **"the base models and PicoJev"** where both are meant (reranker comparison, per-criterion questions, SYNERGY+), or
  **"the decision models"** when the point is the model type against rerankers. Not "our models".
- **Ablations**: PicoJev + what changed ("PicoJev-0.8B trained with the title", "PicoJev-0.8B trained on CLEF TAR
  alone"); the bare name only for the reported models. "the 0.8B base model trained on ..." when the text describes
  how the ablation was built from the starting model.
- "Our" only for the method: our recipe, our training data, our code.

## Writing conventions: confidence intervals (2026-12-11)

How the paper text writes the 95% bootstrap confidence interval of a paired difference. Checked against the paper
on 2026-12-11: 29 intervals in results.tex, search.tex, appendix.tex and the Limitations paragraph of
acl_latex.tex, all in this form. No table holds an interval.

- **Form:** square brackets, lower bound first, comma: `7.6 points [3.3, 12.2]`. The bracket follows the difference
  it belongs to, after the unit if there is one.
- **Label:** "95\% CI" at the first interval of every paragraph, the later intervals of that paragraph bare. In
  running text `by 4.2 points (95\% CI [1.0, 8.1])`; inside a parenthesis `(difference 2.5, 95\% CI [0.8, 4.5]; ...)`.
  The notation is defined once in Evaluation, at the end of "Metrics": "We report the 95% bootstrap confidence
  interval of each difference in square brackets after it".
- **Always after a difference:** when the text gives two values instead of a difference, the signed difference is
  added before the bracket: `TNR@95\% 81.9 vs 76.0, $+$5.9 [1.3, 11.5]`.
- **Signs:** a difference in a parenthetical list carries its sign (`$+$3.3`, `$-$3.9`); in prose the direction is in
  words ("3.5 points above") and the number has no sign. A bound has a minus sign when negative and never a plus
  sign: `[$-$4.8, 7.8]`.
- **Brackets only for confidence intervals.** Ranges (seeds, smallest to largest value, interquartile range,
  thresholds) are written "53.0 to 54.0".
- **Interval and significance are different statements.** The intervals are not corrected for multiple comparisons;
  "significant" always means the Holm-corrected randomization test (p < 0.05). A difference is not called
  significant because its interval excludes zero (example: PicoJev-0.8B vs Jev, abstract-level TNR@95%, $+$8.0
  [3.3, 12.9], Holm p = 0.054, `results/test_all/markers.csv`).
- **Tables and figures:** a table that gets intervals uses the same brackets with "95% CI" in the column header or
  the caption; a figure with whiskers says in its caption what they are (Figure 1 does).

Basis (user: is this a convention, would a reviewer recognize it): nine ACL 2025/2026 papers that report bootstrap
95% CIs, found by web search, read on 2026-12-11. Seven write numeric intervals: five as `[lower, upper]`, two in
parentheses (`0.83 (0.80,0.85)`, `49.6(49.0-50.1)`). In all five bracket papers the label "95% CI" stands next to
the interval: repeated in the text (`(95% CI: [14.3%, 18.3%])`) or as a table column header. None defines the
bracket once and then writes it bare throughout, hence the label per paragraph. Small sample, not random, and most
of these papers have their intervals in tables. Bracket papers: aclanthology.org/2025.findings-acl.641,
2026.acl-long.1229, 2026.acl-long.364, 2026.findings-acl.1085, 2026.findings-acl.1964; parentheses:
2025.findings-acl.1136, 2025.findings-acl.925; no interval per value: 2026.acl-long.1590, 2025.acl-long.942.

## Future work: notes for the paper (started 2026-12-14, user)

Collected for the Conclusion / a future-work paragraph; nothing here is decided or run. "Proposed" marks points the
user has not named.

- **Full text (user, 2026-12-14).** Screening at the full-text stage, the second stage after title and abstract.
  Proposed detail, to check before it is written: the Cochrane stage already trains on content-level decisions (made
  after full text) but shows the model only title and abstract; the open points are where the full texts come from
  (open-access subset only), input length and speed per record, and labels (Chan et al. 2025 have three levels, see
  "Possible extra data").
- **Relevance judgements for the unjudged records outside the Boolean search** (Conclusion, open question 1;
  Discussion paragraph 4). The expert assessment is the first step.
- **Per-review stopping rules** instead of a fixed threshold (Conclusion, open question 2; Discussion paragraph 5).
  User, 2026-12-14 (TODO in paper commit 8847ab6): labelled records of the review might help to derive the threshold,
  since the score needed for 95% recall depends strongly on the review (PicoJev-9B: 0.02 to 0.96 over the 31 test
  reviews, FINDINGS 66). In the Discussion as one sentence ("could set this threshold"); not run. Proposed test on cached scores, no GPU: set the
  threshold from the first n records a reviewer would label in ranking order and report recall per review on val.
- **CLEF TAR Subtask 1 as the benchmark for future systems (user, 2026-12-14: "yes add the subtask 1 sentence";
  in the Discussion, end of paragraph 4).** Recommendation given: yes, as a complement to Subtask 2, but not argued with "Subtask 2 saturates": the
  best abstract-level MAP there is 60.7 and systems still differ significantly. The argument that holds: Subtask 2
  scores only the records of the Boolean search, so it cannot reward a system cheap enough to screen beyond it, and
  Subtask 1 has more headroom (R@100 39.0 to 62.1, MAP 17.5 to 50.9 in tab:subtask1). Caveat to state with it: the
  Subtask 1 labels hold only studies the reviews found, so they measure recall, and precision needs new judgements.
- Proposed: **criteria from the protocol instead of the published review** (E9 in "Planned evaluations"); the
  Discussion claims use at protocol stage without this experiment.
- Proposed: **first-stage retrieval** beyond the Boolean query: the candidates hold 93.2% of the includes, so the
  limit is the retrieval (Discussion paragraph 4); the trained asymmetric retriever noted on 2026-11-24 belongs here.
- Proposed: **cascade of sizes at PubMed scale** (0.8B filter, 9B on the rest); cut from the paper on 2026-12-02 and
  from the Discussion on 2026-12-14.
- Proposed: **non-binary screening questions** (include / exclude / decide on full text), exploratory on val so far
  (app:reranker).

## Ideas / to write

- Possible title (2026-11-24): "Screening criteria is all you need for zero-shot biomedical literature
  screening". Caveats: grammar ("criteria are"); our own results favour the review abstract over structured
  criteria (FINDINGS entries 2–5), so the claim needs a matching result or a reworded title; "zero-shot" means
  per review (the model is fine-tuned on other reviews) and needs defining; "X is all you need" is overused.
- Possible title (2026-11-24, preferred so far): "A Review Description Is All You Need: Small Decision Models
  for Zero-Shot Title/Abstract Screening". Matches the result that a short review description (title + abstract
  without results) beats structured criteria; still needs "zero-shot" defined as per review.

## References

**Reference list: [references.bib](references.bib)** (started 2026-11-24). Rules:
- Every paper cited in these notes, FINDINGS or the paper gets a BibTeX entry there; cite by key here, e.g.
  `[jaumann2025lgar]`.
- **Evidence for every citation (2026-11-25):** each cited work has `paper/evidence/<bibkey>.md` with the sentence(s)
  of ours that cite it and verbatim excerpts from the original source (no summary, no paraphrase) that support each
  claim. Write it in the same edit as the citation. Format and the list of missing files: `paper/evidence/README.md`.
- Bibliographic details must come from the paper itself (ACL Anthology, publisher, arXiv). Entries not yet checked
  carry `note = {UNVERIFIED: ...}`; check and remove the note before the paper is submitted.
- Prefer the published version over arXiv; keep the DOI or Anthology URL.
- Datasets and models with a citation request (SYNERGY, MedCPT, Qwen3.5, OneJev) are cited as their authors ask.

Plain list (kept until all entries are in the .bib):

- Jaumann, Wiedholz, Friedrich. LGAR: Zero-Shot LLM-Guided Neural Ranking for Abstract Screening in Systematic
  Literature Reviews. Findings of ACL 2025. https://aclanthology.org/2025.findings-acl.412/
- Wang, Scells, Koopman, Zuccon. Neural Rankers for Effective Screening Prioritisation in Medical Systematic
  Review Literature Search. ADCS 2022. https://arxiv.org/abs/2212.09017
- Wang, Scells, Potthast, Koopman, Zuccon. Generating Natural Language Queries for More Effective Systematic
  Review Screening Prioritisation. SIGIR-AP 2023. https://arxiv.org/abs/2309.05238
- Wang, Scells, Zhuang, Potthast, Koopman, Zuccon. Zero-shot Generative Large Language Models for Systematic
  Review Screening Automation. ECIR 2024. https://arxiv.org/abs/2401.06320
- Mao et al. Dense Retrieval with Continuous Explicit Feedback for Systematic Review Screening Prioritisation.
  SIGIR 2024. https://arxiv.org/abs/2407.00635
- Akinseloyin, Jiang, Palade. A question-answering framework for automated abstract screening using large
  language models. JAMIA 31(9), 2024. https://doi.org/10.1093/jamia/ocae166
- Kusa et al. CSMeD: Bridging the Dataset Gap in Automated Citation Screening for Systematic Literature
  Reviews. NeurIPS 2023 D&B. https://arxiv.org/abs/2311.12474
- Chan et al. A comprehensive systematic review dataset is a rich resource for training and evaluation of AI
  systems for title and abstract screening. Research Synthesis Methods, 2025.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12527522/
- Jin et al. MedCPT: Contrastive Pre-trained Transformers with Large-scale PubMed Search Logs for Zero-shot
  Biomedical Information Retrieval. https://arxiv.org/abs/2307.00589
- LLM4SCREENLIT: Recommendations on Assessing the Performance of LLMs for Screening Literature in Systematic
  Reviews. https://arxiv.org/abs/2511.12635
- Sanghera et al. High-performance automated abstract screening with large language model ensembles. JAMIA
  32, 2025. https://doi.org/10.1093/jamia/ocaf050
- Cao et al. Automation of Systematic Reviews with Large Language Models (otto-SR). medRxiv 2025.
  https://doi.org/10.1101/2025.06.13.25329541
- Matsui, Takaesu. Title and Abstract Screening for Systematic Reviews with Jev, a Decision Model: Comparison
  with Generative Large Language Models. Information 17(11), 1160, 2026. https://doi.org/10.3390/info17111160
  `[matsui2026jev]`. Closest prior work: zero-shot Jev for screening, 4,527 records from two bipolar-disorder
  reviews; at a fixed 50% cutoff sensitivity/specificity 99.6/98.9 and 93.2/93.5; similar or better than
  GPT-5 mini and GPT-6 Astra at US$0.043 vs 0.57 vs 7.39 per 1,000 records. Not comparable to our table
  (different records, binary metrics); cite in the framing.
