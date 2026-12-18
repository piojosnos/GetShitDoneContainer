## Vocabulary

Code, tests and docs use the terms in [`GLOSSARY.md`](../GLOSSARY.md) at the repo root; follow it when you name or describe anything.

<!-- GSD:project-start source:PROJECT.md -->

## Project

**GSD Agent Sandbox Containers**

A Docker-based sandbox for running AI coding agents (Claude Code and Cursor today, others later) plus GSD on a macOS laptop without installing those agents on the host. Each project gets its own container that can only see one bind-mounted host directory, so the agent can't touch the rest of the laptop. The code stays a regular directory on the host, so any host IDE can open it directly. Small `sbx-*` commands (`sbx-add`, `sbx-start`, `sbx-shell`, `sbx-stop`, `sbx-upgrade`, ...) drive the sandbox lifecycle, and `sbx-selfcheck` inside the image says whether a sandbox is set up right.

**Core Value:** **Rebuilding the image must reliably deliver new or updated tools into a project sandbox without losing the agent's login, settings, or history, and without the host mount hiding anything the image provides.**

### Constraints

- **Security**: Agents never run on the host, and each container sees only its project's mount. Why: this isolation is the reason the project exists.
- **Security**: GSD comes only from `@opengsd/gsd-core`. Never use `get-shit-done-cc` or `gsd-build`. Why: the old package was compromised.
- **Platform**: Must work on macOS + Docker Desktop (likely arm64), with bind mounts. Why: that's the user's only host.
- **Simplicity**: Anything with logic is Python (through `uv` on the host, the image's `python3` inside); shell stays only for thin `exec` scripts (the agent wrappers) and Dockerfile `RUN` lines. Why: the v1 bash tooling grew about 10.9k lines of test shell around about 2.1k lines of product shell.
- **Toolchains**: JDK 21 LTS, Maven, Node.js, and Python in the shared base. Why: these are the stacks the user develops in.
- **Verification**: Docker isn't available inside the dev sandbox, so plans must include host-side manual verification steps.
- **Coexistence** (retired): the old layout ran side by side with the new one until every old sandbox moved; it is now deleted, and old `cc_` containers left on the host are plain stopped containers.

<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->

## Technology Stack

## Languages

- Python 3.12+: The host commands, `build.sh`, `clean.sh` and `host-test.sh` logic in `sbx/`, with the code it shares with the image in `sbx_core/` (standard library only), run through uv; the selfcheck and init frameworks in the image; every test suite via pytest
- Shell: the two-line `/bin/sh` launchers of the host commands (they hold no logic); in the image, the agent wrappers and the `sbx-*` commands in `base/bin/`
- YAML: Docker Compose service definitions and Dockerfile linting configuration
- Dockerfile: Multi-stage container image definitions for base, Claude agent, and Cursor agent images
- JavaScript/Node.js: Runtime for CLI tools installed via npm; no source code (executables only)

## Runtime

- Docker Engine and Docker Compose: Container orchestration and service definition
- Ubuntu 24.04: Base Linux distribution for all container images; specified by SHA-256 pinned digest in `versions.env`
- npm: JavaScript package manager bundled with Node.js; `sbx-install` runs it (`npm install -g --prefix`) to put GSD Core in `/opt/sbx/tools/gsd-core`; Claude Code and ccusage stay npm globals in `/usr/local` until the agents move into the installer
- uv: Python package manager and runtime manager; on the host the only prerequisite besides Docker Desktop (`brew install uv`; it fetches Python 3.12 on first use) and what runs every host launcher; v0.12.21 in the base image, copied from the official image
- Lockfile: `versions.env` contains all tool version pins; no package-lock.json or similar

## Frameworks

- pytest 9.2.0: Test framework for every suite (`tests/unit/sbx`, `tests/unit/init`, `tests/unit/selfcheck`, `tests/unit/install`, `tests/unit/core`, `tests/guard`, `tests/integration`)
- uv run pytest: Test runner in the dev sandbox; configured in `pyproject.toml` with no cache provider. On the host, `./host-test.sh` runs `tests/unit/sbx`, `tests/integration` and `tests/guard` through uv; a bare `uv run` on the host is never used, because the repo `.venv` belongs to the dev sandbox
- Docker multi-stage builds: Base image (`sbx-base`) layered with agent-specific configurations (`sbx-claude`, `sbx-cursor`)
- Dockerfile with BuildKit cache mounts: Optional certificate injection during build via bind mounts
- shell linting with shellcheck v0.11.0: Guard tests validate the launchers and the image's shell commands
- Dockerfile linting with hadolint v2.15.1: Guard tests validate Dockerfile correctness

## Key Dependencies

- Node.js 24.21.0: JavaScript runtime for all npm-installed CLIs; downloaded from nodejs.org and verified against SHASUMS256.txt
- GitHub CLI (gh) v2.102.0: Git operations, GitHub API access; downloaded from cli/cli releases and verified against checksums
- Apache Maven 3.9.11: Java project build tool; from Maven Central; note: v3.9.12+ fails on Docker Desktop mounts
- JDK 21 (Temurin) 21.0.12_8: Java runtime; copied from eclipse-temurin:21.0.12_8-jdk-noble image
- @opengsd/gsd-core 1.15.0: GSD CLI framework; installed by `sbx-install tools` into `/opt/sbx/tools/gsd-core`, checked by npm against the registry's integrity hash
- uv 0.12.21: Python package manager; copied as binary from official uv image
- shellcheck v0.11.0: Static analysis for shell scripts; copied as binary from official image
- hadolint v2.15.1: Dockerfile linter; copied as binary from official image
- @anthropic-ai/claude-code 2.1.285: Claude Code CLI; installed in `sbx-claude` image only
- ccusage 20.0.26: Usage analytics tool for Claude; installed in `sbx-claude` image only
- cursor-agent 2026.11.11-b912975: Cursor IDE agent CLI; installed in `sbx-cursor` image only
- `get-shit-done-cc`: the old GSD package; never used (it was compromised); GSD comes only from `@opengsd/gsd-core`
- ca-certificates: TLS certificate store; extended with optional custom root certificates
- curl, wget: Download tools for fetching binaries and checksums
- git: Version control; configured with safe.directory='*' for macOS mount compatibility
- jq: JSON processor for parsing and reporting
- ripgrep: Fast file search
- procps, xz-utils, zip, unzip: Utilities for process info, compression, and archive handling
- openssh-client: SSH client for git operations
- make, build-essential: Compilation toolchain for native modules
- less: Pager for command output
- tzdata: Timezone database
- python3, python3-venv, python3-pip: Python runtime and packaging tools

## Configuration

- `versions.env`: Single source of truth for all tool version pins; sourced by `build.sh`; no defaults for any pin
- `.python-version`: Python version hint (3.12) for uv
- `pyproject.toml`: Python project metadata; requires Python 3.12+; pytest configured with testpaths, pythonpath (includes selfcheck modules), and no cache provider
- `.dockerignore`: Files excluded from Docker build context
- `.hadolint.yaml`: Hadolint configuration
- `.shellcheckrc`: Shellcheck configuration for the host launchers and the image's shell commands
- `sbx/`: The host Python modules, one per command (`add.py`, `start.py`, `upgrade.py`, ...) plus shared ones (`registry.py`, `names.py`, `docker.py`, `repo.py`); standard library and `sbx_core` only
- `sbx_core/`: The code every sbx program needs, host or image; standard library only. `layout.py` holds the three roots and derives every other path and variable from them and `HOME` (`Layout`, `layout_from_environment`); `cli.py` (`SbxError`, `UsageError`, `print_notice`, `run_command`) and `pins.py` (`read_pins`, the one `versions.env` reader); `versions_text.py` (`versions_line_text`, `jdk_version`, the one renderer of the versions line); and the modules `sbx-init` and `sbx-selfcheck` share: `check_result.py`, `hints.py`, `step_files.py`, `tree_walk.py`, `users.py`, `root_owned_scan.py`, `best_practices_links.py`, `agent_description.py`, `path_helpers.py`. The host imports it from the checkout; `sbx-install code` places it in `/opt/sbx/lib/sbx-core/sbx_core/`, and the `sbx-init`, `sbx-install` and `sbx-selfcheck` launchers put that directory on their import path
- `bin/`, `build.sh`, `clean.sh`, `host-test.sh`: Two-line launchers; each `exec`s `uv run` on the module of the same name in `sbx/`
- `build.sh` (`sbx/build.py`): Main build orchestration; reads `versions.env` as text, collects pins, optionally injects extra CA certificates, builds three images in sequence
- `~/.config/sbx/sandboxes/NAME.json`: The registry entry of a sandbox, JSON with `path` and `agent`, outside every mount; parsed as data, never run
- `Dockerfile` (base): Shared base layer; runs `sbx-install apt`, `tools` and `code` from bind-mounted source and copies none of our code; sets up `sandbox` user (UID 1000), creates mount point; its only ENV are the three roots (`SBX_PREFIX`, `SBX_STATE_DIR`, `SBX_BEST_PRACTICES_DIR`) and `BASH_ENV`; it makes no home link
- `Dockerfile` (claude): Claude-specific layers; installs Claude Code and ccusage with npm into `/usr/local`; runs `sbx-install code --agent claude` from bind-mounted source; its one `COPY` is the managed settings; makes no home link
- `Dockerfile` (cursor): Cursor-specific layers; installs cursor-agent CLI; runs `sbx-install code --agent cursor` from bind-mounted source and copies none of our code; makes no home link
- `sbx-install` (`base/install/sbx-install`, modules in `base/install/sbx_install/`): Runs as root only (the Docker build, or `sudo`) and refuses any other user. The prefix defaults to `/opt/sbx` on both layouts; the state directory and the clone default to `.sbx-state` and `best-practices` under the home of `SUDO_USER`, never root's. Subcommands: `apt` (the packages in `apt-packages.json`), `tools` (the pinned tools and GSD, the env file, the pin record) and `code` (our files by the code list `base/install/sbx_install/code_list.py`; `--agent NAME` places one agent's part). Every `tools` and `code` run writes the versions line and adds the two `/etc/bash.bashrc` lines it lacks
- `compose.yml`: Service definition; accepts `SBX_NAME`, `SBX_DIR`, `SBX_AGENT`, `SBX_IMAGE_TAG` environment variables; binds the sandbox directory to `/home/sandbox/workspace`; the container's command is `sleep infinity` and the image has no entrypoint
- `<prefix>/etc/sbx-env.sh`: Written by `sbx-install`; exports the three roots and every path and variable `sbx_core/layout.py` derives from them. Every bash loads it: `BASH_ENV` for `bash -c` and scripts, `/etc/bash.bashrc` for interactive shells, `sbx-run-agent` before an agent starts; a bash that inherits `SBX_ENV_LOADED=1` skips it. Only the installer has defaults (`/opt/sbx`, and the state directory and the clone under the home of `SUDO_USER`). It sets `NPM_CONFIG_GLOBALCONFIG` to `/opt/sbx/etc/npmrc`, where a build with an extra CA puts npm's `cafile`
- `/opt/sbx` (`SBX_PREFIX` on both layouts): Everything sbx puts in the image: `bin/` (the sbx commands and tool links, on the PATH), `lib/sbx-core`, `lib/sbx-init`, `lib/sbx-selfcheck`, `lib/sbx-install`, `lib/sbx-agents`, `etc/` (`sbx-env.sh`, `npmrc`, the pins record `versions.env`, `tool-versions`, `init.d/<agent>/`, `selfcheck.d/<agent>/`), `tools/<name>/` (the pinned tools, and GSD in `tools/gsd-core`) and `agents/bin/` (the agent CLIs, off the PATH)
- `sbx-init` (Python launcher): Run by the user in the sandbox shell, or by anyone on a user install; runs the shared steps in `/opt/sbx/lib/sbx-init/steps/` and the agent steps in `/opt/sbx/etc/init.d/<agent>/` in file-name order; prints one OK or FAIL line per step and stops at the first FAIL
- Init steps, in run order: `state-dirs`, `home-links` (`~/.m2`), the agent home links (`claude-home-links` or `cursor-home-links`), the agent GSD sync (`claude-gsd-sync` or `cursor-gsd-sync`), `cursor-self-update-off` (Cursor only), `state-owner`, and the best-practices links (`claude-best-practices-links` or `cursor-best-practices-links`); a Claude sandbox runs 6 steps, a Cursor sandbox 7
- Home links: `sbx-init` makes `~/.m2`, `~/.claude`, `~/.cursor` and `~/.config/cursor` as links into the state directory, never the image. A path that holds a real directory, a file or another link is left as it is and named in the FAIL line; the step never deletes it
- `state-owner`: gives root-owned files in the state directory to the user running `sbx-init`; does nothing for root; never calls `sudo`
- `/home/sandbox/.sbx-init-done` marker file (and the lock `/home/sandbox/.sbx-init.lock`; both live in `HOME`): Written in the container layer when every step passed; `sbx-claude` and `sbx-cursor` refuse until it exists, and a recreated container starts without it

