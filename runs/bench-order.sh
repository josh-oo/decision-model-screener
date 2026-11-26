#!/bin/bash
# vLLM throughput: record-first vs review-first state, with/without prefix caching. GPU 0 (bench_vllm.py). Log: runs/bench-order.log
cd /home/josh/experiments/decision-model-screener
B="/home/josh/.venvs/vllm/bin/python bench/bench_vllm.py --n 5000 --max-batched 8192"
run() { $B "$@" 2>&1 | grep -E "^RESULT|Error|error:" | tail -3 >> runs/bench-order.log; }
run --model runs/Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-4220 --tok data/processed/bench/tok_abs.jsonl --tag 08b-recfirst
run --model runs/Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-4220 --tok data/processed/bench/tok_abs.jsonl --tag 08b-recfirst-cache --prefix-caching
run --model runs/Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-4220 --tok data/processed/bench/tok_abs_rf.jsonl --tag 08b-revfirst
run --model runs/Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-4220 --tok data/processed/bench/tok_abs_rf.jsonl --tag 08b-revfirst-cache --prefix-caching
run --model runs/Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-1266 --tok data/processed/bench/tok_abs.jsonl --tag 4b-recfirst
run --model runs/Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/merged/checkpoints__checkpoint-1266 --tok data/processed/bench/tok_abs_rf.jsonl --tag 4b-revfirst-cache --prefix-caching
echo DONE >> runs/bench-order.log
