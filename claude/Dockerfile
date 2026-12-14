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
# ~/.claude links to state/claude only for tools that ignore CLAUDE_CONFIG_DIR.
# Claude Code stays in /usr/local; only its link moves to the agents directory, off
# the PATH, so only sbx-claude starts it.
# --------------------------------------------------------------------------------
USER root
ARG CLAUDE_CODE_VERSION
RUN : "${CLAUDE_CODE_VERSION:?CLAUDE_CODE_VERSION is not set; build with ./build.sh}" \
    && export NPM_CONFIG_CACHE=/tmp/npm-cache \
    && npm install -g --allow-scripts=@anthropic-ai/claude-code "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \
    && rm -rf /tmp/npm-cache \
    && ln -s "$(readlink -f /usr/local/bin/claude)" "$SBX_AGENT_BIN_DIR/claude" \
    && rm /usr/local/bin/claude \
    && ln -s "$SBX_STATE_DIR/claude" /home/sandbox/.claude \
    && chown -h sandbox:sandbox /home/sandbox/.claude

# --------------------------------------------------------------------------------
# ccusage for usage reports (daily, monthly, session)
# --------------------------------------------------------------------------------
# The package ships its native binary without the execute bit, so root adds it;
# the glob fails the build if the binary is missing.
# --------------------------------------------------------------------------------
ARG CCUSAGE_VERSION
RUN : "${CCUSAGE_VERSION:?CCUSAGE_VERSION is not set; build with ./build.sh}" \
    && export NPM_CONFIG_CACHE=/tmp/npm-cache \
    && npm install -g "ccusage@${CCUSAGE_VERSION}" \
    && chmod 755 "$(npm root -g)"/ccusage/node_modules/@ccusage/*/bin/ccusage \
    && rm -rf /tmp/npm-cache

# --------------------------------------------------------------------------------
# The agent description sbx-init and sbx-selfcheck read
# --------------------------------------------------------------------------------
# The library the Claude steps and checks share goes to $SBX_PREFIX/lib/sbx-agents,
# which both launchers put on the import path. Neither loads it as a step or check.
# --------------------------------------------------------------------------------
COPY --chmod=644 claude/selfcheck/lib/*.py ${SBX_PREFIX}/lib/sbx-agents/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/lib/sbx-agents/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# sbx-init steps, sbx-claude and managed settings
# --------------------------------------------------------------------------------
# Managed settings let Claude edit the clone, deny its Edit tool on every path
# under state/claude/skills (not a security boundary) and pin the default
# terminal renderer. A syntax error in a step file stops the build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/etc/init.d/claude"
COPY --chmod=644 claude/init/*.py ${SBX_PREFIX}/etc/init.d/claude/
COPY --chmod=755 claude/bin/ ${SBX_PREFIX}/bin/
COPY claude/managed-settings.json /etc/claude-code/managed-settings.json
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/etc/init.d/claude/*.py \
    && rm -rf /tmp/sbx-pycache \
    && chmod 644 /etc/claude-code/managed-settings.json \
    && node -e 'JSON.parse(require("fs").readFileSync("/etc/claude-code/managed-settings.json", "utf8"))'

# --------------------------------------------------------------------------------
# The Claude checks for sbx-selfcheck
# --------------------------------------------------------------------------------
# The runner in the base image runs every file in each directory under
# $SBX_PREFIX/etc/selfcheck.d, here $SBX_PREFIX/etc/selfcheck.d/claude.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/etc/selfcheck.d/claude"
COPY --chmod=644 claude/selfcheck/*.py ${SBX_PREFIX}/etc/selfcheck.d/claude/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/etc/selfcheck.d/claude/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# The tool versions line: the Claude fields go in front of the base fields
# --------------------------------------------------------------------------------
# From the same pins the smoke test below checks, so the line cannot disagree.
# --------------------------------------------------------------------------------
RUN { printf 'claude %s | ccusage %s | ' "${CLAUDE_CODE_VERSION}" "${CCUSAGE_VERSION}"; cat "$SBX_PREFIX/etc/tool-versions"; } > /tmp/tool-versions \
    && mv /tmp/tool-versions "$SBX_PREFIX/etc/tool-versions" \
    && chmod 644 "$SBX_PREFIX/etc/tool-versions" \
    && grep -Eq '^claude [0-9.]+ \| ccusage [0-9.]+ \| gsd [0-9.]+ \| node [0-9.]+ \| jdk [0-9.]+ \| mvn [0-9.]+ \| python [0-9.]+$' "$SBX_PREFIX/etc/tool-versions"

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

# --------------------------------------------------------------------------------
# Pin record: a copy of versions.env
# --------------------------------------------------------------------------------
# Last, so a pin bump changes only this layer. sbx-selfcheck reads the pins.
# --------------------------------------------------------------------------------
COPY --chmod=644 versions.env ${SBX_PREFIX}/etc/versions.env
