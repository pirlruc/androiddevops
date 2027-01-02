# ClusterFuzzLite build of the script parsers (APP-PARSE-001). It is never
# published: scripts/run-fuzzers.sh builds it, compiles the Atheris targets of
# scripts/fuzz and fuzzes them. The builder is pinned by digest; Dependabot
# refreshes the digest (CI-030).
# The image of gcr.io/oss-fuzz-base, named by its Artifact Registry host.
# check-dependabot-from.py of github-scaffold 1.25.4 does not count the bare
# gcr.io among the hosts of the update service, although the service allows it.
FROM us-docker.pkg.dev/oss-fuzz-base/gcr.io/base-builder-python:ubuntu-24-04@sha256:01a73cbae6f5d707f3c9133234ae8000d627f8d9463083cd9dbd5685b61e1376
COPY scripts $SRC/androiddevops/scripts
COPY scripts/cflite-build.sh $SRC/build.sh
WORKDIR $SRC/androiddevops/scripts/fuzz
