# AI agent handoff — androiddevops

## Identity

| Field | Value |
| --- | --- |
| **Remote** | <https://github.com/pirlruc/androiddevops> (public). The owner can set the repo private. Do not change visibility from an agent session. |
| **Branch** | `main`. Published tip is **1.10.0** (`0e3d9e2c081a0d583b77b11e333f0fccb261e50c`). `android-maestro` publishes to GHCR. |
| **Role** | Reusable GitHub Actions for Android Gradle callers |

## Pins

| Component | Ref |
| --- | --- |
| guardrails | tag **1.23.0** → `dbf920f7bdf22f763221895a05be995aa1bb6bc5` |
| github-scaffold | tag **1.23.0** → `6147210a9d803e4d94833f325843cd50dc27fa9b`. `.github/scaffold-archetype` is `infra`. |
| methodologies | citations and `scripts/lint-doc-links.py` at **1.19.0** |
| commondevops | v6.31.0 `080d079a8e18be2ee4fb617e5204cc9a5368a6e1` |
| containerdevops | tag **6.26.0** → `3c61eb4aecb95e65638d79f125a109e4bfba20b9` |
| ci-lint (local Docker fallback and ops-repo-ci default) | `6.22.0` `sha256:2794301842c92ac6c63b75bdae7ca4f833f4cc4d20ca28b23664bf0414af38b3` |
| osv-scanner | `2.6.0` `sha256:ca69b3d3cd08f889a49dc0a383122f71cc528b83803671df5fd874d97485b108` |

## Delivery status

| Epic | Status |
| --- | --- |
| AND-001 reusable workflows | done on the 1.0.0 branch |
| AND-002 finsilo and heimdall adoption | deferred, still open. finsilo stays on its inline jobs. heimdall calls `android-gradle-ci.yml` at 1.3.0 (`a41e029`, merge `d11d939`) and passes `checkout_token`. |
| AND-003 fail closed and emulator boot | done on the 1.2.0 branch |
| AND-004 runner SDK packages | done on the 1.3.0 branch. No Android SDK image. |
| AND-005 Maestro image | done. 1.10.0 linux/amd64 `sha256:b11c589ebfcb9b518074d8b9d0974cd8e225562d24c8d046df009c5c51f174e0`. Doksi and Arbigent are not images here: Doksi is a paid cloud service, and Arbigent was skipped. |

## Private later

