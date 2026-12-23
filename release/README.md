# Small decision models for zero-shot title/abstract screening

Code for the paper. A decision model reads a review's selection criteria and one record (title and abstract) and returns
P(include). We fine-tune OneJev models (Qwen3.5, 0.8B / 4B / 9B) in two stages and rank each review's records by
that probability. "Zero-shot" means per review: no label of a benchmark review is used to train or screen it.

## Recipe

| Step | Data | Training |
|---|---|---|
| Stage 1 | 4,980 Cochrane reviews of every type: criteria, included studies (label 1), PubMed similar articles of them (label 0), about one negative per positive, 166,609 rows | LoRA r16 on OneJev, 1 epoch, lr 1e-4, 3% warmup, cosine to 0 |
| Stage 2 | DTA part of the CLEF TAR 2019 development set (71 Cochrane DTA reviews), all 7,119 abstract-level includes + 1 sampled exclude each, 14,238 rows | the stage-1 LoRA continued (no merge), 1 epoch, lr 1e-4, 10% warmup, cosine to 0 |

The reported model is always the last checkpoint. The review is the state of OneJev's slot prompt and the record is
part of the question, so the review prefix is computed once per review when serving with a prefix cache.

## Layout

```
screener/         prompt, data, Cochrane download, training/scoring (OneJev), metrics, search over PubMed
labels/           Cochrane review DOIs, record PMIDs and labels (no text)
results/          per-review values of every system and baseline the paper tests
weights/          the five trained adapters of the paper (only in the archive that includes them)
notebooks/
  1_data.ipynb      benchmark, stage-1 and stage-2 rows
  2_train.ipynb     every model of the paper: stage 1 -> stage 2, and the ablation
  3_evaluate.ipynb  scores the test reviews and the ablation with vLLM and computes the metrics
  4_search.ipynb    search over all of PubMed without a Boolean query
  5_significance.ipynb  every significance test of the paper, on your values where you computed them
reproduce.sh      runs the five notebooks in order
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

Notebooks 3 to 5 run in their own environment with vLLM (the `external/OneJev` checkout is shared):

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

Run the five notebooks in order, or `GPU=0 bash reproduce.sh`, which does the same. Notebooks 1 and 2 use the first
environment, 3 to 5 the one with vLLM.

| Notebook | Computes | Needs |
|---|---|---|
| `1_data` | training and benchmark rows | internet; a few hours for the Cochrane pages, some of which may have to be saved by hand (see above) |
| `2_train` | PicoJev-0.8B (seeds 1 to 3), 4B and 9B (seed 1), and the ablation of the training stages | GPU |
| `3_evaluate` | main results, ROC-AUC, ablation | GPU |
| `4_search` | search over PubMed, score threshold, equal reading budget | GPU, 54 GB download, about 60 GB for the embeddings |
| `5_significance` | every significance test | nothing else |

Finished training runs, downloads, embeddings and search scores are kept, so notebooks 1, 2 and 4 can be restarted.
`3_evaluate` always scores again. Repeated vLLM runs can shift the metrics of single reviews slightly.

**What the notebooks do not run.** These values are read from `results/per_review.tsv`: the baselines (Jev, LGAR,
monoT5-3B, MedCPT on the benchmark, BM25), the fine-tuned rerankers, the per-criterion questions, the criteria swap and
SYNERGY+. `5_significance` lists for every system whether its values are yours or the paper's.

**With the paper's adapters.** Skip notebooks 1 and 2: `3_evaluate` and `4_search` build the benchmark rows if they are
missing and take each adapter from `weights/<run>/` (LoRA adapters as trained; the base models are downloaded). The outputs
go to `runs/<run>_paper/`. A run you trained yourself (`runs/<run>/adapter`) is used instead. The ablation has no weights
here and is left out. If your copy has no `weights/`, train the models first.

## Significance tests

`5_significance.ipynb` runs every significance test of the paper. Values from your own runs of notebooks 3 and 4
(`runs/results/`) are used first, all others come from `results/per_review.tsv` (table, system, level,
metric, review, value in percent; PicoJev-0.8B is the mean of three seeds). It needs neither the models nor a GPU. Each test
is an exact two-sided paired randomization test over the reviews, given with the 95% bootstrap confidence interval. The
tests and their Holm families are listed in `screener/significance.py`. The file also holds the values of the baselines,
which this repository does not run. Two of them come from other authors: the results of Akinseloyin et al. (2024) are
copied from the supplement of their paper, and the ASReview values are computed from the screening orders published with
SYNERGY+ (https://doi.org/10.17605/OSF.IO/F7EMH).

## Search over all of PubMed

`screener/search.py` and `4_search.ipynb` replace the Boolean query by a dense search: the review title, embedded with the
MedCPT query encoder, against every record of the PubMed baseline, embedded with the MedCPT article encoder. The search is
exact and limited to the date range of the review's own search. PicoJev then ranks the first 50,000 records of each of the
20 intervention test reviews. The notebook computes the MedCPT and PicoJev rows of the search table, the records above the
score threshold and the comparison at an equal reading budget.

The first run downloads the baseline files (54 GB; `max_mb_per_s` limits the rate) from
https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/ into `data/raw/pubmed_baseline/` and embeds all records (about 60 GB in
`data/pubmed_medcpt/`, several hours; finished files are skipped). With two GPUs, embed before you run the notebook:
`python -m screener.search download`, then `python -m screener.search embed` once per GPU with `--shards 2` and `--shard 0`
or `--shard 1`. The search needs a GPU with about 10 GB; then one million candidates per run are scored.

We used the 2026 baseline (1,334 files, 39,994,988 records). NCBI replaces the baseline every year; with a later one the
candidates can differ slightly.

The BM25 search over PubMed is not included; its per-review values are in `results/per_review.tsv`.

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
