# decision-model-screener

Can non-generative decision models (Jev-like: typed questions in, probabilities out) screen
records for systematic reviews of **interventional studies**? Title/abstract first, full text maybe
later.

**Current focus:** which information the model needs to screen best. Model comparison, including
open-source models, comes later.

Status: planning. Nothing is implemented yet.

## Data

| What | Source | Use |
|---|---|---|
| Eligibility criteria | [LGAR](https://arxiv.org/abs/2505.24757) `info.json` files in [XITASO/lgar](https://github.com/XITASO/lgar/tree/main/implementation/data) | Inclusion/exclusion criteria, research questions, objectives per review |
| [CLEF TAR 2019](https://github.com/CLEF-TAR/tar/tree/master/2019-TAR/Task2) Task 2, Intervention test split | 20 Cochrane reviews, all with LGAR criteria | Main benchmark; has abstract-level and full-text-level labels |
| [SYNERGY+](https://github.com/asreview/synergy-dataset) | 114 reviews (119 datasets), about 169k records, CC0; eligibility criteria for every review; official 80/20 train/test split; mixed domains (medicine, software engineering, education, …); no Cochrane reviews, so no review overlap with CLEF TAR. Replaces the 26-review SYNERGY that LGAR used | Training (train split) and out-of-domain test (test split); labels are post-full-text (`label_included`), some datasets also have title/abstract labels |
| CLEF TAR 2019 Task 2, Intervention training split | 20 Cochrane reviews, abstract- and content-level labels; criteria from the Task 1 files. CD011571 and CD012164 are also test reviews | Validation (without those two) |
| [Guo et al.](https://data.mendeley.com/datasets/np79tmhkh5/1) | 11 reviews with LGAR criteria | Trying things out |

## Models

Called through OpenRouter (`POST https://openrouter.ai/api/alpha/decisions`) with
`OPENROUTER_API_KEY` from `.env`. Fixed model for now: `typesafe/jev-1.14`. API details are from
the [OpenRouter guide](https://openrouter.ai/docs/guides/community/jev.md) and
[TypeSafe docs](https://docs.typesafe.ai/introduction) and are untested here.

## Experiments

Zero-shot, one factor changed at a time against the LGAR input (review title + research questions
+ criteria, record title + abstract, one yes/no question).

- **Review information:** title only; + research questions; + objectives; inclusion criteria only;
  + exclusion criteria; everything; criteria restructured as PICOS; one PICOS element removed at a
  time.
- **Record information:** title only; abstract only; title + abstract; + publication type and MeSH
  terms; + journal and year; full text (later).
- **How it is asked:** one yes/no question; one graded score; one yes/no per criterion, aggregated;
  fixed PICOS questions; review information in `instructions` vs in `state`.

Metrics, as in LGAR, macro-averaged over reviews: MAP, recall@k%, WSS@95%, TNR@95%. Also cost per
run.

The zero-shot Jev experiments are notebooks in [notebooks/baseline_experiments/](notebooks/baseline_experiments/),
numbered like the entries in FINDINGS.md (`01_lgar_baseline.ipynb` is the LGAR baseline with BM25;
entry 8 has four notebooks, `08a`–`08d`). Their cached API responses are in `results/<run name>/`.

Results and conclusions so far: [FINDINGS.md](FINDINGS.md).
What this implies for training a new model later: [TRAINING_NOTES.md](TRAINING_NOTES.md).
Notes for the paper (framing, decisions, related-work results, baseline plan): [paper/NOTES.md](paper/NOTES.md).

Shared code (data, BM25, API calls with on-disk cache, metrics) is in [src/screening.py](src/screening.py);
each notebook only defines its `build_body`.

## Training data

Title/abstract only, no Cochrane mining yet. Everything is downloaded and built from scratch on the
machine that runs it; nothing in `data/` is committed.

```bash
python scripts/prepare_training_data.py   # downloads SYNERGY+ (1.5 GB), CLEF TAR files, PubMed abstracts
python scripts/build_requests.py          # training requests: selection criteria (always) + record title/abstract
```

| Split | Data |
|---|---|
| train | SYNERGY+ train split |
| val | CLEF TAR 2019 Intervention training reviews, without CD011571 and CD012164 (also test reviews) |
| test | CLEF TAR 2019 Intervention test reviews; SYNERGY+ test split |

Outputs are in `data/processed/training/` (`reviews.jsonl`, `records.jsonl`, `summary.json`, and
`requests/<config>/`). Details and label definitions are at the top of each script.

- **Abstracts:** SYNERGY+ ships abstracts only for open-access works. The rest are filled from PubMed
  (by PMID, then by DOI) and, for papers not in PubMed, the OpenAlex API. OpenAlex allows 1,000
  calls/day without a key: set `OPENALEX_API_KEY` in `.env` (free) or re-run the script until it no
  longer prints `INCOMPLETE`. An optional `NCBI_API_KEY` (free) makes the PubMed step about 3× faster.
  Remaining records without abstract are kept and scored on the title.
- **Labels:** title/abstract labels where the source has them (CLEF TAR; 54 of 119 SYNERGY+ datasets),
  else post-full-text labels. The label source per request is in the `.meta.jsonl` files.
- **Leakage guard (train side only; val and test stay as published):** train reviews with the same title
  as a val/test review, or sharing more than 20% of one's records, are dropped (currently
  `Kerschbaumer_2024a`, `Parodis_2023a`, `Webers_2022`). Every other train record that is the same paper
  (PMID, DOI or title) as a val/test record is removed (about 8k records).

## Where data and models are stored

Archived 2026-12-04 (not part of the paper): `reports/`, `slides/`, the readout probes, the pyramid cost knob and the
test results of the Jev input variants of FINDINGS entries 4–8. They are kept at git tag `archive-2026-12-04`:
`git checkout archive-2026-12-04 -- <path>`.

| What | Where | Not here |
|---|---|---|
| Code, docs, small result files (`results/`, `bench/*.txt`), run scripts (`runs/*.sh`) | This git repo | Data, abstracts, full texts, weights |
| LoRA adapters of the models we report (with `args.json`, `run_config.json`, `val_metrics.jsonl`) | Private HF model repo [`josh-oo/decision-model-screener-adapters`](https://huggingface.co/josh-oo/decision-model-screener-adapters), one folder per run, same names as `runs/` | Merged models, old superseded runs |
| Everything else in the working tree: `data/`, `synergy_cache.sqlite`, `external/`, `runs/` without weights (scores, logs, configs) | LRZ Sync+Share (50 GB quota): `dms-2026-11-23.tar.zst.part-00..02` + `SHA256SUMS`, 11.7 GB | Never on a public service: Cochrane HTML, full texts and abstracts may not be redistributed |
| Base models (`OmniJev/OneJev-*`, `unsloth/Qwen3.5-*`) | Hugging Face Hub, pinned revisions (see the run scripts) | — |
| `.env` (API keys) | Copied by hand only | Never in git, HF or LRZ |

Rebuildable, so never uploaded: `.venv`, `~/.venvs/vllm` (see INFERENCE.md), `runs/*/merged`
(`scripts/export_onejev_merged.py`), `unsloth_compiled_cache/`. Weights of superseded runs (Laya, Qwen3.5 entries
9–17) were not kept; their scores and metrics are in the bundle.

### Setting up a new machine

The bundle is a tar of the whole working tree (`decision-model-screener/...`, including `.git`) made on
2026-11-23 17:19, before the commit that added this section. Clone first, then unpack the bundle around the clone
without touching tracked files:

```bash
cd ~ && git clone git@github.com:josh-oo/decision-model-screener.git
# download the 4 files from LRZ Sync+Share (browser) into ~/dms-transfer, then
cd ~/dms-transfer && sha256sum -c SHA256SUMS
cd ~ && cat ~/dms-transfer/dms-2026-11-23.tar.zst.part-* | zstd -d \
  | tar xf - --skip-old-files --exclude='decision-model-screener/.git'
cd decision-model-screener && git status          # should be clean
python -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-train.txt
# copy .env by hand; then the adapters:
set -a; . ./.env; set +a; .venv/bin/hf download josh-oo/decision-model-screener-adapters --local-dir runs/
# 9B stage-2 runs load a merged base model: rebuild it (needs OmniJev/OneJev-9B)
.venv/bin/python scripts/export_onejev_merged.py --run OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1 --adapter adapter-step423
```

Paths: run scripts and some symlinks in `data/` contain `/home/joshua/decision-model-screener` and
`/home/joshua/.cache/huggingface`. With another home path, fix them with
`grep -rl /home/joshua runs/*.sh` and `find data -type l -lname '/home/joshua/*'`.

GPUs: the old server allowed training only on GPU 1. On the new server (since 2026-11-23) both GPUs may be used.
`CUDA_VISIBLE_DEVICES=1` in the run scripts and the "GPU 1 only" cells and asserts in `notebooks/training/*.ipynb`
are left over from the old server; set the GPU per run. The GPU numbers in INFERENCE.md and FINDINGS describe where
those measurements ran, not a rule.

### Large downloads (internet traffic)

The institute's connection is fragile and shared: a full-speed 11 GB download (about 10 MB/s) on 2026-11-23 came
with DNS failures and broken transfers. Model weights, datasets and bundles therefore download at night (23:00–05:00
server time, AGENTS.md). During the day, ask first; if one is agreed, cap its rate:

```bash
# curl: --limit-rate caps the speed, -C - resumes a partial file; retry in a loop and check the sha256 at the end
curl -sSfL -C - --limit-rate 2M -o <file> https://huggingface.co/<repo>/resolve/<revision>/<file>
# the LFS sha256 of each file: https://huggingface.co/api/models/<repo>/tree/<revision>
```

- 2 MB/s (16 Mbit/s) takes about 95 min for 11 GB; use `1M` if the connection still suffers.
- `hf download` has no rate limit. Its default Xet transfer also restarted from zero after each failure here; if
  you use it at night, `HF_HUB_DISABLE_XET=1` switches to plain HTTP, which resumes.
- Example: [runs/lgar-monot5.sh](runs/lgar-monot5.sh) (`RATE=2M`, resumable, checksum, files in `data/models/`).
- `at` is not installed on this server, so a night download has to be started by hand (or `at` installed first).

### State at the move (2026-11-23)

- Running when the bundle was made: `runs/kd-9bdta-queue.sh` (KD from the DTA-adapted 9B teacher). Steps 1–3
  (teacher, teacher scores, soft targets) are done and in the bundle; step 4 (0.8B student) had just started,
  step 5 (4B student) had not. Continue with `GPU=<n> bash runs/kd-9bdta-resume.sh` (both students) or with
  `... resume.sh 4B` if the 0.8B student was finished on the old server.
- Claude's memory notes from the old server are not in the repo; the rules that matter are in AGENTS.md.

### Updating the storage

When a new model is reported in FINDINGS, upload its adapter folder to the HF repo (same `runs/` path):

```bash
set -a; . ./.env; set +a
.venv/bin/hf upload josh-oo/decision-model-screener-adapters runs/<run> <run> --include "adapter*/*" \
  --include args.json --include run_config.json --include val_metrics.jsonl
```

A new LRZ bundle (only when data changed; delete the old one first, the quota is 50 GB):

```bash
cd ~ && tar cf - --exclude='decision-model-screener/.venv' --exclude='decision-model-screener/.env' \
  --exclude='__pycache__' --exclude='*/unsloth_compiled_cache' \
  --exclude='decision-model-screener/runs/*/merged' --exclude='decision-model-screener/runs/_aborted' \
  --exclude='decision-model-screener/runs/*.safetensors' --exclude='decision-model-screener/runs/*.bin' \
  --exclude='decision-model-screener/runs/*.pt' decision-model-screener \
  | zstd -3 -T8 | split -b 4G -d - ~/dms-transfer/dms-$(date +%F).tar.zst.part-
cd ~/dms-transfer && sha256sum dms-*.part-* > SHA256SUMS
```

Upload through a Sync+Share upload link (put it in `.env` as `LRZ_UPLOAD_URL`): the link page has a hidden
`fileLinkId`; each file is a multipart POST (`file=@<part>`, `ajax=1`) to `https://syncandshare.lrz.de/ul/<fileLinkId>`
after a GET of the link page for the session cookie. The answer is `{"message":"File Uploaded"}`.

## Training

[notebooks/training/train_decision_model.ipynb](notebooks/training/train_decision_model.ipynb) fine-tunes a
decision model with [Unsloth](https://unsloth.ai/docs/basics/train-your-own-decision-model-with-unsloth)
(default: Laya multilingual; Qwen3.5 as an option) on the request files above. It trains LoRA adapters only
(Laya's decision head stays frozen; a Qwen model must train its new head), runs on one GPU (pinned to GPU 1 in the notebook, an old-server rule; see "Setting up a new machine"), checks train/val for shared reviews and papers before training,
and evaluates on val every N steps (MAP, WSS@95%, TNR@95%, R@10% at both CLEF TAR label levels). Outputs go
to `runs/<name>/` (not committed). Set `PILOT = True` for a short test run first.
The untrained model is evaluated first (step 0). `BALANCED = True` trains on one exclude per include
(build those requests with `python scripts/build_requests.py --train-neg-per-pos 1`); val stays the same.

```bash
pip install -r requirements-train.txt
tmux new -s train
jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 \
    notebooks/training/train_decision_model.ipynb --output-dir runs/notebooks
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your OpenRouter key
```
