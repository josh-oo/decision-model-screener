# runs/

Run scripts (`*.sh`) are committed; everything else here is not (scores, adapters, logs). Off-machine copy: README
"Where data and models are stored". Cleaned on 2026-12-22: only runs behind the paper are kept; everything else is in
`_archive-2026-12-22-all.tar.zst` (list: `_archive-2026-12-22-all.folders.txt`;
restore one folder: `zstd -dc runs/_archive-2026-12-22-all.tar.zst | tar -xf - -C runs ./<folder>`).

## Layout of a model run (`final/<run>/`, `title/<run>/`)

```
args.json, log.jsonl, val_metrics.jsonl   training (our trainer; GPU hours: scripts/training_gpu_hours.py)
stage1_adapter.txt                        continued runs (*_dta_cont_*): the stage-1 adapter they start from
adapter/                                  LoRA adapter (reported adapters are also on HF)
merged/adapter/                           merged full model, served with vLLM
val_scores/step-*.jsonl                   val scores written during training
vllm[_<variant>]/                         vLLM scores: {val,test,test_other,synergy_test}_scores.jsonl, speed*.jsonl
```

Zero-shot base models (`final/base_{0.8B,4B,9B}_seed0`) have only `merged/` and `vllm*/`. Score variants: `vllm` (main
input), `_abbrev`, `_abscrit_front`, `_abscrit_only`, `_titletext`, `_notitle`, `_titleonly`, `_nocrit`, `_swap` (input
variants), `_synergy`, `_pubmedqa`, `_dense`, `_dense_title` (Section 6), `_register`, `_register_title`, `_psychosis`
(register), `_timing` (throughput).

Run names: `<size>_<data>_lr<lr>[_dta[_cont]]_seed<n>`; `cochrane` = stage 1 (Cochrane lists), `dta` = stage 2 (CLEF TAR
training rows), `cont` = stage 2 continues the stage-1 adapter (the paper's models), `base_dta` = CLEF TAR only.
Reranker runs (`reranker_ft/<model>_seed<n>/`) keep the same files per stage in `stage1/` and `stage2cont/`; their
scores are in `baselines/<model>-cont_seed<n>/vllm/`.

## Folders

| Folder | Content |
|---|---|
| `final/` | the paper's models (stage 1 and continued stage 2; 0.8B ×3 seeds, 4B, 9B), CLEF-TAR-only runs, zero-shot base models |
| `title/` | the same models trained with the review title in the input (title ablation, throughput timing) |
| `reranker_ft/` | fine-tuned Qwen3-Reranker 0.6B (×3), 4B, 8B |
| `baselines/` | baseline scores: zero-shot and fine-tuned rerankers, prompted Qwen3.5 |
| `screen3/` | three-option screening (include / unclear / exclude) vs the binary question, val (Table tab:screen3) |
| `critq/` | criterion-question answers (Akinseloyin questions), criteria files, eval scripts |
| `trec_ct/` | TREC Clinical Trials 2022 check, decision models vs rerankers (FINDINGS 59; not in the paper; read by `scripts/train_reranker.py`) |
| `bm25_pubmed/`, `expansion_dense/` | Section 6 candidate pools (BM25 and MedCPT dense search, per review; `title` = review-title query, `hyde-*` = earlier HyDE query) |
| `gepa_pubmed/`, `register_title/`, `register_picojev/` | Section 6 expert assessment (register pools, texts, expert sheets; see `results/register_picojev/README.md`) |
| `cochrane_full/` | Cochrane download used for data preparation (`scripts/cochrane_negatives.py`) |
| `trackio/` | training dashboard database |

Logs of the runs in a folder are in `<folder>/logs/` (`runs/*.sh` write there).
