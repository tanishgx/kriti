#!/bin/sh
# Build Kriti OS into out/kriti-os.img. Needs Docker and about 70 GB free.
#   os/build.sh                                  the default models
#   KRITI_MODEL=llama3.2 os/build.sh             another chat model
#   KRITI_LITE=1 os/build.sh                     no models inside: small, and
#                                                downloaded once on the PC itself
# Extra arguments go to "docker build".
set -eu
cd "$(dirname "$0")/.."
docker build -f os/Dockerfile --platform linux/amd64 \
  --build-arg KRITI_MODEL="${KRITI_MODEL:-gemma4}" \
  --build-arg KRITI_VISION_MODEL="${KRITI_VISION_MODEL:-qwen3-vl:4b-instruct}" \
  --build-arg KRITI_LITE="${KRITI_LITE:-}" \
  -o out "$@" .
ls -lh out/kriti-os.img
