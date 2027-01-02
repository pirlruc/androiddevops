# AI agent handoff — androiddevops

## Identity

| Field | Value |
| --- | --- |
| **Remote** | <https://github.com/pirlruc/androiddevops> (public). The owner can set the repo private. Do not change visibility from an agent session. |
| **Branch** | `main`. The newest release is **2.0.0** (PR #153, 2027-01-02), a major: callers grant `packages: read` to `android-emulator.yml`; read the commit with `git rev-list -n1 2.0.0`. `android-maestro` publishes to GHCR. |
| **Role** | Reusable GitHub Actions for Android Gradle callers |

## Pins

| Component | Ref |
| --- | --- |
| guardrails | tag **1.25.3** → `766ecdc1ba800c2e387363c84f0e68f74ece227e` |
| github-scaffold | tag **1.25.4** → `dc4d338a0062671ee3e21fb945ca6c7edddd2408`. `.github/scaffold-archetype` is `infra`. |
| methodologies | citations at **1.19.0**; `scripts/lint-doc-links.py` is the copy github-scaffold builds |
| commondevops | v6.36.1 `2773fc57e3d6676584008f00a633f1a1950cedda`. No copy of it is vendored: `pinned_script` runs its suppression checker |
| containerdevops | tag **6.28.0** → `46242787982d0d0ada255945672c7884c1480dfc` |
| ci-lint (local Docker fallback and ops-repo-ci default) | `6.36.0` `sha256:d6d41226bf672c4aedc7409378375d4e48d2de0f7d67daccd8a94b295753e7f4` |
| ruff (local CI; CI takes it from ci-lint) | `0.17.8` |
| osv-scanner | `2.6.0` `sha256:ca69b3d3cd08f889a49dc0a383122f71cc528b83803671df5fd874d97485b108` |

## Delivery status

| Epic | Status |
| --- | --- |
| AND-001 reusable workflows | done on the 1.0.0 branch |
| AND-002 finsilo and heimdall adoption | deferred, still open. finsilo stays on its inline jobs. heimdall calls `android-gradle-ci.yml` at 1.3.0 (`a41e029`, merge `d11d939`) and passes `checkout_token`. |
| AND-003 fail closed and emulator boot | done on the 1.2.0 branch |
| AND-004 runner SDK packages | done on the 1.3.0 branch. No Android SDK image. |
| AND-005 Maestro image | done. 1.10.0 linux/amd64 `sha256:b11c589ebfcb9b518074d8b9d0974cd8e225562d24c8d046df009c5c51f174e0`. Doksi and Arbigent are not images here: Doksi is a paid cloud service, and Arbigent was skipped. |
| AND-WRAPVAL-001 caller wrapper validation | done. Both workflows validate the wrapper before the first Gradle call; `validate_wrapper: false` turns it off. |
| AND-RELEASEAPK-001 release signing | done. `scripts/assemble-release.sh` signs and `scripts/verify-release-apk.sh` compares the certificate of each APK with the release key. |
| AND-AUDIT22-001 audit fixes | open: Maven scan on pull requests, Maestro image pipeline, mobsfscan StrandHogg, profile thresholds |
| AND-PIN-002 commondevops v6.36.1 | done in 2.0.0: T1 pins, T2 scan upload, T3 the first upload on main (run 53298961386), T4 containerdevops 6.28.0 |
| AND-NJORD-001 other owner | done on the branch: Apache-2.0 with `NOTICE` (T1), `runs_on` (T2); T3 rejected |
| AND-EMUREPORT-001 | T1 done; open until swangle is measured on a hosted runner |
| AND-PARSEFUZZ-001 parser fuzzing | done. Atheris targets in `scripts/fuzz`, built from `.clusterfuzzlite/`, run by `scripts/run-fuzzers.sh` (devops-ci `fuzz` job, local CI). |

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

`docs/guardrail-deviations.yml` holds no entry. CI-067 is retired: each
reusable workflow declares `workflow_dispatch` (CI-034), so CodeQL 2.27.7 reports
no untrusted checkout (AND-SELFCALL-001). Keep the declaration in a new reusable
workflow; `scripts/tests/test_workflows.py` checks it.
SC-SIGN-001 is retired (public repo, signed image) and DOCKER-SEC-001 is retired
(Maestro 2.14.0 has no high or critical findings, and the scanner ignore files
are empty). CI-032 is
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
(`uv lock --check`, then pytest from the `test` group of `scripts/uv.lock`),
`upload-scans` (not on a pull request) and `required`
(`common-required-jobs`, needs every other job). `ops` also runs the Dependabot
policy check and takes `scaffold_token` (the `GUARDRAILS_READ_TOKEN` secret). The default-branch ruleset
still requires `pins` and `scaffold / verify`. Switching it to `required` is a
maintainer action. `check_rescan_parity` stays off: the checker only reads
builds that call `container-image-pipeline.yml`, and this repo builds with the
separate containerdevops jobs, so it would compare nothing and fail (CI-035).

`upload-scans` (CI-071) is in `devops-ci.yml` (default pattern
`common-*-results*`) and in `security.yml` (also the two `published-*`
rescans). `scripts/tests/test_scan_upload.py` fails when a pattern takes an
artifact of a caller build, which in the harness is a fixture app with planted
faults. Name a new rescan in the pattern of `security.yml`.

`security.yml` (weekly) runs the commondevops orchestrator with a blocking
Trivy rescan and an advisory posture rescan of the newest released
`ghcr.io/pirlruc/android-maestro`, plus a list-only registry sweep
(containerdevops 6.28.0, `delete` stays false). `artifact-sweep.yml` is the
nightly commondevops sweep. A red first rescan is expected until an image built
from the 2.14.0 sources is released.

## Known pitfalls

- dive and the scanners read `DOCKER_HOST`, not the docker context. `check-image-gates.sh` sets it from the current context, so `DOCKER_CONTEXT=default` builds and scans on one daemon.
- apksigner 37 prints `V2 Signer: certificate SHA-256 digest:`, and 36 prints `Signer #1 certificate ...`. `verify-release-apk.sh` reads both.
- `check-dependabot-from.py` of scaffold 1.25.4 rejects the bare `gcr.io` host, which the update service allows. `.clusterfuzzlite/Dockerfile` names the same image by `us-docker.pkg.dev/oss-fuzz-base/gcr.io/` until the scaffold is fixed.
- `scripts/lint-doc-links.py` is built by github-scaffold 1.25.4 and the repository does not edit it. ruff 0.17 reports PIE810 in it. `ruff.toml` ignores that rule on that file only, under the CI-067 deviation (review 2027-01-16, AND-SCAFFOLDLINT-001). Remove both with the scaffold bump that carries GS-MANAGED-001-T1 (AND-SCAFFOLDLINT-001-T2); if it has not landed by the review date, renew or drop the entry.
- The image digest of Dependabot pull request #152 was one day old on 2027-01-02. Take it from 2027-01-08 (SC-DEP-006).
- A POM with no licence, also through its parents, fails the licence gate. Gradle downloads parent POMs during `dependencies`, checked on 144 components of the fixture plus common libraries.
- Dependabot clones submodules for every ecosystem, so each entry needs `registries: [github-private]`. A registry turns off external code, and the pip updater then rejects any requirements file (`unexpected_external_code`). That is why `scripts/` is a uv project with `override-dependencies` (AND-DEPPIP-001, done).
- Parser fuzzing does not use the `google/clusterfuzzlite` actions: they pull `clusterfuzzlite-*:v1` by a moving tag. `scripts/run-fuzzers.sh` builds `.clusterfuzzlite/Dockerfile` (digest-pinned builder, about 3 GB) and runs `compile` and the targets in one container. Scorecard Fuzzing only needs `.clusterfuzzlite/Dockerfile`; it does not detect Atheris or Hypothesis by themselves. A new target needs an entry in `scripts/cflite-build.sh`, seeds in `scripts/fuzz/corpus/<target>/`, a `.dict`, and the target name in `scripts/tests/test_parser_fuzz_targets.py`. The script a target loads is PyInstaller data, so its imports are listed as `--hidden-import` there.
- After each release, the post-release PR moves the README image pin and the `maestro_image` default of `android-emulator.yml` to the new index digest together (CI-062). `scripts/tests/test_maestro_pins.py` fails when they differ. The default can only name an image that is already published, so a release ships the previous release's image as its default.
- Do not add a CODEOWNERS file while ruleset `default-branch` requires code owner review with no bypass actor: every pull request the sole maintainer opens would then wait for an approval nobody else can give.
- A Roborazzi, lint or `apiCheck` fail case must come from `-Pfailcase` in the same Gradle call, or from `failcase=true` in `gradle.properties` when the quality step is a separate call. A `-P` on `gradle_tasks` does not reach it.
- `-Xcheck:jni` on HotSpot does not warn about 100 unreleased local references. It does warn about a JNI call made with an exception pending, which the `:jni` fail variant uses.

## Commands

```bash
bash scripts/check-ci-local.sh
```

The script tools are one uv project: `scripts/pyproject.toml` (dependency
groups `mobsfscan` and `test`, overrides in `[tool.uv] override-dependencies`)
and its hash lock `scripts/uv.lock`. After a change to the pyproject run
`uv lock --project scripts`; `uv lock --check` in the tests job and in
`check-ci-local.sh` fails a stale lock (SC-DEP-007). Do not hand-edit the lock.
Dependabot updates it under `package-ecosystem: uv`. A `pip` entry cannot work
here: the submodule clone needs the `github-private` registry, a registry turns
off external code, and the pip parser then fails every run with
`unexpected_external_code`. pip-compile also drops the overrides.

android-mobsf fails closed when semgrep cannot load (CI-035): it puts the venv
on PATH, runs `semgrep --version`, and `scripts/check-mobsfscan-engine.py` fails
on any `errors` entry of the JSON report. Before this, mcp 2.x and a single
overridden opentelemetry package broke the semgrep import, and mobsfscan passed
with only its engine-free rules. The overrides now hold mcp 1.30.0 and one
consistent opentelemetry set (1.45.3, 0.66b3). Keep them consistent when you
move any of them, and run `semgrep --version` from the installed lock.

When you re-lock by hand, honour the 7-day Dependabot cooldown with
`uv lock --upgrade --exclude-newer <date>`.

Fixture wrappers (KT-BUILD-003): `devops-ci.yml` job `wrappers` validates them on
a pull request, and `all-fixture-wrappers.yml` on every push to `main`. Keep
that file's name sorting before every `android-*.yml` (a test checks it): Scorecard
Binary-Artifacts reads only the first workflow file that uses
`gradle/actions/wrapper-validation` and needs its successful run on the newest
`main` commit. Scorecard starts on the same push, so the `wrapper-run` job makes
`ops` wait for that run; without it alerts 40 and 47 open and close at random.
Do not call it from `devops-ci.yml`: zizmor 1.32 flags a local
`./` call (self-repository), and actionlint 1.7.12 rejects `$/`.

`scripts/check-lint-parity.sh` (called by `check-ci-local.sh`) fetches the commondevops
v6.36.1 scripts into `~/.cache/androiddevops-lint-parity`, installs the pinned
shellcheck 0.12.0 there, and runs shellcheck, actionlint and semgrep (`--error
--config auto`, the hash lock of that pin) the way the docs, infra-lint and
secrets-sast jobs do. Keep its `CDO_SHA` equal to the pin in `devops-ci.yml`.
The host shellcheck can be older and miss rules such as SC2337. Do not keep a
file in the tree that semgrep reports on purpose: write it from the harness
`files:` instead, and do not add an ignore (CI-067).

Caller harness: `fixtures/harness/cases.yml` plus `fixtures/gradle-app` and
`fixtures/android-app`.
Run `caller_harness.py push` from commondevops v6.36.1 with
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
containerdevops 6.28.0 build gates (hadolint, base image age, structure test
1.19.3, size, dive, dockle, Trivy, Grype). The newest published digests (every release
lists its own in the release notes):

| Image | Index | linux/amd64 |
| --- | --- | --- |
| android-maestro 2.0.0 | `sha256:f9069b6d89d9562337bb3b214905eb24f1e4782dab61e0a3db7854b6b0553dc6` | `sha256:dc5e063a9d99cfb5c5f4215c5b994e136e5d6b55ff5f03ccdd8fbde24e0ac568` |

The 2.0.0 index carries a keyless signature and an SLSA provenance
attestation from containerdevops `container-publish.yml` for `refs/tags/2.0.0`
(`045b934`). `scripts/verify-image-signature.sh` of containerdevops 6.28.0
verifies both; `cosign verify` with `--certificate-github-workflow-repository
pirlruc/androiddevops` passed for the index and the amd64 manifest on 2027-01-02. The package is private, so pass `REGISTRY_TOKEN` with
`read:packages`.

## Next work

- After the scaffold release with GS-MANAGED-001-T1: bump the scaffold and remove the PIE810 ignore (AND-SCAFFOLDLINT-001-T2, review 2027-01-16).
- Owner: set `DEFECTDOJO_URL` and the `CF_ACCESS_*` secrets, then check one `upload-scans` run (AND-PIN-002-T3).
- From 2027-01-08: take Dependabot #152 (SC-DEP-006).

*Last updated: 2027-01-02 (release 2.0.0: audit wave 22, the v6.36.1 pins, the Apache-2.0 licence; README and the android-emulator maestro_image default pin the 2.0.0 image; the owner rewrite waits on the local branch feature-njordlabs-move, AND-NJORD-001-T4).*
