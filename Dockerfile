# syntax=docker/dockerfile:1.27@sha256:4edf897a3ffa55b89f906fc8cc78afdb3f1834cc9c7083565e611a8a7d5fe99e
ARG VARIANT=slim

# ──────────────────────────────────────────────────────────────────────────────
# Stage 1: python-builder — compiles Python deps into a venv
# ──────────────────────────────────────────────────────────────────────────────
# Alpine 3.11 builder paired with Alpine 3.11 runtime — matching musl libc and
# CPython ABIs so the venv's symlinked interpreter resolves cleanly at runtime.
# regis requires python>=3.10 per pyproject.toml.
FROM python:3.14-alpine@sha256:9e9fde4d32eedce0b661d9ab91e826b62dddf28e928c230ec55f1866cac66b01 AS python-builder
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# uv binary from the official distroless image — builder stage only, never
# shipped in the runtime image.
COPY --from=ghcr.io/astral-sh/uv:0.11.7@sha256:240fb85ab0f263ef12f492d8476aa3a2e4e1e333f7d67fbdd923d00a506a516a /uv /usr/local/bin/uv

# build-base: gcc/musl-dev for any source-wheel fallback
# linux-headers, libffi-dev, openssl-dev: required by cffi/cryptography-style
# C extensions if PyPI has no musl wheel for the version we resolve.
# re2-dev, abseil-cpp-dev, py3-pybind11-dev, cmake: google-re2 (a cel-python
# dependency) publishes no musl wheel and builds from source here.
# hadolint ignore=DL3018
RUN apk add --no-cache build-base linux-headers libffi-dev openssl-dev \
    re2-dev abseil-cpp-dev py3-pybind11-dev cmake

# uv targets /opt/venv directly; UV_PYTHON pins the image's CPython so uv
# does not fetch a managed interpreter (the repo's .python-version pins 3.13
# for dev, but the image intentionally stays on the 3.11 runtime base).
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON=/usr/local/bin/python3
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /src
COPY pyproject.toml uv.lock ./
COPY regis/ regis/

# Core install only, pinned exactly to uv.lock — the same lock pip-audit
# scans in CI. --no-editable bakes the package into site-packages; --no-dev
# keeps the dev dependency group out of the runtime venv. The otel extra exports
# the traces when an OTLP endpoint is set (docs/usage/telemetry.md).
# The bytecode prune is defense-in-depth: uv doesn't compile .pyc by default,
# but a build-backend hook could still leave caches behind.
SHELL ["/bin/ash", "-o", "pipefail", "-c"]
RUN VERSION=$(awk -F'"' '/^version = / { print $2; exit }' pyproject.toml) && \
    SETUPTOOLS_SCM_PRETEND_VERSION="$VERSION" uv sync --locked --no-dev --extra otel --no-editable && \
    find /opt/venv -type d -name __pycache__ -prune -exec rm -rf {} + && \
    find /opt/venv -type f -name '*.pyc' -delete

# ──────────────────────────────────────────────────────────────────────────────
# Stage 2: tools-pins — reads the tool pins from regis's own manifest
# ──────────────────────────────────────────────────────────────────────────────
# regis/adapters/driven/tools/manifest.yaml holds the version, URL and sha256
# of every external binary, copied from mise.lock (local ADR 0022): the lazy
# fetcher reads it at runtime, this image reads it at build time. For the
# target architecture, the stage writes a curl config (one URL and output file
# per tool) and a SHA256SUMS file for the downloaded assets. A stage of its own,
# so that the download layer below is cached on the pins alone, not on the
# whole venv.
FROM python-builder AS tools-pins
ARG TARGETARCH
RUN python - <<'PY'
import os
from pathlib import Path

from regis.adapters.driven.tools.manifest import load_manifest

EXT = {"none": "", "tar.gz": ".tar.gz"}
arch = os.environ["TARGETARCH"]
curlrc, sums = [], []
for tool in load_manifest().values():
    if tool.name == "cosign":  # baked from the sigstore image in final-full
        continue
    # ponytail: the download stage extracts <name> from <name>.tar.gz; emit a
    # member list if a tool ever ships its binary under another name or in a zip.
    if tool.archive not in EXT or tool.member not in (None, tool.name):
        raise SystemExit(f"{tool.name}: archive {tool.archive!r}, member {tool.member!r} not handled here")
    curlrc += [f'url = "{tool.url(arch)}"', f'output = "{tool.name}{EXT[tool.archive]}"']
    sums.append(f"{tool.sha_for(arch)}  {tool.name}{EXT[tool.archive]}")
Path("/pins").mkdir()
Path("/pins/tools.curlrc").write_text("\n".join(curlrc) + "\n")
Path("/pins/SHA256SUMS").write_text("\n".join(sums) + "\n")
PY

# ──────────────────────────────────────────────────────────────────────────────
# Stage 3: tools-fetcher — downloads external analyzer binaries
# ──────────────────────────────────────────────────────────────────────────────
# Every asset is checked against the sha256 pinned in the manifest before it is
# extracted: a tampered or republished release fails the build.
FROM curlimages/curl:8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c AS tools-fetcher

USER root
WORKDIR /tools
COPY --from=tools-pins /pins/ ./
RUN curl -sSfL --parallel --config tools.curlrc && \
    sha256sum -c SHA256SUMS && \
    for f in *.tar.gz; do tar -xzf "$f" "${f%.tar.gz}" && rm "$f" || exit 1; done && \
    rm SHA256SUMS tools.curlrc && \
    chmod +x -- *

USER curl_user

