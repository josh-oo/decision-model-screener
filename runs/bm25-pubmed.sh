#!/bin/bash
# BM25 baseline for the search without a Boolean query (scripts/bm25_pubmed_search.py; fixed 2026-12-16): exact BM25
# over the whole 2026 PubMed baseline, 20 Intervention test reviews, queries title and HyDE text, top 50,000, same date
# limit and labels as the dense search. CPU only, no model, no API. Test scored once.
#   bash runs/bm25-pubmed.sh        log: runs/bm25-pubmed.log
# Output: runs/bm25_pubmed/, results/dense_search/bm25_pubmed{.md,_per_review.csv,_tests.csv}
set -euo pipefail
cd "$(dirname "$0")/.."
{
  date '+%F %T start'
  .venv/bin/python scripts/bm25_pubmed_search.py count --workers 48   # skips finished files
  .venv/bin/python scripts/bm25_pubmed_search.py search
  .venv/bin/python scripts/bm25_pubmed_search.py report
  date '+%F %T done'
} >> runs/bm25-pubmed.log 2>&1
