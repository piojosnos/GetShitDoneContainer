# check=skip=InvalidDefaultArgInFrom
# --------------------------------------------------------------------------------
# Shared base for every sbx agent image: Linux tools, toolchains and GSD
# --------------------------------------------------------------------------------
# Build with ./build.sh. No ARG has a default, so a bare build names the pin.
# sbx-install installs the apt packages and the pinned tools from versions.env.
# --------------------------------------------------------------------------------
ARG UBUNTU_IMAGE
FROM scratch AS cacert
FROM ${UBUNTU_IMAGE}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# --------------------------------------------------------------------------------
# The three roots of the layout
# --------------------------------------------------------------------------------
# Every other path and variable comes from sbx-env.sh, which sbx-install writes;
# nothing else is set as ENV. They come first: every COPY below puts its files under
# $SBX_PREFIX. hadolint forgets the SHELL line at an ENV, so it is repeated.
# --------------------------------------------------------------------------------
ENV SBX_PREFIX=/opt/sbx \
    SBX_STATE_DIR=/home/sandbox/workspace/state \
    SBX_BEST_PRACTICES_DIR=/home/sandbox/workspace/best-practices
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# --------------------------------------------------------------------------------
# Python and the certificate store for sbx-install
# --------------------------------------------------------------------------------
# The only apt line outside the installer. No ARG above it, so a pin bump keeps it.
# --------------------------------------------------------------------------------
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*

