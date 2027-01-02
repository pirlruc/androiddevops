# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- README, `scripts/run-maestro.sh` and the `maestro_image` default of `android-emulator.yml` pin the 2.0.0 `android-maestro` index digest (CI-062).

## [2.0.0] - 2027-01-02

### Breaking changes for callers

- **Breaking.** The licence of the repository changes from MIT to Apache-2.0, with a `NOTICE` file (AND-NJORD-001-T1).
- `android-emulator.yml` needs `packages: read` in the caller job's `permissions`. Without it GitHub refuses the whole workflow run. The private `android-maestro` package must also give the caller repository read access, or pass the `packages_token` secret.
- `android-emulator.yml` fails a run with no executed device test and no `maestro_flows`. A `script` such as `./gradlew :app:testDebugUnitTest` no longer passes (AND-DES-03).
- `android-release-apk.yml` needs a release tag: a tag run, or the new `release_tag` input. It fails unless the tag is annotated and SemVer, `CHANGELOG.md` has its section, and each APK has that `versionName` (REL-VER-003). `allow_untagged: true` builds without a tag (AND-BUG-07).
- `android-apk-sbom.yml` and `android-release-apk.yml` fail on a dependency with no licence in its POM or a parent POM. `license_gate_exclude` names a reviewed one (SC-LIC-001, AND-BUG-01).
- `android-codeql.yml`, `android-emulator.yml`, `android-jni-checks.yml` and `android-jvm-fuzz.yml` validate the Gradle wrapper. `validate_wrapper: false` turns it off (KT-BUILD-003).
- `guardrail_checks: true` parses the files: every nested `build.gradle.kts` that configures the compiler needs `allWarningsAsErrors` set to a literal `true`, and `false` fails anywhere (AND-BUG-03).
- A signing secret that starts with a space or a tab fails, and every signer of an APK must be the release key, so a rotated key lineage fails (AND-BUG-04).

### Added

- `runs_on` on every reusable Linux job (AND-NJORD-001-T2).
- `android-emulator.yml`: `gpu_mode` (`swiftshader_indirect`, `swangle` or `auto`), the failed device tests with their messages in the log, and their reports as an artifact for one day (AND-EMUREPORT-001).

### Changed

- Pins containerdevops 6.28.0 (`46242787982d0d0ada255945672c7884c1480dfc`) for the `android-maestro` lint, build, scan, publish and registry sweep and for `scripts/check-image-gates.sh`. A failed cosign signature, attestation, provenance or platform check fails the publish, and the image lint runs with ci-lint 6.36.0 (AND-PIN-002-T4).
- `ruff.toml` ignores PIE810 in the scaffold-built `scripts/lint-doc-links.py` only, under the CI-067 deviation, review 2027-01-16 (AND-SCAFFOLDLINT-001).
- README and the `maestro_image` default of `android-emulator.yml` pin the 1.16.0 `android-maestro` index digest (CI-062).
- Each reusable workflow declares `workflow_dispatch`, so CodeQL reports no untrusted checkout, and the CI-067 deviation is removed (CI-034, AND-SELFCALL-001). A dispatched run has no inputs and fails.
- The Gradle cache is keyed per workflow, job, `concurrency_suffix` and task (CI-017). The first run after the update starts with an empty cache.
- `android-mobsf.yml` defaults to Python 3.13 (PY-RUN-003).
- Pins commondevops v6.36.1. The self-CI runs the Dependabot policy check, passes `scaffold_token`, and uses ruff 0.17.8 and ci-lint 6.36.0 in local CI (SC-DEP-006).
- The self-CI and the weekly security run send their scan reports, and the rescans of the published image, to DefectDojo while the repository variable `DEFECTDOJO_URL` is set. No artifact of a caller or fixture build is sent (CI-071).
- A newer push to `main` no longer cancels a running self-CI, so an upload is not cut off (CI-002).
- guardrails 1.25.3 and github-scaffold 1.25.4. The vendored suppression checker is removed: CI and local CI run the checker of the commondevops pin.

### Fixed

