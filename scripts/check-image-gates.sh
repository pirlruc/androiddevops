#!/usr/bin/env bash
# Local parity for the containerdevops build gates: hadolint, base image age
# (DOCKER-BUILD-006), structure test, image size, dive efficiency
# (DOCKER-PERF-001), dockle (DOCKER-LINT-005), and the Trivy and Grype scan
# (DOCKER-SEC-001) that the android-maestro-image workflow runs. The scripts
# come from the containerdevops commit that the workflow pins, fetched into a
# temporary directory, so no sibling checkout is read.
set -euo pipefail

# Keep in step with the containerdevops pin in android-maestro-image.yml.
CDO_REPO="https://github.com/pirlruc/containerdevops.git"
CDO_SHA="46242787982d0d0ada255945672c7884c1480dfc" # 6.28.0
IMAGE="${1:-android-maestro:local}"

# dive and the scanners read DOCKER_HOST, not the docker context. Name the daemon
# of the current context (DOCKER_CONTEXT included), which is where the image was
# built.
if [ -z "${DOCKER_HOST:-}" ]; then
	DOCKER_HOST="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
	export DOCKER_HOST
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CTX="${ROOT}/docker/android-maestro"
# Under the home directory, because Docker Desktop shares only that tree.
cache="${XDG_CACHE_HOME:-${HOME}/.cache}/androiddevops-image-gates"
mkdir -p "${cache}"
work="$(mktemp -d -p "${cache}")"
trap 'rm -rf "${work}"' EXIT

git init -q "${work}/cdo"
git -C "${work}/cdo" fetch -q --depth 1 "${CDO_REPO}" "${CDO_SHA}"
git -C "${work}/cdo" checkout -q FETCH_HEAD -- scripts
test "$(git -C "${work}/cdo" rev-parse FETCH_HEAD)" = "${CDO_SHA}"
CDO="${work}/cdo"

tools="${work}/tools"
mkdir -p "${tools}"
HOME="${tools}" INSTALL_ONLY=hadolint,container-structure-test,dive,trivy,syft,grype \
	bash "${CDO}/scripts/install-container-tools.sh"
export PATH="${tools}/.local/bin:${PATH}"

# hadolint, age, structure test, size, and dive. The scan runs below with the
# same arguments as the workflow, so it is skipped here.
bash "${CDO}/scripts/check-container-local.sh" \
	--dockerfile "${CTX}/Dockerfile" --context "${CTX}" --image "${IMAGE}" \
	--structure-test "${CTX}/container-structure-test.yml" \
	--size-class ci_toolchain --skip-scan

echo "==> dockle"
DOCKLE_REPORT="${work}/dockle.json" sh "${CDO}/scripts/dockle-image.sh" "${IMAGE}"

echo "==> trivy and grype (os,library; fail level from the thresholds)"
sev="$(bash "${CDO}/scripts/read-thresholds.sh" vuln_fail_on_severity "${ROOT}/docs/guardrails/docker/profile.thresholds.yml")"
sev_up="$(printf '%s' "${sev}" | tr '[:lower:]' '[:upper:]')"
daemon="${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"
cd "${ROOT}"
export PATH="${tools}/.local/bin:${PATH}" IMAGE RESULTS_DIR="${work}/results" PKG_TYPES=os,library \
	IGNOREFILE=docker/android-maestro/.trivyignore.yaml
DOCKER_HOST="${daemon}" SEV="${sev_up}" bash "${CDO}/scripts/scan-image.sh" trivy
DOCKER_HOST="${daemon}" bash "${CDO}/scripts/scan-image.sh" syft
SEV="${sev}" bash "${CDO}/scripts/scan-image.sh" grype
echo "Image gates passed for ${IMAGE}."
