# Workflows

Pin `uses:` to a commit SHA. Pass that SHA as `scripts_ref`. Pass
`secrets.checkout_token` as `github.token` while this repo is public, and as a
contents:read token after it is private.

A public caller cannot call these workflows once this repository is private.
Copy the workflow file at the pinned tag into the caller instead.

Tag 1.10.0 is the current release. Replace `<sha>` below with the commit that
tag points at, and pass the same value as `scripts_ref`. Do not move
`1.0.0` through `1.9.0`.

```yaml
jobs:
  android:
    permissions:
      contents: read
    uses: pirlruc/androiddevops/.github/workflows/android-gradle-ci.yml@<sha>
    with:
      scripts_ref: <sha>
    secrets:
      checkout_token: ${{ secrets.GITHUB_TOKEN }}
```

Every workflow takes `scripts_ref` (required, 40 hex characters) and the optional
secret `checkout_token`, except `android-jvm-fuzz.yml` and `android-jni-checks.yml`.
Those two run only the caller's own build and take neither.
A job that checks out the androiddevops scripts reads the commit of its own
workflow file (`job.workflow_sha`, which is the `uses:` pin), fails unless
`scripts_ref` names that same commit, and checks out that commit (CI-034).

Every reusable workflow takes `runs_on`, a JSON value for `runs-on` (default
`"ubuntu-24.04"`). Each one also declares `workflow_dispatch`, only so that
CodeQL reads a trigger (CI-034): a dispatched run has no inputs and fails.

The Gradle cache is keyed on the workflow, the job, `concurrency_suffix`, the
task and the build files (CI-017).

Every reusable workflow also takes `concurrency_suffix` (default empty). Its
concurrency group is the workflow name, `github.workflow`, `github.ref`, and that
suffix (CI-058), so two workflows in one caller do not cancel each other. Pass
a distinct suffix when one caller calls the same workflow twice, for example in
a matrix. Only a superseded pull request run is cancelled. `android-release-apk.yml`
is never cancelled. `android-codeql.yml` also puts the suffix in its SARIF category
and artifact name.

## `android-gradle-ci.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `java_version` | `17` | Temurin major version |
| `gradle_tasks` | `:app:assembleDebug` | The Gradle invocation |
| `validate_wrapper` | `true` | Run wrapper validation before Gradle |
| `upload_apk` | `false` | Upload `apk_path` as `artifact_name` for one day |
| `apk_path` | `app/build/outputs/apk/debug/app-debug.apk` | APK to upload |
| `artifact_name` | `android-debug-apk` | Artifact name |
| `runs_on` | `"ubuntu-24.04"` | JSON value for `runs-on` |
| `guardrail_checks` | `false` | Run the Kotlin and Android guardrail scripts after Gradle |
| `enable_vcpkg` | `false` | Clone vcpkg and export `VCPKG_ROOT` before Gradle |
| `vcpkg_commit` | a pinned commit | Used when `enable_vcpkg` is true |
| `vcpkg_triplet` | empty | Binary-cache triplet. Empty uses the host |
| `registry_token` | secret | contents:read on a private vcpkg git registry |
| `sdk_packages` | empty | Packages for `sdkmanager`, split on spaces and newlines. Empty skips the install. The job stays on the GitHub runner. There is no Android SDK image. |
| `cache_path` | empty | Newline-separated paths for `actions/cache`. Empty skips the cache. |
| `cache_key` | empty | Required when `cache_path` is set |
| `cache_restore_key` | empty | Optional `restore-keys` prefix |
| `pre_command` | empty | Shell after the SDK install and cache restore. `command_token` is exported as `GUARDRAILS_READ_TOKEN` |
| `post_command` | empty | Shell after Gradle |
| `quality_mode` | empty | Opt-in gate after `gradle_tasks`: `roborazzi-verify` (`verifyRoborazziDebug`), `compose-lint` (`lintDebug`) or `api-check` (`apiCheck`). Any other value fails (CI-035). A `record*` task is never run, and `quality_task` cannot name one. |
| `quality_task` | empty | Replaces the task of the mode. A step runs `./gradlew help --task <task>` first and fails when Gradle has no such task. |
| `upload_reports` | `false` | Upload `report_paths` with `if: always()` |
| `report_paths` | empty | Newline-separated paths. Empty uses the paths of the mode: roborazzi `**/build/outputs/roborazzi/**` and `**/build/reports/tests/**`, compose-lint `**/build/reports/lint-results-*`, api-check `**/build/api/**` |
| `report_artifact_name` | `android-quality-reports` | Artifact name of the reports |
| `timeout_minutes` | `45` | Job timeout |

