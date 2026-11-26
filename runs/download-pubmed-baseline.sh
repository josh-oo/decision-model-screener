#!/bin/bash
# PubMed annual baseline 2026 (pubmed26n0001..1334.xml.gz, about 54 GB) into data/raw/pubmed_baseline/ (not committed).
#   JOBS=8 RATE=512K setsid nohup bash runs/download-pubmed-baseline.sh > data/raw/pubmed_baseline.log 2>&1 &
# NCBI serves about 0.4 MB/s per connection, so JOBS files download in parallel, each capped at RATE
# (total at most JOBS x RATE; README "Large downloads"). Resumable (-C -), each file checked against its .md5.
# Re-running skips files whose md5 already matches.
cd "$(dirname "$0")/.."
export BASE=https://ftp.ncbi.nlm.nih.gov/pubmed/baseline
export DIR=data/raw/pubmed_baseline
export RATE=${RATE:-512K}
mkdir -p $DIR
curl -sSfL $BASE/ | grep -o 'href="pubmed[0-9]*n[0-9]*\.xml\.gz"' | cut -d'"' -f2 | sort -u > $DIR/files.txt
echo "$(date +%T) $(wc -l < $DIR/files.txt) files, ${JOBS:-8} connections at $RATE each"

ok() { [ -s $DIR/$1 ] && [ -s $DIR/$1.md5 ] && [ "$(md5sum < $DIR/$1 | cut -d' ' -f1)" = "$(grep -o '[0-9a-f]\{32\}' $DIR/$1.md5)" ]; }
fetch_one() {
  f=$1
  ok $f && return 0
  for i in $(seq 1 30); do
    if curl -sSfL -o $DIR/$f.md5 $BASE/$f.md5 && curl -sSfL -C - --limit-rate $RATE -o $DIR/$f $BASE/$f; then
      ok $f && { echo "$(date +%T) ok $f"; return 0; }
      rm -f $DIR/$f  # complete transfer but md5 mismatch: start that file over
    fi
    echo "$(date +%T) $f attempt $i failed, retrying in 60 s"; sleep 60
  done
  echo "$(date +%T) GAVE UP $f"
}
export -f ok fetch_one
xargs -P ${JOBS:-8} -n 1 bash -c 'fetch_one "$0"' < $DIR/files.txt
n=0; while read f; do ok $f || n=$((n+1)); done < $DIR/files.txt
echo "$(date +%T) finished, $n files missing or failed (re-run to retry)"
