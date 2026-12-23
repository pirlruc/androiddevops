# syntax=docker/dockerfile:1
# Maestro CLI for device flows. No HEALTHCHECK: this image is a CLI, not a service.
# kics-scan disable=b03a748a-542d-44f4-bb86-9199ab4fd2d5
# Base tag in a comment for DOCKER-BUILD-003: eclipse-temurin:25-jre-noble
# Relay compiler tag: eclipse-temurin:25-jdk-noble

FROM eclipse-temurin:25-jdk-noble@sha256:4b8048a40721206a8880e8cd3a6a699fb3d94be4afb5c8ff587bbd8b303149a1 AS relay

COPY AdbRelay.java /src/AdbRelay.java
RUN javac -d /out /src/AdbRelay.java

USER 1000:1000

FROM eclipse-temurin:25-jre-noble@sha256:e1f573688f5faf6da5726c0edc3a52bfd8b160f512532ba3aa5a37a79d5c9ffb AS fetch

COPY maestro.sha256 /tmp/maestro.sha256
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
         curl=8.5.0-2ubuntu10.17 \
         unzip=6.0-28ubuntu4.1 \
    && curl -fsSL --retry 5 --retry-delay 2 -o /tmp/maestro.zip \
        https://github.com/mobile-dev-inc/maestro/releases/download/cli-2.14.0/maestro.zip \
    && sha256sum -c /tmp/maestro.sha256 \
    && unzip -q /tmp/maestro.zip -d /opt \
    && rm -rf /var/lib/apt/lists/* /tmp/maestro.zip /tmp/maestro.sha256

USER 1000:1000

FROM eclipse-temurin:25-jre-noble@sha256:e1f573688f5faf6da5726c0edc3a52bfd8b160f512532ba3aa5a37a79d5c9ffb

LABEL org.opencontainers.image.title="android-maestro" \
      org.opencontainers.image.description="Maestro CLI 2.14.0 on Temurin 25. Non-root 1000:1000. Uses a host adb server." \
      org.opencontainers.image.source="https://github.com/pirlruc/androiddevops" \
      org.opencontainers.image.vendor="pirlruc" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PATH="/opt/maestro/bin:${PATH}" \
    HOME=/home/ci \
    MAESTRO_CLI_NO_ANALYTICS=1 \
    MAESTRO_CLI_ANALYSIS_NOTIFICATION_DISABLED=true

# DOCKER-SEC-001: the base digest lags one Ubuntu security fix (shadow).
# apt-upgrades.txt lists the exact fixed versions, one name=version per line.
# They are in a file and not on this command line because dockle CIS-DI-0010
# reads a package name such as "passwd" in the image history as a secret
# key. Drop a line once the base digest carries that version or newer. The
# upgrade, the user setup, and the setuid strip are one layer, because the
# shadow upgrade restores the setuid bits and a later layer would copy files.
COPY apt-upgrades.txt /tmp/apt-upgrades.txt
RUN apt-get update \
    && xargs -a /tmp/apt-upgrades.txt apt-get install -y --no-install-recommends --only-upgrade \
    && rm -rf /var/lib/apt/lists/* /tmp/apt-upgrades.txt \
    && if ! id -u 1000 >/dev/null 2>&1; then \
      printf 'ci:x:1000:1000::/home/ci:/bin/sh\n' >> /etc/passwd; \
      printf 'ci:x:1000:\n' >> /etc/group; \
    fi \
    && mkdir -p /home/ci /workspace /opt/adb-relay \
    && chown -R 1000:1000 /home/ci /workspace /opt/adb-relay \
    && find / -xdev -type f \( -perm -4000 -o -perm -2000 \) -exec chmod a-s {} +

COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

COPY --from=fetch --chown=1000:1000 /opt/maestro /opt/maestro
COPY --from=relay --chown=1000:1000 /out/AdbRelay.class /opt/adb-relay/AdbRelay.class

WORKDIR /workspace
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["maestro", "--version"]
