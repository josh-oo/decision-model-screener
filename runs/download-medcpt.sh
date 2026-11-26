#!/bin/bash
# Download the three MedCPT models (Jin et al. 2023) at pinned revisions into data/models/ (not committed).
# Rate-capped and resumable (README "Large downloads"); weights checked against the LFS sha256.
#   RATE=2M setsid nohup bash runs/download-medcpt.sh > runs/download-medcpt.log 2>&1 &
cd "$(dirname "$0")/.."
SMALL="added_tokens.json config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.txt LICENSE"
# name revision weight-file sha256
while read -r NAME REV WEIGHTS SHA; do
  DIR=data/models/$(basename $NAME)
  mkdir -p $DIR
  for f in $SMALL $WEIGHTS; do
    for i in $(seq 1 50); do
      curl -sSfL -C - --limit-rate ${RATE:-2M} -o $DIR/$f https://huggingface.co/$NAME/resolve/$REV/$f && break
      echo "$(date +%T) $NAME/$f attempt $i failed, retrying in 60 s"; sleep 60
    done
  done
  echo "$REV" > $DIR/REVISION
  echo "$SHA  $DIR/$WEIGHTS" | sha256sum -c || exit 1
done <<'EOF'
ncbi/MedCPT-Cross-Encoder 71caf65d4927987813984f54c284405a13fcca49 pytorch_model.bin 61d5ccd48869e03500544525fc231641d7daa9ba267b202c82724750038dc1e0
ncbi/MedCPT-Query-Encoder d83a36cc6b8e3a5c5e9d9d6ba156808c1643dcbc model.safetensors 19d78c0d5eaee2f81e6c47c5425bbadcc0c6af016cbb5da4a000d64e59d6e342
ncbi/MedCPT-Article-Encoder d05a736da4bb84ee4057b7f7999485be6ed85465 model.safetensors a5d5ffe4d8666c1d0aa15f371b94fc3492ca8f927e5621abd4b3ee9fc845b0f3
EOF
echo "all MedCPT models downloaded"
