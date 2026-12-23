#!/usr/bin/env bash
# Waits until all-fixture-wrappers.yml has passed on a commit (KT-BUILD-003).
# Scorecard Binary-Artifacts accepts a fixture wrapper jar only after that run.
# Usage: wait-for-wrapper-check.sh COMMIT   (GH_TOKEN with actions: read, GH_REPO)
set -euo pipefail

commit="${1:?commit}"
tries="${WAIT_TRIES:-36}"
pause="${WAIT_SECONDS:-5}"

for ((try = 1; try <= tries; try++)); do
	state="$(gh run list --workflow all-fixture-wrappers.yml --commit "${commit}" \
		--limit 1 --json status,conclusion --jq '.[0] | "\(.status) \(.conclusion)"')"
	case "${state}" in
	"completed success")
		echo "the wrapper check passed on ${commit}"
		exit 0
		;;
	"completed "*)
		echo "::error::the wrapper check ended with: ${state#completed }"
		exit 1
		;;
	esac
	sleep "${pause}"
done
echo "::error::the wrapper check did not finish on ${commit} (last state: ${state})"
exit 1