# --------------------------------------------------------------------------------
# sbx_core: the code every sbx program needs
# --------------------------------------------------------------------------------
# Root-owned and read-only to the sandbox user. sbx-install, the first program that
# runs, imports it; a syntax error in any file stops the build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/lib/sbx-core/sbx_core"
COPY --chmod=644 sbx_core/*.py ${SBX_PREFIX}/lib/sbx-core/sbx_core/
RUN PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX"/lib/sbx-core/sbx_core/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# sbx-install: the installer of the apt packages and the pinned tools
# --------------------------------------------------------------------------------
# Root-owned and read-only to the sandbox user. A syntax error in any file stops
# the build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/lib/sbx-install/sbx_install" "$SBX_PREFIX/bin"
COPY --chmod=755 base/install/sbx-install ${SBX_PREFIX}/lib/sbx-install/sbx-install
COPY --chmod=644 base/install/sbx_install/*.py base/install/sbx_install/apt-packages.json ${SBX_PREFIX}/lib/sbx-install/sbx_install/
RUN ln -s "$SBX_PREFIX/lib/sbx-install/sbx-install" "$SBX_PREFIX/bin/sbx-install" \
    && PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX/lib/sbx-install/sbx-install" "$SBX_PREFIX"/lib/sbx-install/sbx_install/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# OS packages: the installer's apt list
# --------------------------------------------------------------------------------
# The list is apt-packages.json, shared with a user install. versions.env is not in
# reach of this RUN, so a pin bump keeps it. The prefix bin directory is on the PATH
# only once sbx-env.sh exists, so the installer runs by its full path until then.
# --------------------------------------------------------------------------------
RUN "$SBX_PREFIX/bin/sbx-install" apt \
    && rm -rf /var/lib/apt/lists/*

# --------------------------------------------------------------------------------
# Optional extra root certificate: the system store, before any download
# --------------------------------------------------------------------------------
# build.sh mounts a directory of one-certificate .crt files as the cacert context
# when SBX_CA_CERT is set; without it the empty stage above is mounted and this
# step changes nothing.
# --------------------------------------------------------------------------------
RUN --mount=type=bind,from=cacert,target=/mnt \
    if compgen -G '/mnt/*.crt' >/dev/null; then \
      install -m 644 /mnt/*.crt /usr/local/share/ca-certificates/ \
      && update-ca-certificates \
      && mkdir -p "$SBX_PREFIX/etc" \
      && cat /mnt/*.crt > "$SBX_PREFIX/etc/extra-ca.pem" \
      && chmod 644 "$SBX_PREFIX/etc/extra-ca.pem"; \
    fi

# --------------------------------------------------------------------------------
# Optional extra root certificate: the fingerprints sbx-selfcheck expects
# --------------------------------------------------------------------------------
# build.sh computes them from the same file and passes them as a space separated
# list, apart from the mounted directory, so a lost certificate cannot take its
# expectation with it. Empty means no certificate was requested.
# --------------------------------------------------------------------------------
ARG EXTRA_CA_FINGERPRINTS
RUN if [ -n "$EXTRA_CA_FINGERPRINTS" ]; then \
      mkdir -p "$SBX_PREFIX/etc" \
      && printf '%s\n' "$EXTRA_CA_FINGERPRINTS" | tr ' ' '\n' > "$SBX_PREFIX/etc/extra-ca-fingerprints" \
      && chmod 644 "$SBX_PREFIX/etc/extra-ca-fingerprints"; \
    fi

# --------------------------------------------------------------------------------
# The pinned tools, from versions.env
# --------------------------------------------------------------------------------
# sbx-install checks every download against its sha256 pin and puts each tool in
# $SBX_PREFIX/tools/NAME with links in $SBX_PREFIX/bin. It also writes
# $SBX_PREFIX/etc/sbx-env.sh. Any change to versions.env downloads all of them again.
# The prefix bin directory is on the PATH only once sbx-env.sh exists.
# --------------------------------------------------------------------------------
RUN --mount=type=bind,source=versions.env,target=/tmp/versions.env \
    "$SBX_PREFIX/bin/sbx-install" tools --prefix "$SBX_PREFIX" --state-dir "$SBX_STATE_DIR" --best-practices-dir "$SBX_BEST_PRACTICES_DIR" --image --versions /tmp/versions.env

# --------------------------------------------------------------------------------
# Every bash loads sbx-env.sh
# --------------------------------------------------------------------------------
# Bash skips a missing BASH_ENV file silently, so the RUN after the ENV stops the
# build when the file did not load. Interactive shells read bash.bashrc instead; a
# shell started from a loaded one keeps its values, so the selfcheck probe keeps its
# own HISTFILE.
# --------------------------------------------------------------------------------
ENV BASH_ENV=${SBX_PREFIX}/etc/sbx-env.sh
RUN : "${SBX_ENV_LOADED:?${BASH_ENV} was not loaded; sbx-install writes it}" \
    && printf '%s\n' '[ "${SBX_ENV_LOADED:-}" = 1 ] || . "$SBX_PREFIX/etc/sbx-env.sh"' >> /etc/bash.bashrc

# --------------------------------------------------------------------------------
# gh at its old path, for git configs written before
# --------------------------------------------------------------------------------
# gh auth setup-git wrote /usr/local/bin/gh into each sandbox's persisted git config.
# --------------------------------------------------------------------------------
RUN ln -s "$SBX_PREFIX/bin/gh" /usr/local/bin/gh

# --------------------------------------------------------------------------------
# Optional extra root certificate: the tools that keep their own store
# --------------------------------------------------------------------------------
# Only when the step above found a certificate. Java: cacerts. npm: cafile.
# pip and uv: their own config files. Node programs: sbx-env.sh sets the variable
# when the certificate file exists.
# --------------------------------------------------------------------------------
RUN if [ -f "$SBX_PREFIX/etc/extra-ca.pem" ]; then \
      for certFile in /usr/local/share/ca-certificates/sbx-extra-ca-*.crt; do \
        keytool -importcert -noprompt -cacerts -storepass changeit -alias "$(basename "$certFile" .crt)" -file "$certFile" || exit 1; \
      done \
      && mkdir -p /usr/local/etc /etc/uv \
      && echo 'cafile=/etc/ssl/certs/ca-certificates.crt' >> /usr/local/etc/npmrc \
      && printf '[global]\ncert = /etc/ssl/certs/ca-certificates.crt\n' > /etc/pip.conf \
      && echo 'system-certs = true' > /etc/uv/uv.toml; \
    fi

# --------------------------------------------------------------------------------
# The sandbox user, replacing the ubuntu user at 1000:1000
# --------------------------------------------------------------------------------
# So files on the mounted directory keep predictable owners.
# --------------------------------------------------------------------------------
RUN (userdel -r ubuntu || true) \
    && useradd -m -u 1000 -s /bin/bash sandbox \
    && test "$(id -u sandbox):$(id -g sandbox)" = "1000:1000"

# --------------------------------------------------------------------------------
# git safe.directory for every directory
# --------------------------------------------------------------------------------
# In /etc/gitconfig (image, not mount): repos made on the host never hit "dubious ownership".
# --------------------------------------------------------------------------------
RUN git config --system safe.directory '*'

# --------------------------------------------------------------------------------
# GSD from @opengsd/gsd-core at the exact pin
# --------------------------------------------------------------------------------
# sbx-init syncs it into the agent config directory (its GSD step), so the
# image's GSD wins. Late in this file, so a GSD bump rebuilds only the layers
# below it.
# --------------------------------------------------------------------------------
ARG GSD_CORE_VERSION
RUN : "${GSD_CORE_VERSION:?GSD_CORE_VERSION is not set; build with ./build.sh}" \
    && export NPM_CONFIG_CACHE=/tmp/npm-cache \
    && npm install -g "@opengsd/gsd-core@${GSD_CORE_VERSION}" \
    && rm -rf /tmp/npm-cache

# --------------------------------------------------------------------------------
# Best-practices clone settings
# --------------------------------------------------------------------------------
# The clone settings (SBX_BEST_PRACTICES_DIR and BEST_PRACTICES_REPO_URL) come from
# sbx-env.sh; sbx-init links the clone.
# --------------------------------------------------------------------------------

# --------------------------------------------------------------------------------
# Shared helpers: sbx-gh-login, sbx-best-practices-clone and sbx-run-agent
# --------------------------------------------------------------------------------
# Copied as root into $SBX_PREFIX/bin, mode 755, so the sandbox user cannot
# change them. Same paths for every agent.
# --------------------------------------------------------------------------------
COPY --chmod=755 base/bin/ ${SBX_PREFIX}/bin/

# --------------------------------------------------------------------------------
# The tool versions line, printed by every interactive shell
# --------------------------------------------------------------------------------
# Written once here, so a shell never waits for java or mvn. The versions come from
# the tools sbx-install checked against their pins. The agent images add their own
# fields in front.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/etc" \
    && printf 'gsd %s | node %s | jdk %s | mvn %s | python %s\n' \
       "${GSD_CORE_VERSION}" \
       "$(node -v | sed 's/^v//')" \
       "$(java -version 2>&1 | sed -n '1s/.*"\(.*\)".*/\1/p')" \
       "$(mvn -v | sed -n '1s/^Apache Maven \([^ ]*\) .*/\1/p')" \
       "$(python3 --version | sed 's/^Python //')" \
       > "$SBX_PREFIX/etc/tool-versions" \
    && chmod 644 "$SBX_PREFIX/etc/tool-versions" \
    && grep -Eq '^gsd [0-9.]+ \| node [0-9.]+ \| jdk [0-9.]+ \| mvn [0-9.]+ \| python [0-9.]+$' "$SBX_PREFIX/etc/tool-versions" \
    && printf '%s\n' 'cat "$SBX_PREFIX/etc/tool-versions"' >> /etc/bash.bashrc

