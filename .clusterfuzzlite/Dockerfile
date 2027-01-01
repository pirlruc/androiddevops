# ClusterFuzzLite build of the script parsers (APP-PARSE-001). It is never
# published: scripts/run-fuzzers.sh builds it, compiles the Atheris targets of
# scripts/fuzz and fuzzes them. The builder is pinned by digest; Dependabot
# refreshes the digest (CI-030).
FROM gcr.io/oss-fuzz-base/base-builder-python:ubuntu-24-04@sha256:305dcef4d002898941a92580ab0014cacecf6a6ea368abc9a9707cbf979e1c9d
COPY scripts $SRC/androiddevops/scripts
COPY scripts/cflite-build.sh $SRC/build.sh
WORKDIR $SRC/androiddevops/scripts/fuzz