## Platform Requirements

- macOS or Linux host with Docker Desktop or Docker Engine
- Host: Docker Desktop and uv; nothing else is installed there
- BSD tools on macOS; the launchers use only `/bin/sh`, and the host logic is Python 3.12 run by uv
- Docker image run target: any Docker-capable host with Docker Compose
- CPU architecture support: x86_64 (amd64) and arm64 (detected at build time; handled per tool)
- Minimum memory: 4GB (not enforced; recommended)
- Network access required for: Node.js downloads, Maven Central, npm registry, GitHub, cursor downloads, optional custom CA certificate
- Node version matches `NODE_VERSION` pin
- GSD runtime identity matches `GSD_CORE_VERSION` pin
- GitHub CLI version matches `GH_VERSION` pin
- Maven version matches `MAVEN_VERSION` pin
- Temurin JDK detected in Java version output
- uv and python3 versions printable without error
- shellcheck and hadolint binaries present and runnable
- Mount point `/home/sandbox/workspace` is empty before final RUN (no files leaked from build)

<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

## Naming Patterns

- Host launchers: lowercase with hyphens (`build.sh`, `sbx-add`, `host-test.sh`); each runs the module of the same name in `sbx/`
- Host modules: lowercase with underscores in `sbx/` (`registry.py`, `host_test.py`, `hosttest_names.py`)
- Python modules: lowercase with underscores (`check_result.py`, `image_roots.py`)
- Dockerfiles: named `Dockerfile` (agent-specific files in agent directories: `claude/Dockerfile`, `cursor/Dockerfile`)
- Configuration: lowercase with underscores or hyphens (`.shellcheckrc`, `.hadolint.yaml`, `versions.env`)
- Init steps: three-digit prefix with underscore, `NNN_name.py` (`010_state_dirs.py`, `020_home_links.py`, `030_home_links.py`, `050_gsd_sync.py`, `900_best_practices_links.py`)
- Lowercase with underscores: `check_workspace_mount`, `run_init`, `is_mount`
- Helper functions with leading underscore when private to a module: `_elf_machine`, `_version_problem`
- Main entry point is signaled by `Main / Entry Point` banner comment, not a function name
- Lowercase with underscores: `make_state_dir`, `cert_fingerprint`, `tool_result`
- Private functions with leading underscore: `_elf_machine`, `_version_matches`, `_native_machine_problem`
- Public functions get type hints on parameters and return
- Environment variables and exports: UPPERCASE with underscores (`SBX_NAME`, `SBX_CONFIG_DIR`, `DOCKER_HOST`)
- Local variables: lowercase with underscores (`workspace`, `step`, `configDir`, `groupOutput`)
- Collections carry their shape as a suffix: `KNOWN_AGENT_LIST`, `run_dir_list`, `verdict_by_name_map`
- Module-level constants: UPPERCASE with underscores (`ELF_MACHINE_BY_UNAME_MAP`, `_HOME_ROOT`, `_ELF_MAGIC`)
- Local variables: lowercase with underscores
- Type hints on public function parameters and returns
- Classes: PascalCase (`Check`, `CheckResult`)
- Named tuples and dataclasses: PascalCase

