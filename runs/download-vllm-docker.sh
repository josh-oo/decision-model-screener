#!/usr/bin/env bash
# Rate-limited download of the vLLM Docker image (docker pull has no rate limit).
# Fetches the blobs of a pinned amd64 manifest with curl --limit-rate (resumable, sha256-checked) into an OCI
# image layout, then tars it. Load afterwards with (needs the docker group or sudo):
#   docker load -i data/docker/vllm-openai-v0.34.0.tar
# Usage: RATE=2M bash runs/download-vllm-docker.sh
# Other image: RATE=4M REPO=omnijev/flide TAG=0.1.21 DIGEST=sha256:b03fac9400bc7544bac63353773b9af93c0f2d46c5178e7a4f50ef52239353ff \
#   bash runs/download-vllm-docker.sh   (amd64 digest of omnijev/flide:0.1.21, checked 2026-11-24)
set -euo pipefail
RATE=${RATE:-2M}
REPO=${REPO:-vllm/vllm-openai}
TAG=${TAG:-v0.34.0}
# amd64 manifest of vllm/vllm-openai:v0.34.0 (built 2026-11-16, commit 62d4bc3c), checked 2026-11-24
DIGEST=${DIGEST:-sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484}
OUT=data/docker/${REPO##*/}-$TAG
REG=https://registry-1.docker.io/v2/$REPO
ACCEPT="application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.v2+json"

token() {
  curl -sSf "https://auth.docker.io/token?service=registry.docker.io&scope=repository:$REPO:pull" |
    python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])'
}

mkdir -p "$OUT/blobs/sha256"
curl -sSf -H "Authorization: Bearer $(token)" -H "Accept: $ACCEPT" "$REG/manifests/$DIGEST" \
  -o "$OUT/blobs/sha256/${DIGEST#sha256:}"
echo "${DIGEST#sha256:}  $OUT/blobs/sha256/${DIGEST#sha256:}" | sha256sum -c --quiet

blobs=$(python3 -c 'import sys,json;d=json.load(open(sys.argv[1]));[print(x["digest"],x["size"]) for x in [d["config"]]+d["layers"]]' \
  "$OUT/blobs/sha256/${DIGEST#sha256:}")
total=$(echo "$blobs" | awk '{s+=$2} END {print s}')
echo "$(echo "$blobs" | wc -l) blobs, $((total / 1000000)) MB at $RATE/s"

i=0
while read -r d size; do
  i=$((i + 1)); f="$OUT/blobs/sha256/${d#sha256:}"
  for try in $(seq 1 50); do
    if [ -f "$f" ] && [ "$(stat -c %s "$f")" -eq "$size" ]; then break; fi
    # token expires after ~5 min, so get a fresh one per attempt; -C - resumes the partial file
    curl -sSfL -C - --limit-rate "$RATE" --retry 3 -H "Authorization: Bearer $(token)" "$REG/blobs/$d" -o "$f" ||
      { echo "blob $i failed (try $try), retrying in 30 s"; sleep 30; }
  done
  echo "${d#sha256:}  $f" | sha256sum -c --quiet
  echo "$(date +%H:%M:%S) blob $i ok ($((size / 1000000)) MB)"
done <<< "$blobs"

MT=$(python3 -c 'import sys,json;print(json.load(open(sys.argv[1]))["mediaType"])' "$OUT/blobs/sha256/${DIGEST#sha256:}")
msize=$(stat -c %s "$OUT/blobs/sha256/${DIGEST#sha256:}")
echo '{"imageLayoutVersion":"1.0.0"}' > "$OUT/oci-layout"
cat > "$OUT/index.json" <<EOF
{"schemaVersion":2,"manifests":[{"mediaType":"$MT","digest":"$DIGEST","size":$msize,
 "annotations":{"io.containerd.image.name":"docker.io/$REPO:$TAG","org.opencontainers.image.ref.name":"$TAG"}}]}
EOF
tar -C "$OUT" -cf "$OUT.tar" oci-layout index.json blobs && rm -r "$OUT"
echo "done: $OUT.tar  (docker load -i $OUT.tar)"
