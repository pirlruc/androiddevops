#!/usr/bin/env bash
# Fuzz the script parsers with the ClusterFuzzLite builder (APP-PARSE-001).
# Usage: run-fuzzers.sh [SECONDS_PER_TARGET]  (default 60)
# The clusterfuzzlite actions pull their images by a moving :v1 tag, so local
# CI and the devops-ci fuzz job both run this script with the digest-pinned
# builder instead. Crash inputs land in ARTIFACTS (default fuzz-artifacts/).
set -euo pipefail
seconds="${1:-60}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"
artifacts="${ARTIFACTS:-${ROOT}/fuzz-artifacts}"
mkdir -p "${artifacts}"

image="androiddevops-cflite:local"
docker build -t "${image}" -f .clusterfuzzlite/Dockerfile .
docker run --rm \
	-e FUZZING_ENGINE=libfuzzer -e SANITIZER=address \
	-e ARCHITECTURE=x86_64 -e FUZZING_LANGUAGE=python \
	-e SECONDS_PER_TARGET="${seconds}" \
	-e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
	-v "${artifacts}:/artifacts" \
	"${image}" bash /src/androiddevops/scripts/cflite-fuzz.sh