`api-check` also runs `git diff --exit-code -- ':(glob)**/api/*.api'` after the
task, so a dump that changed during the run fails (KT-API-005, KT-API-006).
`roborazzi-verify` covers CUI-TEST-001 and `compose-lint` covers CUI-LINT-001
when the caller has the `compose-lint-checks` lint in `lintChecks`. The
goldens are recorded by a developer (`recordRoborazziDebug`) and committed. Every
input is off by default, so an existing caller sees no change.

`command_token` is an optional secret.

## `android-jni-checks.yml`

JNI-BUILD-001 and JNI-BUILD-002. Two jobs, each with `contents: read`.

| Input | Default | Meaning |
| --- | --- | --- |
| `native_dir` | `native` | Directory with `CMakeLists.txt`. The job fails when it is missing or empty |
| `sanitizers` | `address,undefined` | `-fsanitize` list of the Debug host build |
| `ctest_args` | empty | Extra `ctest` arguments, for example `-LE failcase` |
| `jvm_check_task` | empty | Gradle arguments of a JVM test that loads the native library. Empty skips `jvm-checkjni` |
| `gradle_dir` | `.` | Directory of `gradlew` for `jvm-checkjni` |
| `java_version` | `17` | Temurin major version of `jvm-checkjni` |
| `runs_on` | `"ubuntu-24.04"` | JSON value for `runs-on` |
| `validate_wrapper` | `true` | Run wrapper validation before `jvm-checkjni` runs Gradle |

`host-sanitizers` builds with `-fno-sanitize-recover=all`, sets
`halt_on_error=1` and runs `ctest --no-tests=error`, so a run that finds no test
fails (CI-035). `jvm-checkjni` sets `JAVA_TOOL_OPTIONS=-Xcheck:jni` and fails on
a `WARNING in native method` line in the Gradle log. The caller needs `cmake`
and a C++ compiler on the runner, and its Gradle task builds the library.
CheckJNI on an emulator is not run here. A caller that boots one runs
`adb shell setprop dalvik.vm.checkjni true` before its instrumented tests.

`fixtures/android-app` is the test project of this repository: the pass and
fail variants of every mode above. `-Pfailcase` (or `failcase=true` in
`gradle.properties`) turns on the failing variant.

## `android-codeql.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `validate_wrapper` | `true` | Run wrapper validation before Gradle (KT-BUILD-003) |
| `java_version` | `17` | Temurin major version |
| `build_command` | required | Compile command CodeQL traces |
| `upload` | `never` | `never`, `always`, or `failure-only` |
| `min_severity` | `high` | SARIF rank that fails the job |

The analyze job keeps `contents: read`. A separate job uploads SARIF and is
the only job with `security-events: write`. It runs when `upload` is not
`never`.

## `android-mobsf.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `python_version` | `3.13` | Interpreter for the hash-locked install |
| `source_paths` | `app/src/main domain/src/main data/src/main` | Space-separated scan roots |
| `min_severity` | `high` | SARIF rank that fails the job |

The job installs uv (`astral-sh/setup-uv`, pinned) and runs
`uv sync --frozen --only-group mobsfscan` against `scripts/uv.lock`, which
installs exactly the locked distributions and checks every hash. The overrides
for semgrep's exact pins live in `[tool.uv] override-dependencies` in
`scripts/pyproject.toml`, so nothing is resolved in the caller's run.
The job puts the venv on `PATH`, runs `semgrep --version`, and fails when the
JSON report has an `errors` entry (`scripts/check-mobsfscan-engine.py`), so a
scan never passes without its semgrep rules.

## `android-apk-sbom.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `java_version` | `17` | Temurin major version |
| `assemble_task` | `:app:assembleDebug` | Task that produces the APK |
| `apk_path` | `app/build/outputs/apk/debug/app-debug.apk` | APK passed to the bill |
| `gradle_configuration` | `debugRuntimeClasspath` | Configuration printed for the bill |
| `dependencies_task` | `:app:dependencies` | Task that prints the classpath |
| `validate_wrapper` | `true` | Run wrapper validation before Gradle (KT-BUILD-003) |
| `pre_command` | empty | Shell command after checkout, before the wrapper validation and Gradle |

osv-scanner 2.6.0 is pinned by SHA-256. High and critical findings fail.

`license_gate_exclude` (default empty) takes `name` or `group:name` entries,
separated by commas. Each component of the bill carries the licences of its POM
file in the Gradle cache, or of a parent POM. The job fails on a denied licence,
on a component with no licence data, and on a bill with no component
(SC-LIC-001). The same input and rules apply to `android-release-apk.yml`.

