# Small decision models for zero-shot title/abstract screening

Code for the paper. A decision model reads a review's selection criteria and one record (title and abstract) and returns
P(include). We fine-tune OneJev models (Qwen3.5, 0.8B / 4B / 9B) in two stages and rank each review's records by
that probability. "Zero-shot" means per review: no label of a benchmark review is used to train or screen it.

## Recipe

| Step | Data | Training |
|---|---|---|
| Stage 1 | 4,980 Cochrane reviews of every type: criteria, included studies (label 1), PubMed similar articles of them (label 0), 1 per included study, 166,609 rows | LoRA r16 on OneJev, 1 epoch, lr 1e-4, 3% warmup, cosine to 0 |
| Stage 2 | DTA part of the CLEF TAR 2019 development set (71 Cochrane DTA reviews), all 7,119 abstract-level includes + 1 sampled exclude each, 14,238 rows | the stage-1 LoRA continued (no merge), 1 epoch, lr 1e-4, 10% warmup, cosine to 0 |

The reported model is always the last checkpoint. The review is the state of OneJev's slot prompt and the record is
part of the question, so the review prefix is computed once per review when serving with a prefix cache.

## Layout

```
screener/         prompt, data, Cochrane download, training/scoring (OneJev), metrics
labels/           Cochrane review DOIs, record PMIDs and labels (no text)
notebooks/
  1_data.ipynb        benchmark, stage-1 and stage-2 rows
  2_train.ipynb       stage 1 -> stage 2 for one model size and seed (and the ablations), val scored after each stage
  3_evaluate.ipynb    val comparisons over seeds; test scores of frozen models (20 intervention + 11 other reviews)
  4_serve_vllm.ipynb  screening with vLLM: throughput and agreement with training-time scores
reproduce.sh      every run behind the paper, in order
boolean_replay.py why the Boolean searches missed records (appendix)
```

Data go to `data/` and runs to `runs/` (or `$SCREENER_DATA`, `$SCREENER_RUNS`).

