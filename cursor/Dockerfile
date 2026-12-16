# --------------------------------------------------------------------------------
# The Cursor image: the Cursor CLI (cursor-agent) and sbx-cursor on sbx-base
# --------------------------------------------------------------------------------
# BASE_IMAGE keeps a default because it names the local base tag, not a version.
# Pins come from versions.env through build.sh; no other ARG has a default.
# --------------------------------------------------------------------------------
ARG BASE_IMAGE=sbx-base:local
FROM ${BASE_IMAGE}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# --------------------------------------------------------------------------------
# Cursor CLI: the vendor's versioned package, checked, as root into /usr/local
# --------------------------------------------------------------------------------
# Downloaded at the pinned version and checked against the vendor's .sha256
# before it is unpacked. /tmp is the work directory: the base image ends in the
# mount point. The CLI directory is not writable by the agent process. Its link
# goes to the agents directory, off the PATH, so only sbx-cursor starts it.
# --------------------------------------------------------------------------------
USER root
ARG CURSOR_AGENT_VERSION
WORKDIR /tmp
RUN : "${CURSOR_AGENT_VERSION:?CURSOR_AGENT_VERSION is not set; build with ./build.sh}" \
    && arch="$(dpkg --print-architecture)" \
    && case "$arch" in amd64) cursorArch=x64 ;; arm64) cursorArch=arm64 ;; *) echo "unsupported arch: $arch" >&2; exit 1 ;; esac \
    && cursorUrl="https://downloads.cursor.com/lab/${CURSOR_AGENT_VERSION}/linux/${cursorArch}/agent-cli-package.tar.gz" \
    && curl -fsSLO "${cursorUrl}" \
    && curl -fsSLO "${cursorUrl}.sha256" \
    && sha256sum -c agent-cli-package.tar.gz.sha256 \
    && mkdir -p /usr/local/lib/cursor-agent \
    && tar -xzf agent-cli-package.tar.gz -C /usr/local/lib/cursor-agent --strip-components=1 --no-same-owner \
    && chmod -R go-w /usr/local/lib/cursor-agent \
    && rm agent-cli-package.tar.gz agent-cli-package.tar.gz.sha256 \
    && ln -s /usr/local/lib/cursor-agent/cursor-agent "$SBX_AGENT_BIN_DIR/cursor-agent"
WORKDIR /home/sandbox/workspace

# --------------------------------------------------------------------------------
# The Cursor part of our code, from the installer's code list
# --------------------------------------------------------------------------------
# The agent description, the init steps, the checks and sbx-cursor, root-owned and
# read-only to the sandbox user. It also writes the versions line with the
# Cursor field in front.
# --------------------------------------------------------------------------------
RUN --mount=type=bind,source=base/install,target=/tmp/sbx-src/base/install \
    --mount=type=bind,source=sbx_core,target=/tmp/sbx-src/sbx_core \
    --mount=type=bind,source=cursor,target=/tmp/sbx-src/cursor \
    --mount=type=bind,source=versions.env,target=/tmp/sbx-src/versions.env \
    /usr/bin/python3 -I /tmp/sbx-src/base/install/sbx-install code --from /tmp/sbx-src --agent cursor --prefix "$SBX_PREFIX" --state-dir "$SBX_STATE_DIR" --best-practices-dir "$SBX_BEST_PRACTICES_DIR" --versions /tmp/sbx-src/versions.env

USER sandbox

# --------------------------------------------------------------------------------
# Build-time smoke test: the installed version must equal the pin
# --------------------------------------------------------------------------------
# cursor-agent --version writes cli-config.json, so it runs with a throwaway HOME
# and without CURSOR_CONFIG_DIR; otherwise it would leave a file in the image's
# home. The agent must not be on the PATH, so it runs by full path. Last RUN: the
# mount point must stay empty.
# --------------------------------------------------------------------------------
RUN test "${SBX_ENV_LOADED:-}" = 1 \
    && smokeHome="$(mktemp -d)" \
    && test "$(env -u CURSOR_CONFIG_DIR -u BASH_ENV HOME="$smokeHome" "$SBX_AGENT_BIN_DIR/cursor-agent" --version)" = "${CURSOR_AGENT_VERSION}" \
    && ! command -v cursor-agent >/dev/null \
    && rm -rf "$smokeHome" \
    && { test -z "$(ls -A /home/sandbox/workspace)" || { echo "Files under the mount point:"; find /home/sandbox/workspace; exit 1; }; }