- `android-emulator.yml` failed to upload the test reports when `concurrency_suffix` held a slash. The artifact name now replaces such characters with `-` (CI-058).
- `android-release-apk.yml` checks out `github.sha` on a run without a tag and without `release_tag` (CI-034).
- The licence gate passed every APK: the bill carried no licence. Licences now come from the POM files, and a bill with no component fails (SC-LIC-001).
- `android-emulator.yml` could not pull the private Maestro image, and mounted an empty folder when `ANDROID_HOME` had no `platform-tools`.
- The `android-maestro` build pins `curl` 8.5.0-2ubuntu10.18; Ubuntu no longer serves 10.17.
- `scripts/check-ci-local.sh` run with `sh` skipped its bash tests without failing. It now starts bash, and it keeps a `DOCKER_CONTEXT` that the caller set. `scripts/check-image-gates.sh` reads the daemon of that context.
- `assemble-release.sh` keeps `gradle.properties` at mode 0600 while it holds the passwords. `verify-release-apk.sh` reads the signer lines of apksigner 37.
- `--tests *.FuzzTest` is no longer matched against workspace files, and the vcpkg cache key reads manifests in sub-folders.

- `scripts/run-maestro.sh` starts the 1.16.0 `android-maestro` image. Its default was still the image of 1.7.0, and a test now compares it with the README (CI-062).

## [1.16.0] - 2026-12-23

### Changed

- README and the `maestro_image` default of `android-emulator.yml` pin the 1.15.1 `android-maestro` index digest (CI-062).
- `android-gradle-ci.yml` and the fuzz job of the self-CI keep their artifacts for 1 day, down from 7 (CI-041).
- `github/codeql-action` 4.39.7 and `gradle/actions` 6.5.0 in every workflow.
- Pins commondevops v6.33.0 and containerdevops 6.27.0. The seven files of the suppression checker are the copies of that release, and `check_vendored_copies` compares them on each pull request.

### Stricter gates

- `android-apk-sbom.yml` and `android-release-apk.yml` run `gradle/actions/wrapper-validation` before the first Gradle call. A caller whose wrapper jar is not a published Gradle release now fails. `validate_wrapper: false` turns it off (KT-BUILD-003, AND-WRAPVAL-001).
- `android-release-apk.yml` runs `apksigner verify` on each APK of a build with a keystore and compares the certificate with the release key. Before, it only looked for a file named `app-release.apk` (AND-RELEASEAPK-001).

### Added

- `android-release-apk.yml` takes `apk_dir` and `dependencies_task`, for an application module other than `:app`. Both workflows take `pre_command`.
- The weekly security run opens an issue when the Java release of the `android-maestro` base is within 90 days of its end of life (AND-EOLBASE-001).
- The caller harness has cases for both workflows, with a changed wrapper jar that must fail.

### Fixed

- `android-release-apk.yml` added the signing properties to `gradle.properties` without checking its last line. In a file without a final newline, the last property and the keystore path became one line.

## [1.15.1] - 2026-12-23

### Changed

- README pins the 1.15.0 `android-maestro` index digest.

### Fixed

- The `maestro_image` default of `android-emulator.yml` is the 1.15.0 image. It pointed at a CI build from 2026-11-03 that was never released. A test keeps the default equal to the README pin (CI-062).

## [1.15.0] - 2026-12-23

### Changed

- README pins the 1.14.0 `android-maestro` index digest.

### Added

- Self-CI validates the committed fixture Gradle wrappers with `gradle/actions/wrapper-validation` (`min-wrapper-count: 2`): the `wrappers` job of `devops-ci.yml` on a pull request, and `android-fixture-wrappers.yml` on every push to `main`, which gives Scorecard Binary-Artifacts the run it reads. `fixtures/gradle-app` commits `distributionSha256Sum` (KT-BUILD-003, AND-CQL-001).

- Self-CI fuzzes the parsers that read scanner and build output: the SARIF severity gate, the Gradle dependency report parser and the CycloneDX license gate. The Atheris targets live in `scripts/fuzz`, and `.clusterfuzzlite/` builds them with the OSS-Fuzz Python builder pinned by digest. The `fuzz` job of `devops-ci.yml` runs `scripts/run-fuzzers.sh` on a pull request that changes `scripts/` or `.clusterfuzzlite/`. Dependabot refreshes the builder digest (APP-PARSE-001, CI-064).

### Fixed

