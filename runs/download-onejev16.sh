#!/bin/bash
# Rate-limited download of OmniJev/OneJev1.6-{0.8B,4B,9B,27B} into the HF cache (snapshot layout, as
# runs/download-onejev9b.sh). curl at a capped rate (AGENTS.md: fragile connection), resumable (-C -), LFS files
# checked against their sha256. Sizes: 0.8B 1.7 GB, 4B 9.1 GB, 9B 18.8 GB, 27B 54.7 GB.
#   RATE=5M setsid nohup bash runs/download-onejev16.sh > runs/download-onejev16/log.txt 2>&1 &
#   SIZES="0.8B 4B" ... to download a subset.
set -euo pipefail
# Revisions = main, checked 2026-11-25 (last modified 2026-11-10).
declare -A REV=(
  [0.8B]=bcd88a382f314b26cb7b1b7f369c1ed3502ee7a0
  [4B]=a16abc067498ff3a15411bdb82f2517dbe43c565
  [9B]=89f13652c738b2edc1484fe2a0d0ca8567e5b568
  [27B]=15ee9166416a1fd1e1dcab18dd1824c050ccfbbb
)
declare -A SHA=(
  [0.8B]="eae610deade88d06af4be8e94ede49a72bba1fff61495128f92bd3947975cc18 model.safetensors"
  [4B]="f366fda07e8b771de08a72a254f4db392d28254a2158c12b55c7623ed1d46c61 model.safetensors"
  [9B]="6b724660a12fbcac3c766d319f093a3e17c903b8e969f0e26f944f3464c90bca model.safetensors"
  [27B]="a21cf51ee7184ff3027054d2c189a4ffd1a431c0b8bf03710c15c7e1edb712c9 model-00001-of-00002.safetensors
1a39c8330c6668f47b6a7d8d0c8e0d0848195c3463668335f51c71d885998a93 model-00002-of-00002.safetensors"
)
SMALL=".gitattributes README.md config.json decision_config.json generation_config.json chat_template.jinja
       processor_config.json tokenizer_config.json tokenizer.json"

for s in ${SIZES:-0.8B 4B 9B 27B}; do
  REPO=OmniJev/OneJev1.6-$s; R=${REV[$s]}
  HUB=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev1.6-$s
  DIR=$HUB/snapshots/$R
  mkdir -p "$DIR" "$HUB/refs"
  echo -n $R > "$HUB/refs/main"
  files="$SMALL $(echo "${SHA[$s]}" | awk '{print $2}')"
  [ $s = 27B ] && files="$files model.safetensors.index.json"
  echo "$(date '+%F %T') start $REPO@$R"
  for f in $files; do
    for i in $(seq 1 50); do
      curl -sSfL -C - --limit-rate ${RATE:-2M} -o "$DIR/$f" https://huggingface.co/$REPO/resolve/$R/$f && break
      echo "$(date +%T) $f attempt $i failed, retrying in 60 s"; sleep 60
    done
    echo "$(date +%T) $s $f ok"
  done
  (cd "$DIR" && echo "${SHA[$s]}" | sed 's/ /  /' | sha256sum -c -)
  echo "$(date '+%F %T') done: $DIR"
done