## Code Style

- Indentation: 2 or 4 spaces consistently (observed in this codebase; 4-space in `build.sh`)
- Brace style: opening brace on same line as keyword (`if [ ... ]; then`, `for x in ...; do`)
- Multi-line continuation: backslash on Dockerfile; structured statements elsewhere
- Quoting: `"$var"` always for variable expansion (defensive against word splitting)
- No dashes as punctuation; use colons, semicolons, or parentheses instead
- Indentation: 4 spaces (PEP 8)
- No bare `except:` blocks; catch specific exceptions or `Exception` at top level only
- Type hints on all public functions
- No monkey-patching; use dependency injection or config overrides
- `FROM` line first, then ARG and ENV, then RUN commands
- RUN commands chain with `&&` to reduce layers
- Cleanup commands (`rm -rf /var/lib/apt/lists/*`) at end of RUN chain
- USER directive near end, after tools installed
- No ENTRYPOINT; CMD can be overridden (compose.yml overrides it with `sleep infinity`)

## Import Organization

- Program: `set -eu` first (or `set -u` for libraries)
- Library sourced first: `. "$(dirname "$0")/lib.sh"` or `. "$(dirname "${BASH_SOURCE[0]}")"/lib.sh"`
- Local script imports come before function definitions
- No relative path imports without defensive subshell; always use `$(cd ... && pwd -P)`
- Standard library imports first
- Third-party imports second
- Local imports last (from project modules)
- Explicit imports only; never `from module import *`
- Sourced via pythonpath in pytest configuration for selfcheck modules