GitHub does not let a public repository call a reusable workflow stored in a
private repository. After this repo is private, [mat-aventuras](https://github.com/pirlruc/mat-aventuras)
and [finsilo](https://github.com/pirlruc/finsilo) stop at `uses:`.
[heimdall](https://github.com/NjordLabs/heimdall) is private and keeps working
if Actions access allows this repo and the caller passes `checkout_token`.
The fix for a public caller is to copy the workflow at its tag into that repo.

This repo's own CI reads commondevops the same way. commondevops is public
today and has the same limit once it is private. Pass
`COMMONDEVOPS_READ_TOKEN` when that happens. `github.token` is the fallback
while commondevops is public.

`docs/guardrail-deviations.yml` holds no active entry: SC-SIGN-001 is retired
(public repo, signed image) and DOCKER-SEC-001 is retired (Maestro 2.14.0 has no
high or critical findings, and the scanner ignore files are empty). CI-032 is
retired. The repo is public. REL-PUB-004 is retired: callers pass `environment`
and this repo has no publish token. Dependabot `registries:` in
`.github/dependabot.yml` is active.

Actions access on `ci-lint` and `ci-supply-chain` is granted for this repo.
`scripts/check-ci-docker.sh` pulls `ci-lint`. The self-CI uses the ops-repo-ci
default job image, which now has gzip (the catthehacker `act-24.04` workaround
is gone).

## Self-CI jobs (`devops-ci.yml`)

`pins` (token-free `check-submodule-pins.sh`), `ops` (ops-repo-ci with the
ignore-horizon, schedule-liveness, workflow-policy, workflow-jobs, nested-pin
and link checks, skipped for Dependabot), `suppressions`, `scaffold`,
`threshold-drift` (scripts/android and kotlin thresholds against the pinned
guardrails), `codeql` (python, actions), `image-guard` (`docker/`), `tests`
(hash-locked pytest from `scripts/requirements-test.txt`) and `required`
(`common-required-jobs`, needs every other job). The default-branch ruleset
still requires `pins` and `scaffold / verify`. Switching it to `required` is a
maintainer action. `check_rescan_parity` stays off: the checker only reads
builds that call `container-image-pipeline.yml`, and this repo builds with the
separate containerdevops jobs, so it would compare nothing and fail (CI-035).

`security.yml` (weekly) runs the commondevops orchestrator with a blocking
Trivy rescan and an advisory posture rescan of the newest released
`ghcr.io/pirlruc/android-maestro`, plus a list-only registry sweep
(containerdevops 6.26.0, `delete` stays false). `artifact-sweep.yml` is the
nightly commondevops sweep. A red first rescan is expected until an image built
from the 2.14.0 sources is released.

## Known pitfalls

- Dependabot clones submodules for every ecosystem, pip included, so a pip entry needs `registries: [github-private]`. The scaffold template comment that says otherwise is wrong (filed upstream). The pip runs still end in `unexpected_external_code` (AND-DEPPIP-001).
- A Roborazzi, lint or `apiCheck` fail case must come from `-Pfailcase` in the same Gradle call, or from `failcase=true` in `gradle.properties` when the quality step is a separate call. A `-P` on `gradle_tasks` does not reach it.
- `-Xcheck:jni` on HotSpot does not warn about 100 unreleased local references. It does warn about a JNI call made with an exception pending, which the `:jni` fail variant uses.

## Commands

```bash
bash scripts/check-ci-local.sh
```

The mobsfscan lock is `scripts/requirements-mobsfscan.txt`, compiled from
`scripts/requirements-mobsfscan.in` with `scripts/mobsfscan-overrides.txt`.
The command is the lock header. Do not hand-edit the lock.

android-mobsf fails closed when semgrep cannot load (CI-035): it puts the venv
on PATH, runs `semgrep --version`, and `scripts/check-mobsfscan-engine.py` fails
on any `errors` entry of the JSON report. Before this, mcp 2.x and a single
overridden opentelemetry package broke the semgrep import, and mobsfscan passed
with only its engine-free rules. The overrides now hold mcp 1.30.0 and one
consistent opentelemetry set (1.45.3, 0.66b3). Keep them consistent when you
move any of them, and run `semgrep --version` from the installed lock.

`scripts/requirements-test.txt` is the hash lock for pytest (regenerate with the
command in its header). Honour the 7-day Dependabot cooldown with
`--exclude-newer` when compiling.

`scripts/check-lint-parity.sh` (called by `check-ci-local.sh`) fetches the commondevops
v6.31.0 scripts into `~/.cache/androiddevops-lint-parity`, installs the pinned
shellcheck 0.12.0 there, and runs shellcheck, actionlint and semgrep (`--error
--config auto`, the hash lock of that pin) the way the docs, infra-lint and
secrets-sast jobs do. Keep its `CDO_SHA` equal to the pin in `devops-ci.yml`.
The host shellcheck can be older and miss rules such as SC2337. Do not keep a
file in the tree that semgrep reports on purpose: write it from the harness
`files:` instead, and do not add an ignore (CI-067).

Caller harness: `fixtures/harness/cases.yml` plus `fixtures/gradle-app` and
`fixtures/android-app`.
Run `caller_harness.py push` from commondevops v6.31.0 with
`--source pirlruc/androiddevops --root . --repository pirlruc/containerdevops`.
The second repository needs read access to this one.

`fixtures/android-app` is the AND-UI-001 test project: `:app` (AGP 9.5.3,
Compose, Roborazzi golden `app/src/test/snapshots/greeting.png`, compose-lint-checks),
`:sdk` (BCV dump `sdk/api/sdk.api`) and `:jni` (a host JVM test of `native/`).
`-Pfailcase`, or `failcase=true` in `gradle.properties`, selects the failing
variant. Build it with `ANDROID_HOME=~/Android/Sdk`, JDK 17 and a cmake on PATH
(the SDK has one in `cmake/<version>/bin`). Goldens are recorded locally with
`recordRoborazziDebug` and `apiDump`; the workflows never run a record task.
Versions: Kotlin 2.4.21, AGP 9.5.3, Gradle 9.9.3, compileSdk 36, Roborazzi 1.81.0,
compose-lint-checks 1.6.1 (the artifact is `compose-lint-checks`, not
`compose-lints`), BCV 0.18.1, Compose BOM 2026.05.00 (newer BOMs need compileSdk 37).
Bombadil v0.9.0 has no Android driver, so its trial is deferred (AND-UI-001).

The Maestro image is `docker/android-maestro` (Maestro CLI 2.14.0, Temurin 25
bases `eclipse-temurin` jdk `sha256:4b8048a4…` and jre `sha256:e1f57368…` from
2026-12-16). `apt-upgrades.txt` holds only the `login` and `passwd` shadow pins,
because the base already has libc 2.39-0ubuntu8.13. `.trivyignore.yaml` and
`.grype.yaml` are empty, the scan job is blocking, and a new ignore needs a
deviation and an expiry within `vuln_ignore_max_days` (30). Local CI builds
`android-maestro:local`, then `scripts/check-image-gates.sh` runs the
containerdevops 6.26.0 build gates (hadolint, base image age, structure test
1.19.3, size, dive, dockle, Trivy, Grype). The published digest from the 1.10.0
release (1.12.2 and later list theirs in the release notes):

| Image | Digest |
| --- | --- |
| android-maestro 1.10.0 linux/amd64 | `sha256:b11c589ebfcb9b518074d8b9d0974cd8e225562d24c8d046df009c5c51f174e0` |

*Last updated: 2026-11-24 — 1.12.1 is [published](https://github.com/pirlruc/androiddevops/releases/tag/1.12.1). The APK bill workflows check out fetch-verified.sh (AND-SBOM-001, epic #72, task #73, closed). 1.12.0 stays. Do not move it. AND-002 stays open and deferred.*
*Last updated: 2026-12-03 — MobSF and APK SBOM calls key concurrency off the run id. `github.workflow` is the caller, so two jobs in one workflow were cancelling each other. 1.12.2 stays published on `ba380335`. This concurrency change is not tagged yet.*
*Last updated: 2026-12-23 — branch feature-ops-catchup: guardrails and scaffold 1.23.0, commondevops v6.31.0, containerdevops 6.26.0, a required job, the caller harness, concurrency_suffix on every reusable workflow, and the wcmatch 13.0.1 lock.*
*Last updated: 2026-12-23 — branch feature-ui-sdk-checks: AND-UI-001-T1 done (quality modes, android-jni-checks.yml, fixtures/android-app). AND-REQUIRED-001 is done: the caller harness push from main deaba10 ended green (<https://github.com/pirlruc/containerdevops/actions/runs/51235507889>: gradle-ci pass success, fail failure on FixtureTest sumIsWrong, mobsf pass success, fail failure on weak_cipher). The new modes need another harness run before the release. AND-DEPPIP-001 is open.*
