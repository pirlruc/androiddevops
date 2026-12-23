#!/usr/bin/env bash
# Runs inside the ClusterFuzzLite builder (scripts/run-fuzzers.sh): compile the
# targets, then fuzz each one for SECONDS_PER_TARGET seconds. A crash input is
# written to /artifacts. Exits 1 when any target fails.
set -euo pipefail

compile
failed=""
for binary in "${OUT}"/fuzz_*; do
	[[ -f "${binary}" && "${binary}" != *.* ]] || continue
	target="$(basename "${binary}")"
	seeds="$(mktemp -d)"
	work="$(mktemp -d)"
	python3 -m zipfile -e "${OUT}/${target}_seed_corpus.zip" "${seeds}"
	echo "==> ${target} for ${SECONDS_PER_TARGET}s"
	if ! "${binary}" -max_total_time="${SECONDS_PER_TARGET}" -timeout=25 \
		-rss_limit_mb=2560 -print_final_stats=1 -dict="${OUT}/${target}.dict" \
		-artifact_prefix="/artifacts/${target}-" "${work}" "${seeds}"; then
		failed="${failed} ${target}"
	fi
done
chown -R "${HOST_UID}:${HOST_GID}" /artifacts
if [[ -n "${failed}" ]]; then
	echo "error: fuzzing found a failure in:${failed}" >&2
	exit 1
fi