## Section and File Organization

- File header banner: purpose as title, usage in optional block below (80-dash rule lines; 82 cols total)
- Library marker comment: "A library: defines variables and functions, runs nothing, sets no options"
- Program marker comment: "A program: runs; nothing sources it" (implicit; marked by `set -e` or `Main / Entry Point` banner)
- Section banners before each logical group: `# --- TEXT ---` (82 cols)
- Optional "why" block under banner, at most 2 lines, closed by a third rule line
- Function banners in libraries: `# name ARGS: what it does` inside the banner
- All functions grouped by topic; related functions adjacent
- `Main / Entry Point` banner before the list of top-level calls
- Example:

#!/usr/bin/env bash
- File header banner: purpose as title (80-dash rule lines; 82 cols total)
- Optional "why" block under banner, at most 2 lines, closed by a third rule line
- Section banners before logical groups: `# --- TEXT ---` (82 cols)
- Module-level constants after imports, before functions
- Functions grouped by topic; helpers marked private with `_` prefix
- `Main / Entry Point` banner before `if __name__ == "__main__":` block
- Example:

## Error Handling

- Programs use `set -e` to exit on first error; libraries use `set -u` only
- A function that fails reports it and returns non-zero; caller decides whether to stop: `step || exit 1`
- Under `set -e`, a function called with `||` runs without `set -e`; make it return on its own failures: `mkdir -p "$dir" || return 1`
- Fail closed: an input the script cannot use (missing config, invalid name) stops with an error (never skip silently)
- Exit codes: 0 for success, 1 for failure, 2 for usage error
- A host command or `sbx-install` raises `SbxError` (or `UsageError` for a wrong argument); `run_command` in `sbx_core/cli.py` prints `COMMAND: message` or one `Usage:` line to stderr and returns 1 or 2; any other exception is a bug and ends with Python's traceback
- A failing `sbx-init` step returns `failed(problem, hint)`; the runner prints `FAIL: NAME: problem` and a `fix:` line under it, then stops. The commands in `base/bin/` print `[sbx] ERROR: ...` to stderr
- Guards and tests: pytest reports the failures; a failed integration step is named by a `STEP FAILED: ...` note under the assertion
- A check function returns a `CheckResult` object with `passed` bool, `detail` string (on success), and `hint` string (on failure)
- Check helpers like `tool_result` take injectable parameters (environment map, home root) for testability
- Errors reported via `failed(problem_text, hint_text)` or `passed(detail_text)` helper functions
- Pytest fixtures handle setup and teardown; test functions focus on assertions
- No bare `except:` blocks; catch specific exceptions

