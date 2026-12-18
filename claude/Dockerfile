# --------------------------------------------------------------------------------
# The Claude image: Claude Code, ccusage, sbx-claude and the managed settings
# --------------------------------------------------------------------------------
# BASE_IMAGE keeps a default because it names the local base tag, not a version.
# Pins come from versions.env through build.sh; no other ARG has a default.
# --------------------------------------------------------------------------------
ARG BASE_IMAGE=sbx-base:local
FROM ${BASE_IMAGE}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# --------------------------------------------------------------------------------
# Claude Code: exact npm version, as root into /usr/local (no mount hides it)
# --------------------------------------------------------------------------------
# The build uses a throwaway npm cache: the image's is under the mount.
# Claude Code stays in /usr/local; only its link moves to the agents directory, off
# the PATH, so only sbx-claude starts it.
# TODO(10.1.5.1): the installer installs Claude Code and ccusage; until then npm is told its global prefix
# --------------------------------------------------------------------------------
USER root
ARG CLAUDE_CODE_VERSION
RUN : "${CLAUDE_CODE_VERSION:?CLAUDE_CODE_VERSION is not set; build with ./build.sh}" \
    && export NPM_CONFIG_CACHE=/tmp/npm-cache \
    && npm install -g --prefix=/usr/local --allow-scripts=@anthropic-ai/claude-code "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
    && rm -rf /tmp/npm-cache \
    && ln -s "$(readlink -f /usr/local/bin/claude)" "$SBX_AGENT_BIN_DIR/claude" \
    && rm /usr/local/bin/claude

# --------------------------------------------------------------------------------
# ccusage for usage reports (daily, monthly, session)
# --------------------------------------------------------------------------------
# The package ships its native binary without the execute bit, so root adds it;
# the glob fails the build if the binary is missing.
# --------------------------------------------------------------------------------
ARG CCUSAGE_VERSION
RUN : "${CCUSAGE_VERSION:?CCUSAGE_VERSION is not set; build with ./build.sh}" \
    && export NPM_CONFIG_CACHE=/tmp/npm-cache \
    && npm install -g --prefix=/usr/local "ccusage@${CCUSAGE_VERSION}" \
    && chmod 755 "$(npm root -g --prefix=/usr/local)"/ccusage/node_modules/@ccusage/*/bin/ccusage \
    && rm -rf /tmp/npm-cache

# --------------------------------------------------------------------------------
# Claude Code managed settings
# --------------------------------------------------------------------------------
# Managed settings let Claude edit the clone, deny its Edit tool on every path
# under state/claude/skills (not a security boundary) and pin the default
# terminal renderer.
# --------------------------------------------------------------------------------
COPY claude/managed-settings.json /etc/claude-code/managed-settings.json
RUN chmod 644 /etc/claude-code/managed-settings.json \
    && node -e 'JSON.parse(require("fs").readFileSync("/etc/claude-code/managed-settings.json", "utf8"))'

# --------------------------------------------------------------------------------
# The Claude part of our code, from the installer's code list
# --------------------------------------------------------------------------------
# The agent description, the init steps, the checks and sbx-claude, root-owned and
# read-only to the sandbox user. It also writes the versions line with the
# Claude fields in front.
# --------------------------------------------------------------------------------
RUN --mount=type=bind,source=base/install,target=/tmp/sbx-src/base/install \
    --mount=type=bind,source=sbx_core,target=/tmp/sbx-src/sbx_core \
    --mount=type=bind,source=claude,target=/tmp/sbx-src/claude \
    --mount=type=bind,source=versions.env,target=/tmp/sbx-src/versions.env \
    /usr/bin/python3 -I /tmp/sbx-src/base/install/sbx-install code --from /tmp/sbx-src --agent claude --prefix "$SBX_PREFIX" --state-dir "$SBX_STATE_DIR" --best-practices-dir "$SBX_BEST_PRACTICES_DIR" --versions /tmp/sbx-src/versions.env

USER sandbox

# --------------------------------------------------------------------------------
# Build-time smoke test: the installed versions must equal the pins
# --------------------------------------------------------------------------------
# The agent must not be on the PATH, so it runs by full path. Last RUN: the mount
# point must stay empty; a mount hides what the image holds.
# --------------------------------------------------------------------------------
RUN test "${SBX_ENV_LOADED:-}" = 1 \
    && test "$("$SBX_AGENT_BIN_DIR/claude" --version)" = "${CLAUDE_CODE_VERSION} (Claude Code)" \
    && ! command -v claude >/dev/null \
    && test "$(ccusage --version)" = "ccusage ${CCUSAGE_VERSION}" \
    && { test -z "$(ls -A /home/sandbox/workspace)" || { echo "Files under the mount point:"; find /home/sandbox/workspace; exit 1; }; }
