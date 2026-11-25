# Small decision models for zero-shot title/abstract screening

Code for the paper. A decision model reads a review's selection criteria and one record (title and abstract) and returns
P(include). We fine-tune OneJev models (Qwen3.5, 0.8B / 4B / 9B) in two stages and rank each review's records by
that probability. "Zero-shot" means per review: no label of a benchmark review is used to train or screen it.

## Recipe

| Step | Data | Training |
|---|---|---|
| Stage 1 | 3,436 Cochrane reviews: criteria, included studies (label 1), PubMed similar articles of them (label 0), 122,516 rows | LoRA r16 on OneJev, 1 epoch, lr 2e-4, 60 warmup steps, cosine to 0 |
| Stage 2 | CLEF TAR 2018 Task 2 training topics (36 Cochrane DTA reviews), abstract-level labels, 8,214 rows | new LoRA r16 on the merged stage-1 model, 1 epoch, lr 1e-4, 10% warmup, cosine to 0 |
| Distillation (optional) | stage-1 rows, target 0.5 × label + 0.5 × P(include) of a trained 9B teacher | as stage 1 |

The reported model is always the last checkpoint. The review is the state of OneJev's slot prompt and the record is
part of the question, so the review prefix is computed once per review when serving with a prefix cache.

## Layout

```
screener/         prompt, data, Cochrane download, training/scoring (OneJev), metrics
labels/           Cochrane review DOIs, record PMIDs and labels (no text)
notebooks/
  1_data.ipynb        benchmark, stage-1 and stage-2 rows
  2_train.ipynb       stage 1 -> stage 2 for one model size and seed, val scored after each stage
  3_distill.ipynb     teacher scores and distillation targets
  4_evaluate.ipynb    val comparisons over seeds; test scores of frozen models
  5_serve_vllm.ipynb  screening with vLLM: throughput and agreement with training-time scores
reproduce.sh      every run behind the paper, in order
```

Data go to `data/` and runs to `runs/` (or `$SCREENER_DATA`, `$SCREENER_RUNS`).

## Setup

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install --no-build-isolation causal-conv1d==1.7.0
git clone https://github.com/OmniJev/OneJev external/OneJev && git -C external/OneJev checkout 9bacd38
```

Notebook 5 needs vLLM 0.34.0 in its own environment (`pip install vllm==0.34.0 pandas scipy`) with a Jupyter kernel.
Base models are downloaded from the Hugging Face Hub at pinned revisions (`screener/model.py`).

## Data

We ship no titles, abstracts or selection criteria, only identifiers and labels. `1_data.ipynb` downloads the rest
once into `data/raw/` and builds the training and benchmark rows from it.

| Data | What we ship | What you download | Licence of the source |
|---|---|---|---|
| CLEF TAR 2018 Task 2, 2019 Task 1/2 (topics, criteria, qrels) | nothing | [CLEF-TAR/tar](https://github.com/CLEF-TAR/tar) at commit `dbc13d0` | MIT |
| Stage 1: 3,436 Cochrane intervention reviews, 122,516 records | `labels/cochrane_reviews.tsv` (review ID, DOI), `labels/cochrane_records.tsv` (review ID, PMID, label) | criteria from the reviews' Cochrane Library pages | Cochrane Library / Wiley terms |
| Stage 2: Cochrane pages of the 36 CLEF TAR 2018 training topics | `labels/dta_reviews.tsv` (review ID, DOI) | criteria from the Cochrane Library pages; labels from CLEF TAR | Cochrane Library / Wiley terms |
| Titles and abstracts of all records | nothing | PubMed (NCBI E-utilities), by PMID | NLM terms |

**CLEF TAR.** `1_data.ipynb` clones it (sparse checkout of `2018-TAR/Task2`, `2019-TAR/Task1`, `2019-TAR/Task2`) at the
pinned commit into `data/raw/clef_tar/`. To do it by hand:

```bash
git clone --filter=blob:none --no-checkout https://github.com/CLEF-TAR/tar data/raw/clef_tar
git -C data/raw/clef_tar sparse-checkout set 2018-TAR/Task2 2019-TAR/Task1 2019-TAR/Task2
git -C data/raw/clef_tar checkout dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20
```

**Cochrane.** `screener/cochrane.py` (`build()`, called by `1_data.ipynb`) downloads the `/full` page of each listed
review version (`https://www.cochranelibrary.com/cdsr/doi/<DOI>/full`, one request per 2 s, about 2 h for 3,472
pages, cached in `data/raw/cochrane_pages/`), extracts the section *Criteria for considering studies for this review*
(for the one paywalled stage-2 review, the abstract's *Selection criteria*), and fetches the records' titles and
abstracts from PubMed. Check the Cochrane Library terms of use before you run it. `build(limit=5)` is a quick test
(written to `data/raw/cochrane_pilot/`). The Cochrane Library sometimes returns only the abstract of a free review;
such pages are retried and not cached, and reviews still without criteria are listed at the end: run `build()` again,
or save the page with your own access into `data/raw/cochrane_pages/` (file name: the DOI with every
non-alphanumeric character replaced by `_`, plus `.html`).

Each listed review carries the SHA-1 of the criteria text we trained on (`criteria_sha1`), so `build()` reports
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

Times on one 96 GB GPU (RTX PRO 6000 Blackwell): 0.8B stage 1 about 2.4 h, stage 2 about 15 min; 4B stage 1 about
10 h; 9B stage 1 about 13 h, stage 2 about 2.5 h; 9B teacher scores of the stage-1 rows about 9 h. Scoring val takes
8 min (0.8B) to 47 min (9B).

## Status (internal, remove before release)

- Verified 2026-11-24 against the experiment files: `1_data` writes val, stage-1 and stage-2 rows byte-identical to
  the ones behind FINDINGS entries 25 and 29; `2_train` gives the same first steps as run B seed 1 (same batches,
  loss, gradient norm); `3_distill` with the entry-28 teacher scores gives the same targets; `4_evaluate`
  reproduces entry 29 (B vs C). Scoring of an existing adapter: see FINDINGS.
- `5_serve_vllm` is not yet run (no vLLM environment on the new server).
- Data: `labels/` + `screener/cochrane.py` rebuild `data/raw/cochrane/` and `cochrane_criteria.jsonl`; verified
  2026-11-25 offline from the cached pages (stage-1 and stage-2 rows byte-identical, 0 criteria hashes differ) and
  live on 3 + 3 reviews (0 differ). Not shipped: how the review list and negatives were selected
  (`scripts/prepare_cochrane_data.py`, `cochrane_negatives.py`, `build_cochrane_train.py`); describe in the paper.
- Missing: adapters on the Hub.
