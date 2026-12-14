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
# The agent description sbx-init and sbx-selfcheck read
# --------------------------------------------------------------------------------
# The library the Cursor steps and checks share goes to $SBX_PREFIX/lib/sbx-agents,
# which both launchers put on the import path. Neither loads it as a step or check.
# --------------------------------------------------------------------------------
COPY --chmod=644 cursor/selfcheck/lib/*.py ${SBX_PREFIX}/lib/sbx-agents/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/lib/sbx-agents/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# sbx-init steps and sbx-cursor
# --------------------------------------------------------------------------------
# Root-owned, so the sandbox user cannot change them. A syntax error in a step
# file stops the build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/etc/init.d/cursor"
COPY --chmod=644 cursor/init/*.py ${SBX_PREFIX}/etc/init.d/cursor/
COPY --chmod=755 cursor/bin/ ${SBX_PREFIX}/bin/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/etc/init.d/cursor/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# The Cursor checks for sbx-selfcheck
# --------------------------------------------------------------------------------
# The runner in the base image runs every file in each directory under
# $SBX_PREFIX/etc/selfcheck.d, here $SBX_PREFIX/etc/selfcheck.d/cursor.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/etc/selfcheck.d/cursor"
COPY --chmod=644 cursor/selfcheck/*.py ${SBX_PREFIX}/etc/selfcheck.d/cursor/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/etc/selfcheck.d/cursor/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# The tool versions line: the Cursor field goes in front of the base fields
# --------------------------------------------------------------------------------
# From the same pin the smoke test below checks, so the line cannot disagree.
# --------------------------------------------------------------------------------
RUN { printf 'cursor-agent %s | ' "${CURSOR_AGENT_VERSION}"; cat "$SBX_PREFIX/etc/tool-versions"; } > /tmp/tool-versions \
    && mv /tmp/tool-versions "$SBX_PREFIX/etc/tool-versions" \
    && chmod 644 "$SBX_PREFIX/etc/tool-versions" \
    && grep -Eq '^cursor-agent [0-9]{4}\.[0-9]{2}\.[0-9]{2}-[0-9a-f]+ \| gsd [0-9.]+ \| node [0-9.]+ \| jdk [0-9.]+ \| mvn [0-9.]+ \| python [0-9.]+$' "$SBX_PREFIX/etc/tool-versions"

USER sandbox

# --------------------------------------------------------------------------------
# Home links: the Cursor login and settings live in state/cursor
# --------------------------------------------------------------------------------
# The CLI keeps its login in ~/.config/cursor/auth.json and its settings,
# skills and chats under ~/.cursor. Both links point into one state directory, so
# both survive a recreate and an upgrade. Made as sandbox, so ~/.config is the
# sandbox user's.
# --------------------------------------------------------------------------------
RUN mkdir -p /home/sandbox/.config \
    && ln -s "$SBX_STATE_DIR/cursor" /home/sandbox/.cursor \
    && ln -s "$SBX_STATE_DIR/cursor" /home/sandbox/.config/cursor

# --------------------------------------------------------------------------------
# Build-time smoke test: the installed version must equal the pin
# --------------------------------------------------------------------------------
# cursor-agent --version writes cli-config.json, so it runs with a throwaway HOME
# and without CURSOR_CONFIG_DIR; otherwise it would write through the dangling
# ~/.cursor link into the mount point. The agent must not be on the PATH, so it
# runs by full path. Last RUN: the mount point must stay empty.
# --------------------------------------------------------------------------------
RUN test "${SBX_ENV_LOADED:-}" = 1 \
    && smokeHome="$(mktemp -d)" \
    && test "$(env -u CURSOR_CONFIG_DIR -u BASH_ENV HOME="$smokeHome" "$SBX_AGENT_BIN_DIR/cursor-agent" --version)" = "${CURSOR_AGENT_VERSION}" \
    && ! command -v cursor-agent >/dev/null \
    && rm -rf "$smokeHome" \
    && { test -z "$(ls -A /home/sandbox/workspace)" || { echo "Files under the mount point:"; find /home/sandbox/workspace; exit 1; }; }

# --------------------------------------------------------------------------------
# Pin record: a copy of versions.env
# --------------------------------------------------------------------------------
# Last, so a pin bump changes only this layer. sbx-selfcheck reads the pins.
# --------------------------------------------------------------------------------
COPY --chmod=644 versions.env ${SBX_PREFIX}/etc/versions.env
