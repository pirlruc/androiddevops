#!/usr/bin/env bash
# Local CI parity (CI-008). Host PATH first; no extra OS packages.
# The checks below use bash tests, which `sh` would skip without failing.
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

uv run --with pyyaml python scripts/validate-yaml.py \
	docs/issues.yml \
	docs/guardrail-deviations.yml \
	docs/issues-sync-targets.yml \
	.github/dependabot.yml \
	.github/workflows/*.yml
sh scripts/check-submodule-pins.sh
python3 scripts/lint-doc-links.py --root "$ROOT"
uv lock --check --project scripts
uv run --frozen --project scripts --only-group test python -m pytest scripts/tests -q

if [[ -f .github/scaffold/scripts/issues-sync.py ]]; then
	python3 .github/scaffold/scripts/issues-sync.py --yaml docs/issues.yml --validate-only
fi

# CI-067: the suppression diff that CI runs on a pull request. The workflows set
# pinned_script, so this fetches the checker of the commondevops pin.
if [[ -f .github/scaffold/scripts/run-suppressions-local.sh ]] && git rev-parse --verify origin/main >/dev/null 2>&1; then
	sh .github/scaffold/scripts/run-suppressions-local.sh "$ROOT" origin/main
fi

# GS-DEPPATH-001: a Dependabot entry that finds no manifest fails without a pull request.
if [[ -f .github/scaffold/scripts/check-dependabot-from.py ]]; then
	python3 .github/scaffold/scripts/check-dependabot-from.py .
	# The second half of run_dependabot_policy in ops-repo-ci (SC-DEP-005).
	uv run --with pyyaml python .github/scaffold/scripts/dependabot_registries.py .
fi

# SC-DEP-004 thresholds: vendored packs equal the pinned guardrails.
if [[ -f docs/guardrails/android/profile.thresholds.yml ]]; then
	for pack in android kotlin; do
		cmp "scripts/${pack}.profile.thresholds.yml" "docs/guardrails/${pack}/profile.thresholds.yml"
	done
fi

# Shellcheck, actionlint, and semgrep at the versions and with the arguments of the
# commondevops pin (common-doc-verify, common-infra-lint, common-secrets-sast).
bash scripts/check-lint-parity.sh

queued=""
if command -v actionlint >/dev/null 2>&1; then
	actionlint .github/workflows/*.yml
else
	queued="${queued} actionlint"
fi
if command -v shellcheck >/dev/null 2>&1; then
	shellcheck --severity=error scripts/*.sh
else
	queued="${queued} shellcheck"
fi
if command -v shfmt >/dev/null 2>&1; then
	shfmt -d scripts/*.sh
else
	shfmt_bin="$(mktemp)"
	curl -sSfL --retry 5 --retry-delay 2 -o "${shfmt_bin}" \
		https://github.com/mvdan/sh/releases/download/v3.11.0/shfmt_v3.11.0_linux_amd64
	echo "1904ec6bac715c1d05cd7f6612eec8f67a625c3749cb327e5bfb4127d09035ff  ${shfmt_bin}" | sha256sum -c
	chmod +x "${shfmt_bin}"
	"${shfmt_bin}" -d scripts/*.sh
	rm -f "${shfmt_bin}"
fi
# The paths and the ruff version of the commondevops doc-verify job.
uvx ruff@0.17.8 check scripts/check-*.py scripts/fail-on-sarif-severity.py \
	scripts/gradle-to-cyclonedx.py scripts/pom_licenses.py scripts/safe_xml.py \
	scripts/validate-yaml.py scripts/lint-doc-links.py scripts/fuzz scripts/tests
if command -v zizmor >/dev/null 2>&1; then
	zizmor --min-severity=low .github/workflows
else
	queued="${queued} zizmor"
fi
if [ -f docker/android-maestro/Dockerfile ]; then
	if command -v hadolint >/dev/null 2>&1; then
		hadolint docker/android-maestro/Dockerfile .clusterfuzzlite/Dockerfile
	else
		queued="${queued} hadolint"
	fi
fi
if [[ -n "${queued}" ]]; then
	# shellcheck disable=SC2086
	ADO_DOCKER_STEPS="${queued# }" sh scripts/check-ci-docker.sh
fi

if [ -f docker/android-maestro/Dockerfile ]; then
	if [ -z "${DOCKER_HOST:-}${DOCKER_CONTEXT:-}" ] && [ -S "${HOME}/.docker/desktop/docker.sock" ]; then
		export DOCKER_HOST="unix://${HOME}/.docker/desktop/docker.sock"
	fi
	docker build -t android-maestro:local docker/android-maestro
	# hadolint, base image age, structure test, size, dive, dockle, Trivy, and
	# Grype, with the scripts of the pinned containerdevops release.
	bash scripts/check-image-gates.sh android-maestro:local
fi

# APP-PARSE-001: the devops-ci fuzz job, when scripts/ or .clusterfuzzlite/
# differ from origin/main (uncommitted changes included).
if git diff --quiet origin/main -- scripts .clusterfuzzlite 2>/dev/null; then
	echo "No parser change against origin/main: fuzzing skipped"
else
	if [ -z "${DOCKER_HOST:-}${DOCKER_CONTEXT:-}" ] && [ -S "${HOME}/.docker/desktop/docker.sock" ]; then
		export DOCKER_HOST="unix://${HOME}/.docker/desktop/docker.sock"
	fi
	bash scripts/run-fuzzers.sh 30
fi
