# Paper notes

Working notes for the ACL paper on decision models for title/abstract screening. Experiments and their
results stay in [FINDINGS.md](../FINDINGS.md); this file collects what the paper will say, the related work
it compares against, and decisions about framing. Newest decisions at the top of each section.

## Framing

- **Topic:** small, open decision models (typed question in, probability out) for title/abstract screening
  of systematic reviews, compared with LLM pipelines and classical rankers.
- **Role of the Jev input analysis (FINDINGS entries 1–8):** preparation for fine-tuning, i.e. finding which
  review information the trained models should get. Not a contribution on its own; at most a section or
  appendix on input information.
- Candidate contributions (to decide):
  1. Which review information a decision model needs (review abstract > structured criteria; outcome
     criteria hurt).
  2. Training data: SYNERGY+ plus Cochrane distant supervision; final vs title/abstract labels
     (entries 14, 17–19).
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
- [ ] Ablation ladder for the final recipe, each step 3 seeds, last checkpoint (see decision log):
      SYNERGY+ only → + Cochrane → + review-first slot readout → + distillation → + chosen input.
- [ ] Slot model from base Qwen3.5-0.8B (separates OneJev pretraining from the readout change).
- [ ] 4B with the same final recipe (the large model; also the teacher).
- [ ] Freeze: final 0.8B and 4B configuration and checkpoints, written here with date and run names.

**Phase 3: Baselines** (see "Baselines"; can run in parallel with phase 2)
- [ ] Must-have baselines on val and test with per-review scores.

**Phase 4: Test, once**
- [ ] Frozen models on the 20 test reviews, both label levels; thresholds set leave-one-review-out.
- [ ] Generalisation: SYNERGY+ test split; other CLEF TAR 2019 review types if the scope decision says so.

**Phase 5: Search without a Boolean query** (design below)
- [ ] Before phase 2 ends: reserve held-out Cochrane reviews (not trained on) for this experiment.
- [ ] PMIDs of included/excluded studies for val/test reviews; reachability analysis on val.
- [ ] Pilot retrieval + expansion on one val review, then the 20 test reviews and the held-out reviews.

**Phase 6: Write.** Efficiency table, error analysis (missed includes), limitations.

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-11-23 | Stage 2 (abstract-level adaptation) on the CLEF TAR 2018 Task 2 *training* topics (36 Cochrane DTA reviews), not on the val reviews; the 30 2018 *test* DTA topics and the 2019 DTA/qualitative/prognosis reviews stay held out | Same gain as cross-fitting on val (+9 WSS@95% abs; FINDINGS entries 23, 25) and val stays clean. Cost: the 2018/2019 DTA tests become "new reviews of a type seen in stage 2"; only qualitative and prognosis (3) stay unseen types |
| 2026-11-23 | Teacher for distillation: OneJev-9B (step 423) after DTA stage 2; students 0.8B, then 4B | Best model on val (entry 22); the teacher sees no val/test labels, so students stay zero-shot. FINDINGS open question 32 |
| 2026-11-22 | Search without a Boolean query on PubMed: dense retrieval from the review description, model screening, expansion via similar articles with a stopping rule; evaluated on CLEF TAR test reviews and held-out Cochrane reviews | Cheap enough at 0.8B; PubMed is the standard source and easy to retrieve; expansion avoids a full scan. Date limit per review (agreed). Design below |
| 2026-11-22 | Two model sizes: 4B for quality (and as teacher), 0.8B for PubMed-scale screening | Throughput; see decision log D8 |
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
| D3 | Train reviews: all 92 SYNERGY+ train reviews, including those with only final labels | 46 reviews; only title/abstract-labelled reviews (entries 11, 14) | More reviews ≈ same; dropping final-label reviews worse on every metric | Partly (seeds for 14?) | Check seed counts |
| D4 | Add 3,436 Cochrane reviews as distant supervision (included studies vs PubMed similar articles) | SYNERGY+ only (entry 17) | +7.1 MAP abs, +12.2 MAP content, 3 seeds; abstract-level WSS@95 −3.3 (entry 19: final-decision labels) | Yes for MAP; WSS@95 abs trade-off to report | Title/abstract-level Cochrane labels (Chan et al. 2025) could address entry 19 |
| D5 | Schedule: warmup 60 steps, 1 epoch, learning rate decaying to 0, report last checkpoint | No warmup (collapse, entry 11); longer training; best-step selection | Warmup prevents collapse (entry 13); decaying schedule ends at best checkpoint (entry 18) | Yes | – |
| D6 | **Review first in the input** (prefix shared by all records of a review) | Record first (Unsloth default) | Trained review-first ≈ record-first (−1.3 MAP abs, within noise; entry 20c, 1 seed). A model must be served in its training order (20a) | No (1 seed) | 3 seeds review-first vs record-first |
| D7 | **Causal slot readout** (answer from A/B logits at the last token; OneJev code) instead of the Clef all-token head | Clef head; block-bidirectional slot model; several articles per request (entry 21) | Clef head cannot use vLLM's prefix cache. Slot model 256 vs 133 rec/s (1.9×), MAP abs 58.4 vs 55.3 (1 seed); WSS@95 abs −2.8 | No (1 seed, several factors at once) | Seeds 2–3; run from base Qwen3.5-0.8B |
| D8 | **Two sizes: 4B (quality, teacher) and 0.8B (PubMed scale)** | 9B ceiling run prepared, not run | 0.8B with Cochrane ≈ 4B without (entry 18); PubMed pass 37 h (0.8B slot) vs ~17 days (4B, Clef) | Partly | 4B with the final recipe; throughput of 4B as slot model; optional cascade (0.8B over PubMed, 4B on the top-k) |
| D9 | Distillation 4B → 0.8B (target 0.5 × label + 0.5 × teacher) | Hard labels; constant soft targets (entries 15–16) | +2.6 MAP, gain is the teacher's knowledge | Yes without Cochrane | Combine with Cochrane (open question 17) |
| D10 | Leakage guard: drop train reviews/papers overlapping val/test (same title, >20% shared records, same PMID/DOI/title) | – | Checked at train time (0 overlaps) | Yes | Extend to any new test set (other review types, PubMed experiment) |

