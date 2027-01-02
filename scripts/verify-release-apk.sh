#!/usr/bin/env bash
# verify-release-apk.sh DIR [CERTIFICATE_SHA256]
# Fails when DIR has no APK. With a certificate it also fails when an APK has no
# valid signature, or is signed with another key than the release key (a debug key
# gives a valid signature too). Prints the first APK as "apk=<path>".
set -euo pipefail

dir="${1:?usage: verify-release-apk.sh DIR [CERTIFICATE_SHA256]}"
expected="${2:-}"

if [[ ! -d ${dir} ]]; then
	echo "::error::${dir} does not exist; set apk_dir to the output folder of gradle_task" >&2
	exit 1
fi
mapfile -t apks < <(find "${dir}" -maxdepth 1 -type f -name '*.apk' | sort)
if [[ ${#apks[@]} -eq 0 ]]; then
	echo "::error::${dir} has no APK; set apk_dir to the output folder of gradle_task" >&2
	exit 1
fi

if [[ -n ${expected} ]]; then
	sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
	signer="$(find "${sdk:-/nonexistent}/build-tools" -mindepth 2 -maxdepth 2 -name apksigner 2>/dev/null | sort -V | tail -n 1 || true)"
	if [[ -z ${signer} ]]; then
		echo "::error::apksigner was not found in the build-tools of the Android SDK (CI-035)" >&2
		exit 1
	fi
	for apk in "${apks[@]}"; do
		if ! report="$("${signer}" verify --print-certs "${apk}" 2>&1)"; then
			echo "::error::${apk} has no valid signature" >&2
			printf '%s\n' "${report}" >&2
			exit 1
		fi
		# Each signer line, of every scheme and rotation entry. The source stamp
		# is not a signer of the APK.
		digests="$(sed -n '/^Source Stamp/!s/^.*Signer.*certificate SHA-256 digest: *//p' <<<"${report}" | tr 'A-F' 'a-f' | sort -u)"
		if [[ ${digests} != "${expected,,}" ]]; then
			echo "::error::${apk} is not signed with the release key" >&2
			exit 1
		fi
	done
fi
echo "apk=${apks[0]}"
