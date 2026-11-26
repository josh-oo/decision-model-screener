# AGENTS.md

Research code for an ACL paper on decision models (typed question in, probability out) for title/abstract
screening in systematic reviews. Read [README.md](README.md) first, then [paper/NOTES.md](paper/NOTES.md)
(framing, plan, decision log, baselines) and the summary at the top of [FINDINGS.md](FINDINGS.md).

## Scope

- Title/abstract screening before full text.
- Main models: our fine-tuned Qwen3.5 decision models in three sizes (0.8B for PubMed-scale screening, 4B in
  between, 9B as the quality ceiling; decision 2026-11-25 in paper/NOTES.md), served with vLLM. Distillation is
  probably not part of the paper (2026-11-25). `typesafe/jev-1.14` (OpenRouter API) is a zero-shot reference system.
- The Jev input analysis (FINDINGS entries 1–8) was groundwork for the fine-tuning, not a result on its own.

## Where things go

- Experiment results: a new numbered entry at the bottom of FINDINGS.md (what was run, on which data, result,
  meaning), and update its summary.
- Paper framing, decisions (dated), related-work numbers, baseline status, plan: paper/NOTES.md.
- Every citation in the paper: the evidence for the claim, as a verbatim excerpt from the original source (no
  summary), in `paper/evidence/<bibkey>.md`, written together with the citation (format: paper/evidence/README.md).
- Throughput and serving: INFERENCE.md. Training implications: TRAINING_NOTES.md.
- Run scripts in `runs/*.sh`; outputs in `runs/<name>/` (not committed).
- Off-machine storage (README "Where data and models are stored"): adapters of reported models go to the private HF
  repo `josh-oo/decision-model-screener-adapters`; data and run outputs go to LRZ Sync+Share as a tar bundle.
  Upload a new adapter there when its result goes into FINDINGS. On a fresh machine (data missing), follow README
  "Setting up a new machine" and "State at the move" first.

## Setup

- Base: `.venv` with `requirements.txt`; training adds `requirements-train.txt`. vLLM lives in a separate venv
  (`~/.venvs/vllm`, see INFERENCE.md); do not install it into `.venv`. OneJev training code is in `external/`
  (not committed).
- No tests needed for experiment code. Keep scripts simple.
- GPUs: both GPUs (0 and 1) may be used for training and inference (since the move to the new server,
  2026-11-23; the GPU-1-only rule was for the old server). Never kill or disturb processes you did not start; if a
  GPU is busy, wait or ask.
- Large downloads (model weights, datasets, bundles) only between 23:00 and 05:00 server time: the institute's
  internet connection is fragile and shared. Schedule them (e.g. `at 23:00`) instead of starting them by day.
  During the day, always ask before downloading a large file; if the user agrees, cap the rate (README "Large
  downloads").
- `OPENROUTER_API_KEY` (and other keys) are read from `.env`. Never commit, print or log them.

## Rules that keep results valid

- **Test reviews are touched only by frozen models.** Develop and choose on the 17 CLEF TAR 2019 Intervention
  val reviews; score the 20 test reviews once per frozen configuration and say so. Entries 1–8 broke this
  (inputs chosen on test); they must be redone on val before the paper.
- Zero-shot per review: labels of a val/test review never influence how that review is screened or trained on.
  Keep the leakage guard (no shared reviews or papers between train and val/test) and extend it to every new
  test set.
- Never drop records. Missing abstract: score on the title. Failed call: lowest score, and report the count.
- Change one factor at a time and use the same records for every configuration. If a run changes more than one
  factor, say so.
- Single checkpoints of the 0.8B model vary by about 4 MAP: compare run sets by the mean over 3 seeds; report the
  last checkpoint, never one chosen on val unless stated. Follow "Recipe for later decision-model runs" in
  FINDINGS.md.
- A trained model must be served in the input order it was trained with (FINDINGS entry 20).
- State which labels a metric uses (CLEF TAR abstract-level or content-level, SYNERGY post-full-text).
- Compare against other systems on the same records with per-review scores; numbers copied from papers go only
  in the related-work table.
- Pin model versions and revisions; never use a `latest` alias for a reported result.
- Cache every raw API response and every score file on disk and compute metrics from them.
- Calls and GPU time cost money: try one small review or a short pilot first, and ask before a full-benchmark
  API run or a multi-day GPU job (e.g. a full PubMed pass).

## Data

- Do not commit downloaded datasets, abstracts, full texts or model weights (`data/raw/`, `data/processed/`,
  `runs/`).
- Do not edit the LGAR `info.json` files; put derived versions in separate files.
- Criteria quirks: one string with `- ` bullets; `exclusion_criteria` is `"/"` when absent; the Guo file has no
  `objectives` or `link`.
- Check API details against a real response before relying on documentation.