For the paper: one "model development" table (rows D2–D9 as an ablation ladder on val, 3 seeds each), plus a
paragraph on D6–D7 that explains why serving cost drove the architecture.

## Experiment: search without a Boolean query (PubMed)

**Claim to test:** the 0.8B model is cheap enough that a search no longer needs a hand-built Boolean query:
retrieve candidates from the review description, let the model screen them, and expand through PubMed similar
articles until nothing new passes. It should find included studies a Boolean query misses, at a comparable
reading workload.

**Pipeline (proposed 2026-11-22):**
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

**Larger evaluation: held-out Cochrane reviews.** Reserve a few hundred of the Cochrane reviews from training
(**decide before the final training run**, phase 2). For each, run the pipeline over date-limited PubMed and
measure recall of its included studies (well defined without a candidate set) and the number of flagged records.
Baseline workload: the number of records the review actually screened (PRISMA numbers in "Results of the
search"). This takes the claim from 20 reviews to hundreds; CLEF stays the setting with a Boolean comparison.

**Risks / checks:**
- Title-only records (11.7M) rank worse (MAP abs 51.9 vs 67.0 on val sample, entry 21).
- Off-topic false positives: 4B flags 0.4% of off-topic records at its 95%-sensitivity threshold. With expansion
  each false positive also pulls in its neighbours; the stopping rule must not let this run away (budget cap).
- Leakage: held-out and test reviews must be absent from training, including their included studies (guard D10).
- E-utilities rate limits (10 requests/s with an API key) and caching of every `elink` response.

**Steps:**
1. Resolve PMIDs of the included/excluded studies of the 20 test and 17 val reviews (DOI/title matching); recount
   inside vs outside the candidate set, with the date limit.
2. Reachability analysis on val (seeds from MedCPT and from Best Match; 1–3 hops).
3. Reserve the held-out Cochrane reviews before the final training run.
4. Tune t and p on val; pilot the pipeline on one val review; then the 20 test reviews and the held-out reviews.
5. Exhaustive PubMed scan for 1–2 reviews as the ceiling.

## Validity issues to settle before writing

- **Inputs were selected on the test reviews.** Entries 2–8 used the 20 CLEF TAR test reviews (the
  "subset" is 10 of them). For the paper: repeat the input choice on the 17 val reviews, fix configurations
  and checkpoints in advance, score test once.
- **Fine-tuned models are not yet scored on test.** Only val numbers exist (55–60 MAP abstract-level).
- **WSS@95% vs LGAR:** best Jev input beats LGAR on MAP (61.2 vs 56.8) but not on WSS@95% (68.1 vs 70.7).
  Report all metrics, not only those we win.
- **Seeds and statistics:** 3 seeds per trained setup; paired bootstrap over reviews; correct for multiple
  comparisons.

## Scope (open)

- Proposed: interventional reviews stay the primary scope (all development decisions there); other CLEF
  TAR 2019 review types (DTA 8, qualitative 2, prognosis 1) and CLEF 2017/2018 (DTA) as a held-out
  generalisation test with no tuning. LGAR reports per-type results (table below), so the comparison exists.
- Training data is already mixed (SYNERGY+ spans several domains; Cochrane likely includes DTA reviews), so
  "interventional only" holds for evaluation, not training.
- If other review types are added: extend the leakage guard (SYNERGY+, Cochrane train set) to their reviews.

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
- LGAR's SYNERGY results (40.7 MAP): old 26-review SYNERGY, not our SYNERGY+ test split.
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
| MedCPT cross-encoder (zero-shot) | Is a biomedical reranker enough? | must | – |
| Qwen3-Reranker 0.6B / 4B (zero-shot) | Same input/output shape and size as our models, general relevance training: what does screening training add? | must | – |
| Qwen3.5 instruct, prompted yes/no probability | Same backbone without fine-tuning | must | – |
| LGAR re-run from released code (Llama-3.3-70B) | Per-review scores and CIs for the main prior work | must | – |
| One frontier API LLM (binary + graded) | Upper reference with cost | must (subset if costly) | – |
| Jev zero-shot | Commercial decision model reference | must | done (test) |
| monoT5-3B | LGAR's re-ranker | nice | – |
| PubMedBERT/BioBERT cross-encoder on our train data | Older supervised approach given the same training data | nice | – |
| Qwen3-Reranker fine-tuned on our train data | Equal-size, equal-data control | nice | – |
| QA framework (Akinseloyin) | Per-criterion questions (cf. entry 8) | optional | LGAR re-ran it |
| Active learning (ASReview / CAL), separate table | Practitioner standard; uses labels | optional | – |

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

## Ideas / to write

- 

## References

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
