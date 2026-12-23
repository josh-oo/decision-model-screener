#!/bin/bash
# Test of the code release in a clean environment: fresh copy of release/ (no weights, scores or embeddings), both Python
# environments installed as in release/README.md, then the five notebooks in order with one model (PicoJev-0.8B seed 1; no
# ablation). Only downloaded files are reused: Cochrane and PMC pages, PubMed texts, PubMed baseline, CLEF TAR, HF cache.
# The embedding runs on GPU 1 (README's two-GPU route) while GPU 0 trains. Expected ~5 h.
#   setsid nohup bash runs/release-pipeline-test.sh > runs/release-pipeline-test.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD T=$PWD/runs/release_test/screener-release
[ ! -e "$T" ] || { echo "$T exists, move it away first"; exit 1; }
unset SCREENER_DATA SCREENER_RUNS SCREENER_WEIGHTS ONEJEV PYTHONPATH VIRTUAL_ENV
log() { echo "$(date '+%F %T') UTC  $*"; }
trap 'log "FAILED (line $LINENO)"' ERR

log "copy of the release"
mkdir -p "$T"
(cd release && git ls-files -co --exclude-standard . | while read -r f; do [ -e "$f" ] && echo "$f"; done | tar cf - -T -) | tar xf - -C "$T"
mkdir -p "$T"/data/raw/{cochrane_pages,pubmed_baseline}
ln -s "$ROOT"/data/raw/cochrane_full/*.html "$T/data/raw/cochrane_pages/"
for x in CD008122:CD008122_pub2 CD008691:CD008691_pub2 CD009925:CD009925 CD011548:CD011548 CD011549:CD011549; do
  ln -s "$ROOT/data/raw/cochrane_pmc/${x%%:*}.html" "$T/data/raw/cochrane_pages/10_1002_14651858_${x##*:}_pmc.html"
done
ln -s "$ROOT"/data/raw/pubmed_baseline/*.xml.gz "$T/data/raw/pubmed_baseline/"
cp data/release/raw/pubmed.jsonl "$T/data/raw/pubmed.jsonl"
cp -r release/data/raw/clef_tar "$T/data/raw/clef_tar"

cd "$T"
log "environments"
python3.12 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/pip install -q --no-build-isolation causal-conv1d==1.7.0
git clone -q https://github.com/OmniJev/OneJev external/OneJev && git -C external/OneJev checkout -q 9bacd38
python3.12 -m venv .venv-vllm
.venv-vllm/bin/pip install -q vllm==0.34.0 peft==0.22.0 pandas ipykernel papermill==2.7.0
.venv/bin/pip freeze > freeze-train.txt; .venv-vllm/bin/pip freeze > freeze-vllm.txt

log "embedding starts on GPU 1"
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 .venv-vllm/bin/python -m screener.search embed > embed.log 2>&1 &
EMBED=$!

mkdir -p runs/notebooks; cd notebooks
nb() { local env=$1 n=$2; shift 2; log "$n starts"; "../$env/bin/papermill" "$n.ipynb" "../runs/notebooks/$n.ipynb" -k python3 --no-progress-bar "$@"; log "$n done"; }
nb .venv 1_data
nb .venv 2_train -y '{gpu: 0, picojev: [["0.8B", 1]], clef_only: []}'
nb .venv-vllm 3_evaluate -y '{gpu: 0, evaluations: {test: {PicoJev-0.8B: [PicoJev-0.8B_seed1], OneJev-0.8B: [OneJev-0.8B]}}}'
log "waiting for the embedding"; wait $EMBED; log "embedding done"
nb .venv-vllm 4_search -y '{gpu: 0, systems: {PicoJev-0.8B: [PicoJev-0.8B_seed1]}}'
nb .venv-vllm 5_significance
log "ALL DONE"