## Logging

- `echo` for informational output (visible to user)
- `echo "..." >&2` for errors (to stderr)
- Host command messages are prefixed with the command name (`print_notice` in `sbx_core/cli.py`)
- Guard and test output: pytest `-v` lines; `./host-test.sh` keeps them in `host-test.log` as they come
- Terse output; avoid logging at debug level in shipped scripts
- `logging` module for real logging (when needed; this codebase uses minimal logging)
- `print()` only for CLI output that is the real result, not diagnostics
- Check functions return `CheckResult` with `detail` and `hint` strings instead of logging

## Comments

- No comments on past changes; `git log` covers that
- No internal IDs (phase numbers, planning file references) in code; external readers lack context
- Forward-looking design context IS fine when it answers "why not the obvious thing"; keep short and self-contained
- `TODO:` is fine for tracked work; prefer `# TODO(<phase/ticket>): <action>` with owner and deadline
- ASCII only in source files; no smart quotes, arrows, ellipses, em or en dashes; use `->`, `...`, plain quotes

## Function Design

- Size: small; most library functions 5-20 lines
- Split long functions into named helper functions; outer function orchestrates and reads as list of steps
- Early return on edge cases: handle bad input first, return or fail, then main path reads at one indentation
- Preconditions: move validation into the function that needs it, not into every caller
- Overloads: the one with fewer parameters calls the one with more and passes defaults
- Pass structured data via variable names, not nested function calls where possible
- Type hints on all public function signatures
- Small private helpers with leading `_`; keep logic modular
- Dependency injection for testability: pass environment maps, home roots, paths as parameters
- Return typed objects (`CheckResult`, tuples) not bare dictionaries
- Explicit returns; no implicit `None`

## Module Design

- A file is either a library (defines functions and variables, runs nothing, sets no shell options) or a program (runs; nothing sources it); never both
- A helper goes into a shared library only when two or more scripts use it; otherwise keep it in the one script that needs it
- Libraries are sourced with `set -u` (no set -e so a caller can decide what to do on failure)
- Programs are sourced with `set -eu` and run all steps in order
- Program exit is explicit: `exit 0` on success or `exit 1` / `exit 2` on failure
- Library exit is implicit: functions return non-zero on failure
- Globals exported only when needed for subprocesses: `export SBX_CONFIG_DIR`
- Modules contain business logic; a launcher stays thin and calls into modules. A host module defines `main()` and ends with a `Main / Entry Point` block, so its launcher and its tests call the same function
- Host modules in `sbx/` import only the standard library and `sbx_core`; `sbx_core` imports only the standard library
- Shared setup (fixtures, helpers) in conftest.py; test files hold assertions
- Check functions injected with dependencies (environment maps, paths) for testability
- One module, one topic; split large modules by responsibility
- Explicit exports; no barrel files or `__all__` unless needed

## Arguments

- Script arguments read first in Main block, same way in every script
- A script without options refuses any argument; usage error prints one `Usage:` line to stderr, caller exits 2
- A script with options reads them in one function with `while`, `case` and `shift` loop
- Early validation: check required arguments first, then proceed with work
- Functions take explicit parameters, no bare `*args` or `**kwargs` (except for fixture adapters in pytest)
- Config via environment variables or JSON files; secrets from environment only

## Refactoring and Symmetry

- When two things can be implemented the same way, implement them the same way; symmetry lets a maintainer reason about one thing and apply it to its sibling
- If an asymmetry exists, flag it explicitly and justify it by a genuine difference
- Align names across similar things: if `UserService` has `findById`, a sibling `OrderService` gets `findById`, not `getOrder`

## Testing