# ──────────────────────────────────────────────────────────────────────────────
# Stage 4a: final-slim — minimal runtime with only regctl baked
# ──────────────────────────────────────────────────────────────────────────────
# Runtime base: python:3.11-alpine (round-3 task 14 — Alpine pivot).
# Alpine's ~50 MB base + musl libc beats both python:3.11-slim (~165 MB) and
# distroless (~80 MB but with libpython copy overhead) for this use case.
# PyYAML, MarkupSafe, and other C-extension deps have musl wheels on PyPI;
# the Anchore Go scanners are CGO-free and run cleanly on musl; hadolint
# (Haskell) needs Alpine's gcompat glibc shim in the full variant.
FROM python:3.14-alpine@sha256:9e9fde4d32eedce0b661d9ab91e826b62dddf28e928c230ec55f1866cac66b01 AS final-slim

LABEL org.opencontainers.image.title="regis" \
      org.opencontainers.image.description="Regis — Slim variant (scanners lazy-loaded at first use)." \
      org.opencontainers.image.url="https://github.com/SNCFdevelopers" \
      org.opencontainers.image.source="https://github.com/SNCFdevelopers/regis" \
      org.opencontainers.image.documentation="https://github.com/SNCFdevelopers/regis/tree/main/docs" \
      org.opencontainers.image.vendor="SNCFdevelopers" \
      org.opencontainers.image.authors="trivoallan" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:/usr/local/bin:$PATH" \
    PYTHONPATH=/opt/venv/lib/python3.11/site-packages \
    REGIS_VARIANT=slim \
    HOME=/home/regis

# ca-certificates for HTTPS to registries / GitHub releases (regis bootstrap
# tools / lazy ensure_tool fetcher uses urllib from stdlib, which honours
# /etc/ssl/certs). re2 and abseil-cpp: the shared libraries google-re2 links.
# hadolint ignore=DL3018
RUN apk add --no-cache ca-certificates re2 abseil-cpp

# Non-root user (uid 1001) — matches the previous image's runtime identity so
# bind-mounts and CI cache permissions don't break.
RUN addgroup -g 1001 regis && \
    adduser -D -u 1001 -G regis -h /home/regis regis

COPY --from=python-builder /opt/venv /opt/venv
COPY --from=tools-fetcher /tools/regctl /usr/local/bin/regctl

WORKDIR /home/regis
USER regis

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["regis", "list"]
ENTRYPOINT ["regis"]
CMD ["--help"]

# ──────────────────────────────────────────────────────────────────────────────
# Stage 4b: final-full — minimal runtime with all scanners baked
# ──────────────────────────────────────────────────────────────────────────────
FROM python:3.14-alpine@sha256:9e9fde4d32eedce0b661d9ab91e826b62dddf28e928c230ec55f1866cac66b01 AS final-full

LABEL org.opencontainers.image.title="regis" \
      org.opencontainers.image.description="Regis — Full variant (all scanners baked)." \
      org.opencontainers.image.url="https://github.com/SNCFdevelopers" \
      org.opencontainers.image.source="https://github.com/SNCFdevelopers/regis" \
      org.opencontainers.image.documentation="https://github.com/SNCFdevelopers/regis/tree/main/docs" \
      org.opencontainers.image.vendor="SNCFdevelopers" \
      org.opencontainers.image.authors="trivoallan" \
      org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:/usr/local/bin:$PATH" \
    PYTHONPATH=/opt/venv/lib/python3.11/site-packages \
    REGIS_VARIANT=full \
    HOME=/home/regis

# ca-certificates: HTTPS to registries.
# gcompat: glibc shim for Alpine — hadolint is a Haskell-compiled binary
# that depends on glibc's dynamic loader; gcompat provides the shim so it
# can run on musl. Adds ~500 KB but is required for hadolint to start.
# re2 and abseil-cpp: the shared libraries google-re2 links.
# hadolint ignore=DL3018
RUN apk add --no-cache ca-certificates gcompat re2 abseil-cpp

RUN addgroup -g 1001 regis && \
    adduser -D -u 1001 -G regis -h /home/regis regis

COPY --from=python-builder /opt/venv /opt/venv
COPY --from=tools-fetcher /tools/grype      /usr/local/bin/grype
COPY --from=tools-fetcher /tools/syft       /usr/local/bin/syft
COPY --from=tools-fetcher /tools/trufflehog /usr/local/bin/trufflehog
COPY --from=tools-fetcher /tools/hadolint   /usr/local/bin/hadolint
COPY --from=tools-fetcher /tools/dockle     /usr/local/bin/dockle
COPY --from=tools-fetcher /tools/regctl     /usr/local/bin/regctl
# cosign verifies image signatures (provenance analyzer); same version as knock.
COPY --from=ghcr.io/sigstore/cosign/cosign:v3.1.3@sha256:9e5c2f2edc34351160407ca3416c61855bdf9403c3c5936e0f0be7fc261611b8 /ko-app/cosign /usr/local/bin/cosign

WORKDIR /home/regis
USER regis

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["regis", "list"]
ENTRYPOINT ["regis"]
CMD ["--help"]

# ──────────────────────────────────────────────────────────────────────────────
# Final selector — picks final-slim or final-full based on VARIANT build-arg.
# DL3006 is suppressed: `final-${VARIANT}` resolves to a local
# build stage (final-slim or final-full above), not an external image, so the
# "pin the tag" advice does not apply.
# ──────────────────────────────────────────────────────────────────────────────
# hadolint ignore=DL3006
FROM final-${VARIANT} AS final