- `fail-on-sarif-severity.py` no longer reads a `NaN` security-severity as low, which let an `error` result pass the gate. Infinite and boolean scores are ignored the same way, and the next severity source decides.
- `fail-on-sarif-severity.py` counts each result in the bucket that matches whether it blocks: a rule or result severity of `error` is counted as high (it was counted as medium while it blocked), and `note` and `info` count as low.
- `check-cyclonedx-licenses.py` checks nested components. Before, a denied license on a component inside another component passed the gate.
- Both gates exit 2 with an `invalid SARIF` or `invalid CycloneDX` message on input that is not UTF-8 JSON in the expected shape, instead of a Python traceback with exit 1.

### Security

- Every reusable workflow that checks out the androiddevops scripts now fails unless `scripts_ref` is the `uses:` pin, read from `job.workflow_sha`, and checks out that commit. Before, any 40-character SHA was accepted, so the scripts could come from another revision, such as a commit reachable only from a fork pull request. A caller that follows CI-034 passes unchanged. This also closes the CodeQL `actions/untrusted-checkout/medium` alerts on those checkouts (AND-CQL-001).

## [1.14.0] - 2026-12-23

### Changed

- `android-mobsf.yml` installs mobsfscan with `uv sync --frozen` from `scripts/uv.lock` (`astral-sh/setup-uv` pinned by SHA). The overrides moved from `scripts/mobsfscan-overrides.txt` to `[tool.uv] override-dependencies` in `scripts/pyproject.toml`. The `requirements-*.in` and `requirements-*.txt` locks are removed. Inputs are unchanged. A caller whose repository allows only selected actions must allow `astral-sh/setup-uv` (SC-DEP-008, CI-039).
- Dependabot updates `scripts/` under `package-ecosystem: uv`, which keeps the overrides and does not hit the `unexpected_external_code` failure of a pip entry with a registry (SC-DEP-005, AND-DEPPIP-001).

### Fixed

- `android-gradle-ci.yml` passes the validated quality task to the quality gate through a step output instead of `GITHUB_ENV`, which clears the CodeQL `actions/envvar-injection` alert (CI-037).
- README pins the 1.13.0 `android-maestro` index digest. It used to pin 1.8.0.

## [1.13.0] - 2026-12-23

### Added

- `android-gradle-ci.yml` takes the opt-in inputs `quality_mode` (`roborazzi-verify`, `compose-lint`, `api-check`), `quality_task`, `upload_reports`, `report_paths`, `report_artifact_name` and `timeout_minutes`. A step fails closed on an unknown mode or a missing task, `api-check` also diffs `**/api/*.api`, and a `record*` task is never run. Every default is off (CUI-TEST-001, CUI-LINT-001, KT-API-005, KT-API-006, CI-035, AND-UI-001).
- `android-jni-checks.yml`: the `host-sanitizers` job (ASan and UBSan, `ctest --no-tests=error`) and the `jvm-checkjni` job (`-Xcheck:jni`, fails on `WARNING in native method`) (JNI-BUILD-001, JNI-BUILD-002).
- `fixtures/android-app` (Kotlin 2.4.21, AGP 9.5.3, Gradle 9.9.3 with `distributionSha256Sum`, Roborazzi 1.81.0, compose-lint-checks 1.6.1, BCV 0.18.1) with a pass and a fail variant per mode, and `modes:` for `android-gradle-ci` plus an `android-jni-checks` pair in the caller harness.
- Every reusable `android-*.yml` workflow takes an optional `concurrency_suffix` input (default empty). `android-codeql.yml` also puts it in its SARIF category and artifact name (CI-058, AND-CONC-001).
- `fixtures/harness/cases.yml` and `fixtures/gradle-app` give the caller harness a pass and a fail call for `android-gradle-ci.yml` and the reason for the other workflows (AND-REQUIRED-001).
- `artifact-sweep.yml`, and a list-only registry sweep of `android-maestro` in `security.yml` (AND-IMGGUARD-001).
- A weekly blocking rescan of the newest released `android-maestro` image in `security.yml`.
- Self-CI jobs `suppressions`, `threshold-drift`, `codeql`, `image-guard` and the aggregate `required`. `scripts/requirements-test.txt` is a hash lock for pytest.
- Local CI runs the same gates as the called reusables. `scripts/check-image-gates.sh` runs the containerdevops 6.26.0 image gates (hadolint, base age, structure test, size, dive, dockle, Trivy, Grype). `scripts/check-lint-parity.sh` runs shellcheck 0.12.0, shfmt, actionlint and markdownlint-cli2 at the commondevops v6.31.0 pin and semgrep with `--error --config auto`. `check-ci-local.sh` calls both.