- Every suite is pytest: `tests/unit/sbx` and `tests/guard` run in the dev sandbox and in `./host-test.sh`; `tests/unit/init`, `tests/unit/selfcheck`, `tests/unit/install` and `tests/unit/core` run in the dev sandbox only; `tests/integration` runs only through `./host-test.sh` on the host, with Docker
- An integration test is a scenario: one test function, its steps are `with step("..."):` blocks in code order, the first failed step ends it and is named, scenarios never depend on each other, and every scenario runs for both agents through `AgentSpec`
- The `sandbox` fixture brings the shared test sandbox to "running, init done" before each scenario
- Shared helpers: `step()`, `run_sbx` and `docker_exec` in `tests/integration/scenario_helpers.py`; per-agent data in `tests/integration/agent_specs.py`; `DockerRecorder` and the registry writers in `tests/unit/sbx/sbx_helpers.py`; `restorable_mode` in `tests/unit/conftest.py`; `write_file` in `tests/unit/core/core_helpers.py`; `install_context` and `HomeLookup` in `tests/unit/install/install_helpers.py`; `place_all_code` in `tests/unit/init/init_helpers.py`; the file helpers of the guard (`nowhere_matches`) in `tests/guard/guard_helpers.py`
- No shell file and no stand-in for a tool is tracked under `tests/`
- Fixtures in conftest.py for shared setup; test functions use them
- Test names follow `test_<what>` pattern
- Assertions use `assert` keyword; pytest introspects and reports failures
- Temporary directories via `tmp_path` fixture; tests clean up automatically
- No monkey-patching; use dependency injection (pass injectable parameters) or config overrides

## Portability

- Target: macOS (BSD tools); host logic is Python run by uv, so only the launchers and the image's shell commands meet BSD and GNU differences
- Tests run on Linux (the dev sandbox) before commit; `./host-test.sh` runs them on the host
- Avoid GNU-only options and bash 4 features: no `grep -P`, `readlink -f`, `date -d`, `mapfile`
- In-place edit: `sed "s/old/new/" file > file.tmp && mv file.tmp file`, not `sed -i`
- If `-i` unavoidable: `sed -i.bak` works on both GNU and BSD
- Use POSIX regex where possible; test with BSD tools before commit
- Base: `ubuntu:latest` (latest stable Ubuntu)
- Tools installed via `apt-get` (Debian/Ubuntu package manager)
- Pinned versions via `versions.env` passed as build args; no floating tags like `:latest`

<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

## System Overview

```text

```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Host Commands | Register sandboxes, manage lifecycle (start, stop, upgrade); invoke Docker Compose | Python modules in `sbx/` behind the two-line launchers `bin/sbx-add`, `bin/sbx-start`, etc., `build.sh`, `clean.sh`, `host-test.sh` |
| Registry | Store sandbox metadata (path, agent) outside every mount | `~/.config/sbx/sandboxes/<name>.json` |
| Compose Template | Define container service, mount point, image, command (`sleep infinity`) | `compose.yml` |
| Base Image | OS packages, toolchains, GSD, shared commands, selfcheck framework | `base/Dockerfile` |
| Agent Images | Agent-specific CLI, agent wrappers, init steps, checks | `claude/Dockerfile`, `cursor/Dockerfile` |
| Init Launcher | Run the shared and agent init steps in file-name order; write the init marker | `base/init/sbx-init` |
| Init Steps | Sandbox setup (make state directories, make the home links, sync GSD, link skills, disable Cursor self-update, give root-owned files to the user running `sbx-init`) | `base/init/steps/*`, `base/init/home_linker.py`, `claude/init/*`, `cursor/init/*` |
| Layout | The three roots and every path and variable derived from them; the env file `sbx-install` writes from it | `sbx_core/layout.py`, `<prefix>/etc/sbx-env.sh` |
| Selfcheck | Validate image state, tools, mounts, ownership before operation | `base/selfcheck/runner.py` and `checks/` |

## Pattern Overview

- Isolation: one container, one project directory, no cross-sandbox access
- Reproducibility: pinned toolchain versions in `versions.env`; smoke tests at build time verify all pins
- Idempotency: a rerun of `sbx-init` redoes every step; existing state directories and configs are reused
- Validation: `sbx-init` stops at the first failing step and `sbx-claude` and `sbx-cursor` refuse until it has passed; selfcheck validates image state
- Composition: base image includes GSD and shared helpers; agent images add their CLI and checks

## Layers