# --------------------------------------------------------------------------------
# sbx-selfcheck: the runner, its libraries and the shared checks
# --------------------------------------------------------------------------------
# Root-owned and read-only to the sandbox user. Each agent image adds its checks
# directory to $SBX_PREFIX/etc/selfcheck.d. A syntax error in any file stops the
# build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/lib/sbx-selfcheck/checks" "$SBX_PREFIX/etc/selfcheck.d"
COPY --chmod=755 base/selfcheck/sbx-selfcheck ${SBX_PREFIX}/lib/sbx-selfcheck/sbx-selfcheck
COPY --chmod=644 base/selfcheck/*.py ${SBX_PREFIX}/lib/sbx-selfcheck/
COPY --chmod=644 base/selfcheck/checks/*.py ${SBX_PREFIX}/lib/sbx-selfcheck/checks/
RUN ln -s "$SBX_PREFIX/lib/sbx-selfcheck/sbx-selfcheck" "$SBX_PREFIX/bin/sbx-selfcheck" \
    && PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX/lib/sbx-selfcheck/sbx-selfcheck" "$SBX_PREFIX"/lib/sbx-selfcheck/*.py "$SBX_PREFIX"/lib/sbx-selfcheck/checks/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# sbx-init: the runner, its libraries and the shared steps
# --------------------------------------------------------------------------------
# Root-owned and read-only to the sandbox user. Each agent image adds its steps
# directory to $SBX_PREFIX/etc/init.d, and the library its steps and checks share to
# $SBX_PREFIX/lib/sbx-agents, which both launchers put on their import path. A syntax
# error in any file stops the build here.
# --------------------------------------------------------------------------------
RUN mkdir -p "$SBX_PREFIX/lib/sbx-init/steps" "$SBX_PREFIX/lib/sbx-agents" "$SBX_PREFIX/etc/init.d" "$SBX_AGENT_BIN_DIR"
COPY --chmod=755 base/init/sbx-init ${SBX_PREFIX}/lib/sbx-init/sbx-init
COPY --chmod=644 base/init/*.py ${SBX_PREFIX}/lib/sbx-init/
COPY --chmod=644 base/init/steps/*.py ${SBX_PREFIX}/lib/sbx-init/steps/
RUN ln -s "$SBX_PREFIX/lib/sbx-init/sbx-init" "$SBX_PREFIX/bin/sbx-init" \
    && PYTHONPYCACHEPREFIX=/tmp/sbx-pycache python3 -m py_compile "$SBX_PREFIX/lib/sbx-init/sbx-init" "$SBX_PREFIX"/lib/sbx-init/*.py "$SBX_PREFIX"/lib/sbx-init/steps/*.py \
    && rm -rf /tmp/sbx-pycache

# --------------------------------------------------------------------------------
# Home directories: the empty mount target and ~/.local/state
# --------------------------------------------------------------------------------
# Build time, so no mount exists yet. ~/.m2 links into state/m2: Maven has no
# clean variable for its repository.
# --------------------------------------------------------------------------------
USER sandbox
RUN mkdir -p /home/sandbox/workspace /home/sandbox/.local/state \
    && ln -s "$SBX_STATE_DIR/m2" /home/sandbox/.m2

# --------------------------------------------------------------------------------
# Build-time smoke test: every tool runs for the sandbox user
# --------------------------------------------------------------------------------
# sbx-install compared each version with its pin as root. Last RUN: the mount point
# must stay empty; a mount hides what the image holds.
# --------------------------------------------------------------------------------
RUN test "${SBX_ENV_LOADED:-}" = 1 \
    && node -v >/dev/null \
    && test "$(gsd-tools runtime-identity --raw)" = "{\"packageName\":\"@opengsd/gsd-core\",\"version\":\"${GSD_CORE_VERSION}\"}" \
    && gh --version >/dev/null \
    && /usr/local/bin/gh --version >/dev/null \
    && java -version 2>&1 | grep -F "Temurin" >/dev/null \
    && mvn -v >/dev/null \
    && uv --version \
    && python3 --version \
    && shellcheck --version >/dev/null \
    && hadolint --version >/dev/null \
    && test "$(bash -lc 'command -v java')" = "$SBX_PREFIX/bin/java" \
    && { test -z "$(ls -A /home/sandbox/workspace)" || { echo "Files under the mount point:"; find /home/sandbox/workspace; exit 1; }; }

WORKDIR /home/sandbox/workspace
CMD ["bash"]