## `android-emulator.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `java_version` | `17` | Temurin major version |
| `api_level` | `36` | System image API level |
| `target` | `google_apis` | System image target |
| `arch` | `x86_64` | System image architecture |
| `script` | `./gradlew --no-daemon :app:connectedDebugAndroidTest` | Command run after boot |
| `boot_timeout_seconds` | `600` | Digits. Wait for `sys.boot_completed` |
| `pre_emulator_script` | empty | Shell before the emulator process. Written to a file, not inlined |
| `retry_count` | `1` | `0` or `1` extra attempt |
| `gpu_mode` | `swiftshader_indirect` | `-gpu` of the emulator: `swiftshader_indirect`, `swangle` or `auto` |
| `maestro_flows` | empty | Relative folder of Maestro flows, run after `script` |
| `maestro_image` | the newest release | `android-maestro` pinned by digest |
| `validate_wrapper` | `true` | Run wrapper validation before Gradle |
| `packages_token` | secret | `packages:read` on the Maestro image. Empty uses `github.token` |

The caller job grants `contents: read` and `packages: read`. The
`android-maestro` package is private, so its settings give the caller repository
read access, or the caller passes `packages_token`.

A run needs evidence of a device test: a result under
`build/outputs/androidTest-results` written by this run, or `maestro_flows`.
A failed test is printed with its message, and the reports are kept for one day.

The job enables KVM before boot and refuses to fall back to software
acceleration. The runner `script:` is one line,
`bash .androiddevops/scripts/emulator-run.sh`. The caller command is passed
in the environment. Keep this workflow off pull requests.

## `android-release-apk.yml`

| Input | Default | Meaning |
| --- | --- | --- |
| `environment` | empty | GitHub Environment selected by the build job |
| `java_version` | `17` | Temurin major version |
| `gradle_task` | `:app:assembleRelease` | Task that produces the APK |
| `artifact_name` | `android-release-apk` | Artifact name. Pass the same name to common-release |
| `sbom` | `true` | Write `sbom_name` from `gradle_configuration` and fail on high or critical OSV findings |
| `gradle_configuration` | `releaseRuntimeClasspath` | Configuration printed for the bill |
| `sbom_name` | `app-release.cdx.json` | Bill file name inside the artifact |
| `allow_unsigned` | `false` | When false, empty keystore secrets fail the job |
| `apk_dir` | `app/build/outputs/apk/release` | Folder with the APK. Set it when `gradle_task` builds another module or flavor |
| `dependencies_task` | `:app:dependencies` | Task that prints the classpath for the bill |
| `validate_wrapper` | `true` | Run wrapper validation before Gradle, so an unknown wrapper jar never sees the keystore secrets (KT-BUILD-003) |
| `pre_command` | empty | Shell command after checkout, before the wrapper validation and Gradle |
| `release_tag` | empty | Annotated SemVer tag to check out and build. Empty uses the tag of a tag run |
| `allow_untagged` | `false` | Build with no release tag. The result is not a release |
| `changelog` | `CHANGELOG.md` | File with the `## [<version>]` section of the tag |
| `license_gate_exclude` | empty | Components the licence gate skips |

With a tag, the job fails unless the tag is annotated and names the checked-out
commit, the changelog has its section, and the `versionName` of each APK is the
tag without its `v` (REL-VER-003, `scripts/check-release.py`). A manual release
passes `release_tag: ${{ inputs.tag }}`.

Signing secrets, all or none: `keystore_base64`, `keystore_password`,
`key_alias`, `key_password`. The step appends them to `gradle.properties`,
keeps that file at mode 0600 while Gradle runs, and restores it when it exits. They are not Gradle command arguments.
The keystore file is removed when the step exits. Every APK in `apk_dir` must
pass `apksigner verify`, and every signer must be the release key, so an unsigned
or debug-signed APK fails, whatever its file name is. `scripts/assemble-release.sh`
and `scripts/verify-release-apk.sh` do this. Gradle dependency cache is off on this job.

Pass that artifact name to
[common-release](https://github.com/pirlruc/commondevops/blob/v6.36.1/.github/workflows/common-release.yml)
`release_artifact` from a later job in the same run. common-release writes the
`.sha256` files. The caller job cannot set `environment` on this workflow; the
`environment` input is what selects it.

## `android-maestro-image.yml`

Builds and publishes `ghcr.io/pirlruc/android-maestro`. It runs on pull
requests that touch `docker/android-maestro/`, on `workflow_dispatch`, and
when a GitHub Release is published.

| Input | Default | Meaning |
| --- | --- | --- |
| `publish` | `false` | `workflow_dispatch` only. Also pushes the image |

The release event publishes without that input. Docker Hub is skipped.
`containerdevops` is pinned at tag 6.28.0 (`4624278`) and the release digest
job at commondevops v6.36.1 (`2773fc5`). The image is linux/amd64. The scan
job is blocking and reads `docker/android-maestro/.trivyignore.yaml`.
`publish` needs `build` and `scan`, so a failed lint or scan publishes
nothing. The build, scan, and publish jobs skip a Dependabot or fork pull
request, whose token cannot write packages. A pull request run cancels the
previous one. A release or dispatch run never cancels. The publish job signs
the image when this repository is public (a failed signature, attestation or
platform check fails the job) and sets `image_documentation` and
`image_url`.