- Purpose: Provides operating system, toolchains, GSD, and shared infrastructure
- Location: `base/Dockerfile` builds `sbx-base:local`
- Contains: Ubuntu 24.04, Node.js, Python, JDK 21, Maven, uv, git, gh, GSD, sbx-selfcheck framework
- Depends on: Official Docker images (Ubuntu, Temurin, Node, Python)
- Used by: `sbx-claude:local` and `sbx-cursor:local`
- Key State: everything under `/opt/sbx`: `/opt/sbx/etc/sbx-env.sh` (the env file), `/opt/sbx/etc/npmrc` (npm's global config), `/opt/sbx/tools/gsd-core` (GSD), `/opt/sbx/etc/versions.env` (pins record), `/opt/sbx/etc/tool-versions` (display line), `/opt/sbx/lib/sbx-init/steps/` (shared init steps), `/opt/sbx/etc/init.d/` (agent init steps), `/opt/sbx/etc/selfcheck.d/` (agent checks)
- Purpose: Adds agent-specific CLI and configuration
- Location: Builds `sbx-claude:local` (Claude) or `sbx-cursor:local` (Cursor)
- Contains: Claude Code or Cursor CLI, agent-specific init steps, managed settings, agent checks
- Depends on: `sbx-base:local`
- Used by: Containers running the agent
- Key State: The agent config directory variable from the env file, init steps in `/opt/sbx/etc/init.d/<agent>/`
- Purpose: Validates state and runs the agent
- Location: Launched from `compose.yml` by host scripts
- Contains: Mounted project directory, mounted state directories (caches, login, git identity)
- Depends on: Agent image
- Used by: Developer and GSD execution
- Key Flow: `sleep infinity`, `sbx-init` in the sandbox shell, agent wrapper, agent CLI
- Purpose: Track registered sandboxes and provide CLI for sandbox operations
- Location: Registry in `~/.config/sbx/sandboxes/`; launchers in `bin/`, modules in `sbx/`
- Contains: Per-sandbox metadata (directory path, agent type)
- Depends on: Installed Docker Desktop, `compose.yml`, agent images
- Used by: Developer running `sbx-*` commands

## Data Flow

### Sandbox Registry and First Start

### Container Start and sbx-init

### Agent Operation

### Container Validation (sbx-selfcheck)

## Key Abstractions

- Purpose: Isolates one project and one agent session
- Examples: `~/.config/sbx/sandboxes/demo.json` (registry), `/Users/you/sbx-demo/` (sandbox directory), `sbx-demo` (container)
- Pattern: Registry entry + sandbox directory + container instance; name rules prevent collisions
- Purpose: Binds the sandbox directory into the container without hiding image contents
- Examples: `$SBX_DIR` on a macOS host; `/home/sandbox/workspace` in container
- Pattern: `compose.yml` uses `create_host_path: false` to fail fast if the directory is missing
- Purpose: Preserve agent login, settings, caches, and history across container recreates
- Examples: `state/claude`, `state/gh`, `state/shell`, `state/cache/npm`, `state/m2`
- Pattern: Created by the `state-dirs` init step; persisted on the host under `state/`; the env file's variables and the home links made by `sbx-init` direct tools to use them
- Purpose: Set the sandbox up when the user runs `sbx-init`
- Examples: `state-dirs` makes the state directories; `claude-gsd-sync` syncs GSD; `claude-best-practices-links` links skills
- Pattern: Python step files in `/opt/sbx/lib/sbx-init/steps/` (shared) and `/opt/sbx/etc/init.d/<agent>/` run in file-name order; the first FAIL stops init (a home links step first makes every other link)
- Purpose: One list of paths and variables for the image and a user install
- Examples: `SBX_PREFIX` (`/opt/sbx` on both layouts), `SBX_STATE_DIR` (`/home/sandbox/workspace/state`, `~/.sbx-state`), `SBX_BEST_PRACTICES_DIR` (`/home/sandbox/workspace/best-practices`, `~/best-practices`)
- Pattern: Three roots; `sbx_core/layout.py` derives every other path and variable; `sbx-install` writes them into `<prefix>/etc/sbx-env.sh`; the programs refuse with a `layout` line when a root is unset or the file was not loaded
- Purpose: Validate image state and container setup before the agent operates
- Examples: Check tool versions, mount point, ownership, environment variables
- Pattern: Python modules in `base/selfcheck/checks/` and agent-specific `*/selfcheck/` define `CHECK_LIST`; runner collects and runs them
- Purpose: Persist sandbox metadata outside the project directory
- Examples: `"path": "/Users/you/sbx-demo"`, `"agent": "claude"`
- Pattern: One JSON file per sandbox in `~/.config/sbx/sandboxes/<name>.json`; parsed as data by the host modules, never run

## Entry Points

- Host launchers (`bin/sbx-*`, `build.sh`, `clean.sh`, `host-test.sh`): run a module of `sbx/` through uv
- `sbx-add`: Registers a new sandbox; validates name and paths; creates directories; writes registry entry
- `sbx-start`: Starts a sandbox (docker compose up) without rebuilding images
- `sbx-upgrade`: Rebuilds images and starts the sandbox
- `sbx-shell`: Execs a bash shell into the running container at the project directory
- `sbx-list`: Lists all registered sandboxes
- `sbx-stop`, `sbx-rm`: Stop and remove containers
- `sbx-migrate-registry`: One-off; writes `NAME.json` next to each old two-line registry file
- Container start: the command is `sleep infinity`; there is no entrypoint, so nothing is set up until the user runs `sbx-init`
- `sbx-init`: `base/init/sbx-init` runs the init steps in file-name order, then writes the marker `$HOME/.sbx-init-done`; it also runs on a user install, with the home links in the real `HOME`
- Agent CLI: `claude` or `cursor-agent` (not managed by sbx; the agent runs as a subprocess)
- Selfcheck: `sbx-selfcheck` validates the image and container state

## Architectural Constraints

- **One mount**: Entire `/home/sandbox/workspace` is mounted; no nested mounts or subtree separations
- **Sandbox name rule**: Names start with a lowercase letter, then lowercase, digits or hyphens, 31 chars max (`^[a-z][a-z0-9-]{0,30}$`). Prevents Docker naming errors and sandbox directory collisions
- **Reserved names**: `state` and `best-practices` are reserved; a sandbox cannot use them as its project name
- **No root access**: The container runs the unprivileged `sandbox` user; image files are root-owned and immutable
- **Immutable image paths**: Everything sbx puts in the image sits under `/opt/sbx` (plus Claude's `/etc/claude-code` and Cursor's `/usr/local/lib/cursor-agent`), root-owned and read-only to the sandbox user
- **Init before the agent**: `sbx-claude` and `sbx-cursor` refuse until `sbx-init` has passed; a FAIL stops init at that step and prints a `fix:` line
- **Pins are not defaults**: Every version in `versions.env` must be provided; `build.sh` stops without them
- **Registry outside mounts**: Registry in `~/.config/sbx/` prevents a sandbox from rewriting its own entry
- **No state pollution**: Init steps are idempotent; rerunning `sbx-init` does not create duplicates or corrupt existing state

## Anti-Patterns

### Baking Mutable State into the Image

### Storing Secrets in the Dockerfile or Environment

### Hard-Coding the Agent Type into the Base Image

### Mounting the Home Directory Directly

## Error Handling

- Mount point must be mounted; failing here means the developer used `docker run` directly instead of `docker compose up`
- Sandbox name must follow the rule; failing here prevents name collisions and Docker compose errors
- Project and state directories must exist; failing here indicates a missing or mistyped path or a broken registry entry
- State directories are made by the `state-dirs` step; a failure here stops init (permission issue with the mount)
- Init steps run in file-name order; the first FAIL stops init and prints a `fix:` line under it
- Only `.py` files in the step directories run
- Each step returns a result; a failed result prints FAIL and stops init
- Step output goes to the terminal of the sandbox shell that ran `sbx-init`
- `sbx-install` compares each installed version with its pin as root (node version, GSD version, etc.); the smoke tests at build time check that each tool runs for the sandbox user
- Version mismatches cause build failure; the image is not produced
- Missing versions are named in the error; `versions.env` must provide them
- The build compiles no Python file; the inventory tests load every init step and selfcheck check, and `sbx-install code --agent` stops the build when the agent description does not load
- A failing init step prints `FAIL: NAME: problem`, then `sbx-init: stopped at NAME`
- Exit code is 1; the marker is not written
- Developer sees the error in the sandbox shell
- Remediation hints are in the error message (e.g., "rebuild the images" or "check the mount")

## Cross-Cutting Concerns

- Init: each step prints one OK or FAIL line, with a `fix:` line under each FAIL
- Selfcheck: Results are printed to stdout (PASS/FAIL per check); remediation hints follow failures
- Image builds: Verbose output from curl, tar, compilation tools; layer cache hits are shown
- History: Bash history is saved to `state/shell/bash_history` across sessions
- `SBX_NAME`: Set by `compose.yml` from the `--name` Docker Compose project name
- `SBX_DIR`: Set by host scripts; passed to `compose.yml`; binds the mount point
- `SBX_AGENT`: Set by host scripts (defaults to `claude`); selects the image (`sbx-claude` or `sbx-cursor`)
- `SBX_IMAGE_TAG`: Defaults to `local`; `test` is used for test images; any other value is refused
- Tool-specific: `CLAUDE_CONFIG_DIR`, `CURSOR_CONFIG_DIR`, `GH_CONFIG_DIR`, etc.; all point into `state/` and come from `sbx-env.sh`, not from Dockerfile ENV (the image sets only the three roots and `BASH_ENV`); a `docker exec` that runs no bash gets neither the variables nor `/opt/sbx/bin` on the PATH
- No capabilities in the container; `cap_drop: ALL`
- Non-root user; `sandbox` uid 1000
- Image binaries are root-owned, immutable by the sandbox user
- Mount is read-write; the sandbox user can read and write project files
- Registry outside every mount; the sandbox user cannot modify its own registry entry
- Repos behind a proxy trust the proxy's root certificate (if `SBX_CA_CERT` is set); this is configurable per build

<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