### Changed

- Self-CI pins commondevops v6.31.0, containerdevops 6.26.0, guardrails 1.23.0 and github-scaffold 1.23.0. The agent files, rules and the vendored `lint-doc-links.py` (methodologies 1.19.0) come from the infra archetype sync (AND-OPS-001, AND-LINKLINT-001).
- Reusable concurrency groups start with the workflow name and carry `github.workflow`, `github.ref` and `concurrency_suffix`, with no run id. Only a superseded pull request run is cancelled, and a release APK build never is.
- Reusable checkouts of this repository use `inputs.scripts_ref || github.sha`.
- Dependabot: the `pip` entry uses the `github-private` registry, so it can clone the private submodules, and every ecosystem has a security-updates group.
- `android-apk-sbom` takes `dependencies_task` so a caller whose application module is not `:app` can print that module's runtime classpath.
- `github/codeql-action` v4.39.5 and `gradle/actions/setup-gradle` v6.4.1 (supersedes Dependabot #78).
- The mobsfscan lock moves to wcmatch 13.0.1 (GHSA-5fhc-4v76-7q52), bracex 3.3 and semgrep 1.187.0. It holds mcp 1.30.0 and one consistent opentelemetry set, so semgrep imports again.

### Fixed

- `android-mobsf.yml` ran mobsfscan without semgrep on `PATH` and with an unimportable semgrep, so it passed with only its engine-free rules. It now puts the venv on `PATH`, runs `semgrep --version`, and fails on any engine error in the report (CI-035). The harness has a pass and a fail case for it.
- `scripts/emulator-run.sh` no longer pipes into `grep -q` under pipefail (SC2337 of shellcheck 0.12.0), and `scripts/run-maestro.sh` tests the Docker OS name with `case`.
- The `android-mobsf` fail case of the harness writes its weak-cipher Java file from `fixtures/harness/cases.yml`, so the secrets-sast semgrep job has nothing to report (CI-067).
- `android-maestro` image builds again. The `curl` pin moved to `8.5.0-2ubuntu10.17`, which Ubuntu noble still serves.
- `android-maestro-image.yml` scan is blocking and reads the Trivy ignore file. `publish` needs `build` and `scan`. A pull request run cancels the previous one and a release or dispatch run never does. Build, scan, and publish skip a fork or Dependabot pull request.

### Removed

- The SC-SIGN-001 deviation: the repository is public and the published image carries a keyless signature.
- The self-CI zizmor and pytest `pip install` steps without hashes (Scorecard PinnedDependencies). `ops-repo-ci` runs actionlint and zizmor.
- The `catthehacker` job image workaround. The ops-repo-ci default image has gzip.

### Security

- `android-maestro` ships Maestro CLI 2.14.0 (was 2.12.1). Trivy and Grype report no HIGH or CRITICAL finding, so all 26 ignores in `docker/android-maestro/.trivyignore.yaml` and `.grype.yaml` are gone. The image pins only `login` and `passwd` to the fixed Ubuntu versions, because the new base already has libc 2.39-0ubuntu8.13.
- The DOCKER-SEC-001 deviation is retired. No scanner ignore remains, and a new one needs a deviation and a date inside `vuln_ignore_max_days`.
- `android-maestro` base images move to the 2026-12-16 `eclipse-temurin` 25 digests, which pass the 30-day age gate. The Ubuntu fix pins are in `apt-upgrades.txt`, so dockle does not read a package name as a secret, and the upgrade, user setup, and setuid strip are one layer (dive efficiency 99.41%).
- `android-maestro-image.yml` pins containerdevops 6.26.0 and commondevops v6.31.0, and drops the deprecated `scripts_ref` from the release digest job.

## [1.12.2] - 2026-11-26

### Changed

- APK bill jobs and self-CI pin commondevops v6.12.0.

## [1.12.1] - 2026-11-24

### Fixed

- `android-release-apk.yml` and `android-apk-sbom.yml` check out `fetch-verified.sh` from commondevops v6.11.0 and set `COMMONDEVOPS_SCRIPTS` before `run-osv-sbom.sh`.

## [1.12.0] - 2026-11-24

### Added

- `android-jvm-fuzz.yml` runs a caller-selected Gradle test with `FUZZ_ITERATIONS` set. It is a schedule or dispatch job, not a pull-request gate.
- `android-emulator.yml` accepts `maestro_flows`. An empty value skips Maestro. A set value runs the digest-pinned `android-maestro` image after the caller script.

## [1.11.0] - 2026-11-24

### Changed

- Self-CI calls `ops-repo-ci` from commondevops v6.10.0. A `pins` job keeps the ruleset check name. A Friday schedule runs the same reusable with Scorecard.
- Maestro builds on the current Temurin 25 manifests. The mobsfscan lock keeps semgrep 1.186.0 and moves wcmatch to 12.0.4.
- Downloads retry. The security page links to the advisory form.

## [1.10.0] - 2026-11-24

### Fixed

- Reusable concurrency groups use the caller ref. A group that included `github.run_id` never cancelled a superseded run (CI-002).
- The Maestro publish passes `image_documentation` and `image_url`, and the digest job checks out commondevops v6.9.0 (DOCKER-DOC-001).
- Tool downloads retry a transport failure (CI-054).

### Changed

- Maestro image jobs pin containerdevops 6.8.0. Self-CI pins commondevops v6.9.0.
- Docs name tag 1.10.0 and the `runs_on`, `guardrail_checks`, and vcpkg inputs.

## [1.9.0] - 2026-11-23

### Added

- The reusable workflows set `concurrency` (CI-002).

### Changed

- `docs/guardrails` is 1.17.0 and `.github/scaffold` is 1.14.0.
- AND-VCPKG-001 is done. AND-002 is deferred because the remaining caller is finsilo.

## [1.8.0] - 2026-11-21

### Added

- `android-gradle-ci` takes `runs_on`. The default stays the GitHub-hosted `ubuntu-24.04` label. A caller passes a JSON array to select a self-hosted runner.
- `android-gradle-ci` installs `unzip` into the job home when the runner does not have it. The homelab job user is not root, and `sudo` cannot run.
- `android-gradle-ci` takes `enable_vcpkg`. When set, the job clones microsoft/vcpkg at `vcpkg_commit`, exports `VCPKG_ROOT`, and caches the binary directory by triplet, commit, and manifest. `registry_token` authenticates a private registry for that job only.

### Changed

- DevOps CI and the Maestro digest job pin commondevops `c775138` (6.1.1), including `scripts_ref`.
- The MobSF override uses semgrep 1.185.0.

## [1.7.0] - 2026-11-12

### Added

- Runtime-classpath bills are scanned with checksum-pinned grype and a CycloneDX license deny list.
- `android-gradle-ci` takes `guardrail_checks` for the Kotlin and Android scripts.
- `run-maestro.sh` pins the image digest and reaches the host adb server from Docker Desktop.

## [1.6.0] - 2026-11-07

### Added

- `android-maestro-image` appends the published image digest to the GitHub Release.

### Changed

- Callers pin commondevops 6.1.0 and containerdevops 6.5.0. Image publish passes `environment: release` only on a release event.
- setup-java is v6.2.0 and CodeQL is v4.39.3.
- android-maestro is Temurin 25. The fetch stage installs curl because that JRE image does not ship it.
- The mobsfscan override pins mcp 2.3.0. The lock installs and `import mcp` succeeds.
- SC-SIGN-001 stays. The image publish job sets `sign` when the repository is public. A GitHub Release still has no separate binary to sign.
- `templates/ci-android.yml` pins the 1.5.0 tag commit.

## [1.5.0] - 2026-11-07

### Added

- `.devcontainer/`, `templates/ci-android.yml`, and `scripts/run-maestro.sh`.
  The Maestro script fails when no device is attached (AND-DOC-001).
- Dependabot updates git submodules outside the grouped pull request.
  Non-LTS Temurin 22, 23, and 24 stay ignored (KT-BUILD-001).

### Changed

- `.gitmodules` keeps the path-named stanzas.
- Guardrails 1.15.0, github-scaffold 1.12.0, commondevops 6.0.1, and
  containerdevops 6.4.0. Scaffold verify receives `packs_token`.
- The Dependabot actionlint job installs zizmor in a virtualenv.
- `android-gradle-ci` no longer checks out an unused README.
- README links for heimdall point at NjordLabs. SECURITY.md links the
  advisories page. Trivy ignores expire on 2026-12-06 and Grype ignores
  carry that review date.
- AND-002-T1 is rejected. The finsilo adoption lives in that repo.

## [1.4.0] - 2026-11-03

### Added

- `android-maestro` image: Maestro CLI 2.12.1 on Temurin 21, user 1000.
  The zip sha256 is checked at build time. The image does not include the
  Android SDK. `--network host` reaches a Linux engine's adb server. Docker
  Desktop sets `ADB_SERVER_SOCKET` and the image relays `127.0.0.1:5037`,
  because Maestro does not read that variable itself. Published to GHCR from
  the release workflow. Docker Hub is not a target until this repo has
  registry secrets.
- Dependabot covers `docker/android-maestro`. Local CI builds the image and
  runs container-structure-test. High findings inside the pinned Maestro zip
  are listed in `.trivyignore.yaml` and `.grype.yaml` (DOCKER-SEC-001).

## [1.3.0] - 2026-11-03

### Added

- `android-gradle-ci` accepts `sdk_packages` and installs them with
  `sdkmanager` on the runner. Callers that need the NDK pass the package
  ids. This repo does not publish an Android SDK image.
- The same job accepts `cache_path` and `cache_key` for caller build
  outputs.

## [1.2.0] - 2026-11-02

### Changed

- `android-release-apk` fails when the keystore secrets are empty.
  `allow_unsigned: true` is the explicit unsigned build. Passwords are
  a temporary `gradle.properties` that the step restores, and the keystore
  file is removed when the step exits. Dotted `ORG_GRADLE_PROJECT_*` names
  never reach the Gradle JVM. A signed build must produce `app-release.apk`.
  The release job does not restore the Gradle cache.
- `android-emulator` enables KVM and runs the boot wait from
  `scripts/emulator-run.sh`, so the caller command is not inlined into the
  runner script. `boot_timeout_seconds` must be digits and `retry_count`
  must be `0` or `1`.
- The mobsfscan lock overrides semgrep, mcp, PyJWT, and opentelemetry-api
  onto patched releases. The install uses `--no-deps` because a resolver
  rejects those overrides. Dependabot covers `scripts/` as pip.
- `android-apk-sbom` and `android-mobsf` reject a `scripts_ref` that is not
  a full commit SHA. CodeQL uploads SARIF from a job that only writes
  security events.
- DevOps CI calls commondevops 5.8.0, runs shfmt, and lints every script.
  Dependabot pull requests run actionlint without the private lint image.

## [1.1.1] - 2026-11-02

### Fixed

- `android-release-apk` accepts an `environment` input and selects that
  GitHub Environment on the build job, so keystore secrets stored only
  there are available. An empty value leaves the job without an environment.

## [1.1.0] - 2026-11-01

### Added

- `android-release-apk` writes a CycloneDX bill of `releaseRuntimeClasspath`
  and uploads `app-release.cdx.json` beside the APK. `sbom: false` skips it.
  High and critical OSV findings fail the job.
- `android-emulator` disables animations, waits for `sys.boot_completed`, and
  retries the run once. `boot_timeout_seconds`, `pre_emulator_script`, and
  `retry_count` are inputs.

## [1.0.2] - 2026-10-31

### Fixed

- A caller that omits `checkout_token` no longer passes an empty token into
  `actions/checkout`, which rejects it. The job falls back to `github.token`.

## [1.0.1] - 2026-10-31

### Added

- `android-gradle-ci` accepts `pre_command`, `post_command`, and an optional
  `command_token` secret exported as `GUARDRAILS_READ_TOKEN`.

## [1.0.0] - 2026-10-31

### Added

- Reusable workflows for Gradle, CodeQL, MobSF, the APK bill, an emulator,
  and a release APK. Callers pin a commit SHA and pass it as `scripts_ref`.
