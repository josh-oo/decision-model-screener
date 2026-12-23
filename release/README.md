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
results/          per-review values of every system and baseline the paper tests
notebooks/
  1_data.ipynb      benchmark, stage-1 and stage-2 rows
  2_train.ipynb     stage 1 -> stage 2 for one model size and seed
  3_evaluate.ipynb  scores the 31 test reviews with vLLM and compares the results with the paper
  4_significance.ipynb  reruns every significance test of the paper from results/
reproduce.sh      PicoJev and the training-data ablation, in order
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

Notebook 3 needs its own environment with vLLM (the `external/OneJev` checkout is shared):

```bash
python3.12 -m venv .venv-vllm
.venv-vllm/bin/pip install vllm==0.34.0 peft==0.22.0 pandas ipykernel papermill==2.7.0
```

Base models are downloaded from the Hugging Face Hub at pinned revisions (`screener/model.py`).

## Data

We ship no titles, abstracts or selection criteria, only identifiers and labels. `1_data.ipynb` downloads the rest
once into `data/raw/` and builds the training and benchmark rows from it.

| Data | What we ship | What you download | Licence of the source |
|---|---|---|---|
| CLEF TAR 2018 Task 2 (= the DTA part of the 2019 development set), 2019 Task 1/2 (topics, criteria, qrels) | nothing | [CLEF-TAR/tar](https://github.com/CLEF-TAR/tar) at commit `dbc13d0` | MIT |
| Stage 1: 4,980 Cochrane reviews, 166,609 records | `labels/stage1_reviews.tsv` (review ID, DOI), `labels/stage1_records.tsv` (review ID, PMID, label) | criteria from the reviews' Cochrane Library pages | Cochrane Library / Wiley terms |
| Stage 2: criteria of the 71 DTA development topics | `labels/stage2_reviews.tsv` (review ID, DOI, source, PMC ID) | criteria from the Cochrane Library pages (5 from PubMed Central); labels from CLEF TAR | Cochrane Library / Wiley terms |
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
copy of the same review version (`criteria_source` `pmc_full`, `pmcid` in `labels/stage2_reviews.tsv`). PMC asks for a
reCAPTCHA after a few scripted requests: if a page fails, open `https://pmc.ncbi.nlm.nih.gov/articles/<PMCID>/` in a
browser and save it as `data/raw/cochrane_pages/<DOI with non-alphanumerics as _>_pmc.html`. Check the Cochrane Library terms of use before you run it. `build(limit=5)` is a quick test
(written to `data/raw/cochrane_pilot/`). The Cochrane Library sometimes returns only the abstract of a free review;
such pages are retried and not cached, and reviews still without criteria are listed at the end: run `build()` again,
or save the page with your own access into `data/raw/cochrane_pages/` (file name: the DOI with every
non-alphanumeric character replaced by `_`, plus `.html`).

The stage-1 criteria keep every section under its own heading, whatever the review type (intervention, diagnostic
test accuracy, prognosis, ...). Each listed review carries the SHA-1 of the criteria text we trained on (`criteria_sha1`), so `build()` reports
reviews whose page changed since we downloaded it (November 2026). Keep `labels/stage1_records.tsv` in its order:
it fixes the training order. Stage-1 labels: 1 = included study of the review, 0 = PubMed similar article of an
included study that is in none of the review's reference lists (final decisions, not title/abstract decisions).

Benchmark: CLEF TAR 2019 Task 2. Val = the 20 intervention training reviews minus the two that are also test reviews
and CD008201 (no criteria file in the official CLEF TAR repository): 17 reviews, 27,870 records. Test = all 31 test reviews, 82,421 records. Every record is kept; records without an
abstract are scored on the title. Metrics are macro-averaged over reviews. No paper or review of the benchmark is in
any training set.

## Running

To check the paper's results with trained adapters, run the first two code cells of `1_data.ipynb`, put each adapter in
`runs/<run>/adapter` (run names: `systems` in `3_evaluate.ipynb`) and run `3_evaluate.ipynb`.

To train from scratch: `GPU=0 bash reproduce.sh`, or `2_train.ipynb` for a single model. PicoJev-0.8B is the mean of
seeds 1 to 3; 4B and 9B are seed 1. Repeated vLLM runs can shift the metrics of single reviews slightly.

## Significance tests

`4_significance.ipynb` reruns every significance test of the paper from `results/per_review.tsv` (table, system, level,
metric, review, value in percent; PicoJev-0.8B is the mean of three seeds). It needs neither the models nor a GPU. The
tests and their Holm families are listed in `screener/significance.py`. The file also holds the values of the baselines,
which this repository does not run. Two of them come from other authors: the results of Akinseloyin et al. (2024) are
copied from the supplement of their paper, and the ASReview values are computed from the screening orders published with
SYNERGY+ (https://doi.org/10.17605/OSF.IO/F7EMH).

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
