#!/usr/bin/env bash
# Builds the release APK of android-release-apk.yml. The signing values come from
# the environment and go to gradle.properties only while Gradle runs. Writes
# "certificate=<sha256>" to GITHUB_OUTPUT: the certificate of the release key, or
# empty when the build is unsigned.
set -euo pipefail

props="gradle.properties"
work="$(mktemp -d "${RUNNER_TEMP:-/tmp}/release-signing.XXXXXX")"
keystore="${work}/release.jks"
backup="${work}/gradle.properties"
appended=false
mode=""
umask 077

restore() {
	if [[ ${appended} == true ]]; then
		if [[ -f ${backup} ]]; then
			# Written in place, so the file keeps its mode.
			cat "${backup}" >"${props}"
			chmod "${mode}" "${props}"
		else
			rm -f "${props}"
		fi
	fi
	rm -rf "${work}"
}
trap restore EXIT

fail() {
	echo "::error::$1"
	exit 1
}

certificate=""
if [[ -z ${KEYSTORE_BASE64:-} ]]; then
	if [[ ${ALLOW_UNSIGNED:-false} != "true" ]]; then
		fail "keystore secrets are empty; set allow_unsigned to publish an unsigned APK"
	fi
elif [[ -z ${KEYSTORE_PASSWORD:-} || -z ${KEY_ALIAS:-} || -z ${KEY_PASSWORD:-} ]]; then
	fail "keystore_base64 is set but alias or a password is empty"
else
	# Gradle does not see org.gradle.project.* names that contain dots when they
	# are environment variables. A properties file does, and it keeps the
	# passwords off the Gradle command line.
	for value in "${KEYSTORE_PASSWORD}" "${KEY_ALIAS}" "${KEY_PASSWORD}"; do
		if [[ ${value} == *$'\n'* || ${value} == *'#'* || ${value} == *\\* ]]; then
			fail "a signing secret contains a newline, hash, or backslash"
		fi
		# Java properties drop the leading space of a value, which changes it.
		if [[ ${value} == [[:space:]]* ]]; then
			fail "a signing secret starts with a space or a tab"
		fi
	done
	base64 -d <<<"${KEYSTORE_BASE64}" >"${keystore}" || fail "keystore_base64 is not base64"
	export KEYSTORE_PASSWORD
	keytool -exportcert -keystore "${keystore}" -alias "${KEY_ALIAS}" \
		-storepass:env KEYSTORE_PASSWORD >"${work}/certificate.der" 2>"${work}/keytool.log" ||
		fail "the keystore does not open with keystore_password, or has no key_alias"
	certificate="$(sha256sum "${work}/certificate.der" | cut -d' ' -f1)"

	if [[ -f ${props} ]]; then
		mode="$(stat -c %a "${props}")"
		cp "${props}" "${backup}"
	fi
	appended=true
	# Only this user reads the file while it holds the passwords. A new file is
	# 0600 through the umask.
	if [[ -n ${mode} ]]; then
		chmod 600 "${props}"
	fi
	# Without a final newline the first property would join the last line of the
	# caller's file and corrupt both.
	if [[ -s ${props} && -n "$(tail -c 1 "${props}")" ]]; then
		echo >>"${props}"
	fi
	{
		echo "android.injected.signing.store.file=${keystore}"
		echo "android.injected.signing.store.password=${KEYSTORE_PASSWORD}"
		echo "android.injected.signing.key.alias=${KEY_ALIAS}"
		echo "android.injected.signing.key.password=${KEY_PASSWORD}"
	} >>"${props}"
fi

./gradlew --no-daemon "${GRADLE_TASK:?}"
echo "certificate=${certificate}" >>"${GITHUB_OUTPUT:-/dev/stdout}"
