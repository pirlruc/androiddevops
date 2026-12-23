#!/usr/bin/env bash
# ClusterFuzzLite build script, run by `compile` in .clusterfuzzlite/Dockerfile.
# Bundles each Atheris target with the script it loads, zips its seed corpus,
# copies its dictionary, and fails when a target binary is missing (CI-064).
set -euo pipefail

declare -A loads=(
	[fuzz_sarif]=fail-on-sarif-severity.py
	[fuzz_gradle_deps]=gradle-to-cyclonedx.py
	[fuzz_cyclonedx_licenses]=check-cyclonedx-licenses.py
)

cd "${SRC}/androiddevops/scripts/fuzz"
for target in "${!loads[@]}"; do
	# The loaded script is data to PyInstaller, so its imports are named here.
	compile_python_fuzzer "${target}.py" \
		--add-data "../${loads[${target}]}:." \
		--hidden-import argparse --hidden-import hashlib --hidden-import json \
		--hidden-import math --hidden-import os --hidden-import re
	(cd "corpus/${target}" && python3 -m zipfile -c "${OUT}/${target}_seed_corpus.zip" .)
	cp "${target}.dict" "${OUT}/${target}.dict"
done

for target in "${!loads[@]}"; do
	if [[ ! -x "${OUT}/${target}" ]]; then
		echo "error: fuzz target ${target} was not built (CI-064)" >&2
		exit 1
	fi
done