## Setup

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install --no-build-isolation causal-conv1d==1.7.0
git clone https://github.com/OmniJev/OneJev external/OneJev && git -C external/OneJev checkout 9bacd38
```

Notebook 4 needs vLLM 0.34.0 in its own environment (`pip install vllm==0.34.0 pandas scipy`) with a Jupyter kernel.
Base models are downloaded from the Hugging Face Hub at pinned revisions (`screener/model.py`).

## Data

We ship no titles, abstracts or selection criteria, only identifiers and labels. `1_data.ipynb` downloads the rest
once into `data/raw/` and builds the training and benchmark rows from it.

| Data | What we ship | What you download | Licence of the source |
|---|---|---|---|
| CLEF TAR 2018 Task 2 (= the DTA part of the 2019 development set), 2019 Task 1/2 (topics, criteria, qrels) | nothing | [CLEF-TAR/tar](https://github.com/CLEF-TAR/tar) at commit `dbc13d0` | MIT |
| Stage 1: 4,980 Cochrane reviews, 166,609 records | `labels/cochrane_reviews.tsv` (review ID, DOI), `labels/cochrane_records.tsv` (review ID, PMID, label) | criteria from the reviews' Cochrane Library pages | Cochrane Library / Wiley terms |
| Stage 2: criteria of the 71 DTA development topics | `labels/dta_reviews.tsv` (review ID, DOI, source, PMC ID) | criteria from the Cochrane Library pages (5 from PubMed Central); labels from CLEF TAR | Cochrane Library / Wiley terms |
| Titles and abstracts of all records | nothing | PubMed (NCBI E-utilities), by PMID | NLM terms |

**CLEF TAR.** `1_data.ipynb` clones it (sparse checkout of `2018-TAR/Task2`, `2019-TAR/Task1`, `2019-TAR/Task2`) at the
pinned commit into `data/raw/clef_tar/`. To do it by hand:

```bash
git clone --filter=blob:none --no-checkout https://github.com/CLEF-TAR/tar data/raw/clef_tar
git -C data/raw/clef_tar sparse-checkout set 2018-TAR/Task2 2019-TAR/Task1 2019-TAR/Task2
git -C data/raw/clef_tar checkout dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20
```

**Cochrane.** `screener/cochrane.py` (`build()`, called by `1_data.ipynb`) downloads the `/full` page of each listed
review version (`https://www.cochranelibrary.com/cdsr/doi/<DOI>/full`, one request per 2 s, a few hours for all
pages, cached in `data/raw/cochrane_pages/`), extracts the section *Criteria for considering studies for this review*
without its tables (the format of CLEF TAR's criteria files), and fetches the records' titles and abstracts from
PubMed. For 5 stage-2 reviews the Cochrane page shows only the abstract; their criteria come from the PubMed Central
copy of the same review version (`criteria_source` `pmc_full`, `pmcid` in `labels/dta_reviews.tsv`). PMC asks for a
reCAPTCHA after a few scripted requests: if a page fails, open `https://pmc.ncbi.nlm.nih.gov/articles/<PMCID>/` in a
browser and save it as `data/raw/cochrane_pages/<DOI with non-alphanumerics as _>_pmc.html`. Check the Cochrane Library terms of use before you run it. `build(limit=5)` is a quick test
(written to `data/raw/cochrane_pilot/`). The Cochrane Library sometimes returns only the abstract of a free review;
such pages are retried and not cached, and reviews still without criteria are listed at the end: run `build()` again,
or save the page with your own access into `data/raw/cochrane_pages/` (file name: the DOI with every
non-alphanumeric character replaced by `_`, plus `.html`).

The stage-1 criteria keep every section under its own heading, whatever the review type (intervention, diagnostic
test accuracy, prognosis, ...). Each listed review carries the SHA-1 of the criteria text we trained on (`criteria_sha1`), so `build()` reports
reviews whose page changed since we downloaded it (November 2026). Keep `labels/cochrane_records.tsv` in its order:
it fixes the training order. Stage-1 labels: 1 = included study of the review, 0 = PubMed similar article of an
included study that is in none of the review's reference lists (final decisions, not title/abstract decisions).

Benchmark: CLEF TAR 2019 Task 2 Intervention. Val = the 20 training reviews minus the two that are also test reviews
and CD008201 (no criteria): 17 reviews, 27,870 records. Test = 20 reviews, 41,996 records. Every record is kept;
records without an abstract are scored on the title. Metrics (MAP, WSS@95%, TNR@95%, R@10%) are macro-averaged over
reviews at CLEF TAR abstract level and content level. No paper or review of the benchmark, and none of the other 11 CLEF TAR 2019 Task 2 test reviews (DTA, qualitative, prognosis), is in any training set.

## Running

```bash
cd notebooks
papermill 1_data.ipynb out/1_data.ipynb
papermill 2_train.ipynb out/0.8B_seed1.ipynb -p size 0.8B -p seed 1
papermill 2_train.ipynb out/0.8B_seed1_pilot.ipynb -p pilot True      # 5 steps per stage, for a quick check
```

Times on one 96 GB GPU (RTX PRO 6000 Blackwell), measured with the 3,436-review stage 1 (the current stage 1 has
about 1.36× the rows): 0.8B stage 1 about 2.4 h, stage 2 about 20 min; 4B stage 1 about 10 h; 9B stage 1 about 13 h.
Scoring val takes 8 min (0.8B) to 47 min (9B).

## Why the Boolean searches missed records

`boolean_replay.py` replays the Boolean queries of the 20 CLEF TAR 2019 intervention test reviews (Ovid MEDLINE
syntax, from the CLEF TAR topic files) and explains, per record, why a query did not retrieve it: rejected by
the query's wording (with the rejecting query lines), indexed for MEDLINE only after the search date, or retrieved by
the replay. By default it explains all 378 abstract-level includes of the CLEF TAR 2019 Subtask 1 test labels that are
not in the review's Boolean set, taken directly from the CLEF TAR download. Words, phrases and proximity (`adjN`) are
matched on the PubMed record text by the rules of the Ovid MEDLINE guide; MeSH headings, publication types and dates are
searched on PubMed.

```bash
NCBI_API_KEY=... python boolean_replay.py              # downloads about 41,600 records once, cached in data/raw/boolean_replay/
python boolean_replay.py --records my_records.tsv      # any TSV with columns review, pmid
```

It first reports how much of each CLEF Boolean set the replayed query retrieves (99.7% over the 20 reviews), then
writes `runs/boolean_replay/records.csv` and `validation.csv`. Results depend on PubMed's indexing at the time of the
run.

## Status (internal, remove before release)

- 2026-11-26: distillation removed (not part of the paper); notebooks renumbered (3_evaluate, 4_serve_vllm).
- Stage 2 (`data.dta_rows`, `labels/dta_reviews.tsv`, 71 topics, 1:1 and 1:3) verified 2026-11-26 offline from the
  cached pages: rows byte-identical (content and order) to the development rows of FINDINGS entry 37
  (`scripts/build_dta71.py`); criteria re-extracted by `cochrane.py` identical for all 71 topics.
- Stage 1 (v2 rules, 2026-11-26): `labels/cochrane_*.tsv` written from `data/processed/cochrane_v2/train_neg1`
  (`scripts/release_labels_v2.py`); `cochrane.build()` + `data.cochrane_rows` verified 2026-11-26 offline from the
  cached pages: 5,051 criteria (4,980 stage 1 + 71 stage 2) with 0 hash differences, 166,609 stage-1 rows
  byte-identical (content and order) to the v2 build; leakage check 0 papers, 0 reviews. `data/release/raw/` now
  holds these outputs (the old links are kept as `*.v1-link`). Rows in `data/release/rows/` are still the old ones:
  run `1_data` before the final retrain.
- `4_serve_vllm` is not yet run (no vLLM environment on the new server).
- Not shipped: how the review list and negatives were selected (`scripts/prepare_cochrane_data.py --v2`,
  `cochrane_negatives.py`, `build_cochrane_train.py --release-guard`); described in the paper's appendix. Consider
  shipping them.
- Missing: adapters on the Hub.
