#!/usr/bin/env bash
# Local parity for CI gates that the host tools do not match: shellcheck, shfmt,
# actionlint and markdownlint-cli2 at the versions of the commondevops pin
# (docs / infra lint), and semgrep with the arguments of its secrets-sast job
# (`--error`, config auto).
# The scripts and the hash lock come from the commondevops commit that
# devops-ci.yml pins, fetched into a cache directory. Nothing is installed
# system-wide.
set -euo pipefail

# Keep in step with the commondevops pin in devops-ci.yml.
CDO_REPO="https://github.com/pirlruc/commondevops.git"
CDO_SHA="f7932e71ccde0323e83423dc58a2633d8d1a6341" # v6.33.0

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${ROOT}"
cache="${XDG_CACHE_HOME:-${HOME}/.cache}/androiddevops-lint-parity"
mkdir -p "${cache}"
work="${cache}/${CDO_SHA}"
if [[ ! -d "${work}/cdo/scripts" ]]; then
	rm -rf "${work}"
	mkdir -p "${work}/cdo"
	git init -q "${work}/cdo"
	git -C "${work}/cdo" fetch -q --depth 1 "${CDO_REPO}" "${CDO_SHA}"
	git -C "${work}/cdo" checkout -q FETCH_HEAD -- scripts
	test "$(git -C "${work}/cdo" rev-parse FETCH_HEAD)" = "${CDO_SHA}"
fi
CDO="${work}/cdo"

tools="${work}/tools"
if [[ ! -x "${tools}/.local/bin/shellcheck" || ! -x "${tools}/.local/bin/actionlint" || ! -x "${tools}/.local/bin/shfmt" ]]; then
	mkdir -p "${tools}"
	HOME="${tools}" INSTALL_ONLY=shellcheck,actionlint,shfmt bash "${CDO}/scripts/install-common-tools.sh"
fi
export PATH="${tools}/.local/bin:${PATH}"

echo "==> shellcheck $(shellcheck --version | sed -n 's/^version: //p') (common-doc-verify: default severity)"
# common-doc-verify passes ops-repo-ci shell_scripts: scripts/*.sh
shellcheck scripts/*.sh
echo "==> shellcheck (common-infra-lint: --severity=error)"
shellcheck --severity=error scripts/*.sh

echo "==> shfmt $(shfmt --version) --diff (common-doc-verify)"
shfmt --diff scripts/*.sh

echo "==> actionlint $(actionlint -version | head -1) with that shellcheck on the run blocks"
actionlint .github/workflows/*.yml

# common-doc-verify: npm ci from the pin's lockfile, then the same globs.
mdl="${CDO}/scripts/markdownlint"
if [[ ! -x "${mdl}/node_modules/.bin/markdownlint-cli2" ]]; then
	npm ci --ignore-scripts --silent --prefix "${mdl}"
fi
echo "==> markdownlint-cli2 (common-doc-verify)"
"${mdl}/node_modules/.bin/markdownlint-cli2" \
	"**/*.md" "#**/node_modules" "#**/.github/scaffold" "#**/_commondevops" "#**/.ci-venv"

if [[ ! -x "${work}/semgrep-venv/bin/semgrep" ]]; then
	uv venv -q --python 3.12 "${work}/semgrep-venv"
	uv pip install -q --python "${work}/semgrep-venv/bin/python" --no-deps --require-hashes \
		-r "${CDO}/scripts/requirements.txt"
fi
echo "==> semgrep $("${work}/semgrep-venv/bin/semgrep" --version 2>/dev/null | tail -1) --error --config auto (common-secrets-sast)"
# CI checks the repository out without the submodules, so they are excluded here.
# .claude and .agents are tracked files, not submodules, and CI scans them.
"${work}/semgrep-venv/bin/semgrep" scan --error --config auto \
	--exclude docs/guardrails --exclude .github/scaffold \
	. 2>&1 | tail -25

# common-suppression-diff runs check_suppressions.py of the commondevops pin
# before the vendored copy that check-ci-local.sh runs, and the pinned one can
# be stricter (CI-067).
if git rev-parse --verify origin/main >/dev/null 2>&1; then
	echo "==> check_suppressions.py of the commondevops pin (common-suppression-diff)"
	python3 "${CDO}/scripts/check_suppressions.py" --base origin/main
fi
