#!/bin/bash
# Uploads files through the Sync+Share upload link in .env (README "Updating the storage"), at most 2 MB/s.
#   bash runs/lrz-upload.sh <file> ...
set -euo pipefail
cd "$(dirname "$0")/.."
URL=$(sed -n 's/^LRZ_UPLOAD_URL=//p' .env | tr -d "\"' \r")
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
for f in "$@"; do
  # the link goes to curl on stdin, so it shows neither in the log nor in the process list
  ID=$(printf 'url = "%s"\n' "$URL" | curl -sSfL -c "$JAR" -K - | grep -oE '<input[^>]*fileLinkId[^>]*>' | grep -oE 'value="[^"]+"' | head -1 | cut -d'"' -f2) || true
  [ -n "$ID" ] || { echo "no fileLinkId on the link page (link expired?)"; exit 1; }
  echo "$(date '+%F %T') UTC  $(basename "$f") starts"
  printf 'url = "https://syncandshare.lrz.de/ul/%s"\n' "$ID" | curl -sSf --limit-rate 2M -b "$JAR" -K - --form-string ajax=1 -F "file=@$f" -w ' HTTP %{http_code}, %{size_upload} bytes sent\n'
  echo "$(date '+%F %T') UTC  $(basename "$f") done"
done
