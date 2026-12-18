# Glossary

Code, tests and docs use one term per concept, listed here. Review keeps it that way; no automatic check does.

## How a term is picked

1. An industry-standard term always wins.
2. Otherwise the name users type or see (a command, a check or a step name) wins, and the prose follows it.

## The best-practices repo and the host

| Concept | Term | Retired (where it was used) | Kept on purpose (why) |
|---|---|---|---|
| The user's repo of standing rules and skills, and this sandbox's clone of it | best-practices repo (the GitHub repo that `BEST_PRACTICES_REPO_URL` names); best-practices clone (`/home/sandbox/workspace/best-practices`, `$SBX_DIR/best-practices`) | "bundle", "the bundle", "bundle repo", "bundle skill" (the README best-practices section, `prompts/consolidate-memories.md`, `MIGRATION.md`, the clone command, its environment variable and pin, the selfcheck module and check names, test and host check file names) | "CA bundle" and "system bundle" for `/etc/ssl/certs/ca-certificates.crt` and the check `extra-ca-system-bundle` (industry term); "bundled with Node.js" (plain English) |
| The machine that runs Docker and the `sbx-*` commands | the host | "the Mac", "Mac" as a stand-in for the host, "your Mac user", "Mac modes" (README, `bin/` messages and comments, selfcheck hints, `host-test.sh` step names, host checks) | "macOS" (or "Docker Desktop") only where a fact holds only there, phrased "on a macOS host": BSD tools and bash 3.2, the Keychain, the case-insensitive default disk, the `user.containers.override_stat` attribute; the `### Mac OS ###` header in `.gitignore` (third-party template text) |
| A hand-written rule or skill of the best-practices repo, the only place a practice is edited | master (`rules/<name>.md`, `skills/<name>/SKILL.md`) | | |
| What the best-practices repo's generator renders from the masters for one agent, committed and never edited by hand | generated practices (`generated/claude/`, `generated/cursor/`, each with `rules/` and `skills/<name>/` in the agent's own format) | | |
| The links from an agent config directory into the generated practices of the best-practices clone, and the code around them | best-practices links (the links themselves); the linker (`base/init/best_practices_linker.py`, the init code that makes them); `sbx_core/best_practices_links.py` (the shared module that holds the link texts and the check) | | The two module names differ by the "er" on purpose, so a mistyped import cannot reach the other module |

## Directories

| Concept | Term | Retired (where it was used) | Kept on purpose (why) |
|---|---|---|---|
| The word for a place in the file system | directory in prose and messages; `dir` in identifiers, file names, check and step names | "folder" (README, `MIGRATION.md`, test docs, `bin/`, `base/`, `claude/`, `cursor/`, the tests) | Third-party names that already say DIR or directory: `CLAUDE_CONFIG_DIR`, `CURSOR_CONFIG_DIR`, `GH_CONFIG_DIR`, `UV_CACHE_DIR`, git `safe.directory`, the Claude settings key `additionalDirectories`. `mkdir` and git use "directory" (industry term) |
| The one host directory mounted at `/home/sandbox/workspace` (`$SBX_DIR`) | sandbox directory | "host folder", "sandbox folder"; the `bin/` names `entryDir` and `hostPath` | The sandbox directory (host side, per sandbox) is bind-mounted as the workspace (container side, the same in every sandbox): same files, two views. Host-side code says "sandbox directory", container-side code says "workspace" |
| The user's code, `$SBX_DIR/<name>` | project directory | "project folder", "code folder", "your code folder", `codeDir` (`bin/sbx-fix-modes`, `MIGRATION.md`) | |
| `$SBX_DIR/state`: login, settings, history, caches (`SBX_STATE_DIR`, `Layout.state_dir`; `~/.sbx-state` for a user install, under the home of the user who ran sudo) | state directory | "state folder", "state dir" | |
| The agent's own config, `state/claude` or `state/cursor` (`CLAUDE_CONFIG_DIR`, `CURSOR_CONFIG_DIR`) | agent config directory; Python names `Layout.agent_config_dir(name)` and `AgentDescription.config_dir(layout)` | "config folder", "the agent's config folder", the Python names `CONFIG_DIR` and `AGENT_CONFIG_DIR` | |
| The links from `HOME` into the state directory (`~/.m2`, `~/.claude`, `~/.cursor`, `~/.config/cursor`), and the code that makes them | home links (the links themselves); the home linker (`base/init/home_linker.py`, which never replaces a real directory, a file or another link); steps `home-links` (shared) and `claude-home-links` or `cursor-home-links` | "image links", links made by the Dockerfiles (`ln -s` in `base/Dockerfile`, `claude/Dockerfile`, `cursor/Dockerfile`) | The selfcheck's `claude-home-links` and `cursor-home-links` checks share the step names, like `state-dirs` |
| The host's `~/.config/sbx` (`SBX_CONFIG_DIR`), which holds the registry | sbx config directory | "config folder" and "config dir" in this meaning | `config_dir` in `sbx/registry.py` stays: the host side has only this one |
| The host clone of this repo, whose `bin/` the host runs (`REPO_DIR` in `sbx/repo.py`) | tools clone | "repo folder"; "the repo" and "the clone" where they mean it | "best-practices clone" is a different clone (first group) |
| `/home/sandbox/workspace`, the mount point inside the container | the workspace | | Kept as is. It is the container-side view of the sandbox directory (same files) |
| The sandbox this repo is developed in (no Docker inside) | dev sandbox | | Kept; named here so nobody reads it as a product sandbox |
| The root of what the installer puts down (`/opt/sbx` in the image and for a user install) | prefix (`--prefix`, `SBX_PREFIX`, `Layout.prefix_dir`) | `PREFIX_DIR`; `~/.sbx` (the prefix a user install had while it ran as the user); `/etc/sbx` and `/usr/local/lib/sbx-*` (where the image kept sbx's own files before) | Kept: "prefix" is the industry term for an install root |
| The three directories every other path comes from | root (`SBX_PREFIX`, `SBX_STATE_DIR`, `SBX_BEST_PRACTICES_DIR`); the image sets them as ENV, a user install gets them from the env file | | "root certificate" is a different root (see the proxy section of the README) |
| The one list of paths and variables, all derived from the three roots and `HOME` | layout (`sbx_core/layout.py`: `Layout`, `layout_from_environment`) | `base/selfcheck/paths.py` and its constants | |
| The shell file that exports the layout | env file (`<prefix>/etc/sbx-env.sh`, written by `sbx-install`; every bash loads it) | per-variable `ENV` lines in the Dockerfiles, `/etc/bash.bashrc` as the source of the variables | |
| Where one tool lives, `<prefix>/tools/<name>` | tool directory (`tool_dir`) | | |
| Where the links of the tools and the sbx commands live, `<prefix>/bin`, which `sbx-env.sh` puts on the PATH | bin directory (`bin_dir`) | | `Layout.agent_bin_dir` (`SBX_AGENT_BIN_DIR`) is a different directory (the agents') |

## Commands, checks and tests

| Concept | Term | Retired (where it was used) | Kept on purpose (why) |
|---|---|---|---|
| What a user types, and the file that holds it | command (`sbx-add`); script (the file) | "script" where the README means the command a user types | |
| `sbx-claude` and `sbx-cursor`, which exec `sbx-run-agent` | agent wrapper (always both words) | bare "wrapper" | A different thing from a launcher: an agent wrapper is one `exec sbx-run-agent` line that starts an agent, a launcher starts our own Python code |
| Every small file run by name that starts our Python code | launcher. Image launcher: `sbx-init`, `sbx-selfcheck` and `sbx-install`, a Python file (`<prefix>/lib/<tool>/<tool>`, linked into `<prefix>/bin`). Host launcher: `bin/sbx-*`, `build.sh`, `clean.sh` and `host-test.sh`, a two-line shell file that runs a module of `sbx/` through uv | | Kept. Say "host launcher" or "image launcher" only where a sentence must tell them apart. `LAUNCHER_FILE_LIST` in `image_roots.py` lists the image launchers; the guard's launcher rule checks the host ones |
| The command that installs the apt packages, the pinned tools and our own code, and the code behind it | installer (`sbx-install`, subcommands `apt`, `tools` and `code`; the package `base/install/sbx_install/`; it runs as root only, in the image build and through `sudo` for a user install) | | |
| The one list of our own files the installer places, and where each goes | code list (`base/install/sbx_install/code_list.py`: `CodeEntry`, `SHARED_CODE_ENTRY_LIST`, `AGENT_CODE_ENTRY_LIST`; each target is a `Layout` property) | The per-folder `COPY` blocks of the Dockerfiles | |
| The code every sbx program needs, host or image: the error classes, the exit codes and `run_command` (`cli.py`), the one `versions.env` reader (`pins.py`), and the modules `sbx-init` and `sbx-selfcheck` share: the check result and the hints (`check_result.py`, `hints.py`), the step and check file loader (`step_files.py`), the directory walk (`tree_walk.py`), the sandbox user (`users.py`), the root-owned scan (`root_owned_scan.py`), the best-practices links (`best_practices_links.py`), the agent description (`agent_description.py`), the layout (`layout.py`) and the path helpers (`path_helpers.py`) | shared core (the package `sbx_core/` at the repo root; `<prefix>/lib/sbx-core/sbx_core/` in the image) | `InstallError` and the installer's own `cli.py` and pin reader; the selfcheck's `parse_versions_text`; `sbx/cli.py`; the old selfcheck paths of the shared modules (`base/selfcheck/check_result.py`, `hints.py`, `step_files.py`, `tree_walk.py`, `users.py`, `root_owned_scan.py`, `best_practices_links.py`, `agent_description.py`) and `base/selfcheck/paths.py` (the layout replaces it) | Code only the host needs stays in `sbx/` (`REPO_DIR`), and code only one image program needs stays with it (`required_pin`, `pin_map_or_missing`) |
| The four kinds of check | `sbx-init` step (prints OK or FAIL); `sbx-selfcheck` check (PASS or FAIL); guard rule (`tests/guard/`); integration scenario (`tests/integration/`) | "host check" | The OK and PASS pair is a deliberate symmetry (`STEP_LIST` with OK, `CHECK_LIST` with PASS) |
| The container self-inspection command and its checks | selfcheck (one word, after `sbx-selfcheck`) | "self-check" (README, code comments, the printed hint "this is a bug in the self-check") | |
| The values one agent's checks and steps differ by (names relative to the roots), and the code that builds the checks and steps every agent has from them | agent description (`AgentDescription` in `sbx_core/agent_description.py`, and one `AGENT` per agent in `claude_shared.py` and `cursor_shared.py`, which the image keeps in `<prefix>/lib/sbx-agents/`); check builder (`agent_check_list` in `base/selfcheck/agent_checks.py`, loaded through each agent's `030_agent_checks.py`); step builders (`gsd_sync_step_list` and `best_practices_links_step_list` in `base/init/agent_steps.py`) | | "Shared checks" still means the base image's checks in `checks/`; the builders are shared between agents, not between images |
| The suite of fast tests that run without Docker | unit tests (suite directory `tests/unit/`) | "self-test", "selftest" (`host-test.sh`, suite headers, `tests/selftest/`) | "Unit tests" is the industry term, and dropping "selftest" stops it being confused with selfcheck |
| The suite that runs against real Docker | integration tests (`tests/integration/`, run only by `./host-test.sh` on the host) | "host checks" and "host tests" (the old `tests/host/` suite of `hNN-*.sh` files, which had an H-nn ID each) | "Integration tests" is the industry term |
| One story of an integration test, and its parts | scenario (one test function); step (one `with step("..."):` block, run in code order; the first failed step ends the scenario and is named) | The H-nn IDs (an "H-nn failed" report) | A scenario is named by its test function, never by an ID |
| The one command that runs every suite on the host | host run (`./host-test.sh`) | | Kept |
| The store of sandboxes, one record per sandbox, and the actions on it | registry (the store under the sbx config directory); registry entry (one record, the file `NAME.json` with `path` and `agent`); register and unregister (the actions) | The noun "registration"; the two-line `NAME` file with `SBX_DIR=` and `SBX_AGENT=` (`sbx-migrate-registry` converts it once) | Three roles, not synonyms: `registry_dir`, `read_entry`, `sbx-add` and `sbx-rm --unregister` |

## Names you type or see

| Concept | Term | Retired (where it was used) | Kept on purpose (why) |
|---|---|---|---|
| The command that clones the best-practices repo | `sbx-best-practices-clone` | `sbx-bundle-clone` (`base/bin/`, README, `MIGRATION.md`, test docs, the FAIL hint in the links check, host checks) | Keeps the `sbx-` prefix the image ownership check relies on |
| The clone path variable | `SBX_BEST_PRACTICES_DIR` | `SBX_BUNDLE_DIR` (`base/Dockerfile`, the clone command, an env check, README, host checks) | |
| The repo URL pin in `versions.env` | `BEST_PRACTICES_REPO_URL` | `BUNDLE_REPO_URL` (`versions.env`, `base/Dockerfile`, the clone command, an env check, README, test helpers) | |
| The selfcheck checks about the clone | `env-best-practices`, `no-best-practices-copy`, `claude-best-practices-links`, `cursor-best-practices-links` | `env-bundle`, `no-bundle-copy`, `claude-bundle-links`, `cursor-bundle-links` (the four check files and the inventory test) | The links checks now share their names with the init steps, like `state-dirs` |
| The check of the layout variables | `env-layout` | `env-state-paths`, `java-home` (`110_env_state_paths.py`, `130_java_home.py`) | |
| The state directory step and check | `state-dirs` | `state-folders` (`010_state_folders.py`, `030_state_folders.py`, inventory tests, README rows) | |
| The project directory check | `project-dir` | `project-folder` (`020_project_folder.py`, inventory tests) | |
| The image ownership checks | `image-root-owned`, `claude-image-root-owned`, `cursor-image-root-owned` | `wrappers-root-owned`, `claude-wrappers`, `cursor-wrappers` (they walk the image roots for root ownership and check no wrapper) | |
| Integration test files and fixtures | `test_first_run_and_relink.py`, `test_git_on_host_repo.py`, `test_refusal.py`, `tests/integration/support/best-practices/` | The shell files of the retired `tests/host/` suite: `h27-best-practices-clone-and-publish.sh`, `h06-git-on-host-repo.sh`, `h10-missing-dir-refused.sh`, `lib-best-practices.sh`, `tests/host/support/best-practices/`, and before them `h27-bundle-clone-and-publish.sh`, `h06-git-on-mac-repo.sh`, `h10-missing-folder-refused.sh`, `lib-bundle.sh`, `tests/host/support/bundle/` | |
| The run directory of a host run | run directory (`sbx-hosttest-...` under the temp base) | The step names of the old `host-test.sh` ("sbx unit tests in the host shell", "guard in the host shell"), "sbx self-test in the Mac shell", "guard in the Mac shell", "run folder" | |
| The pins of a tool that the installer installs | tool pin (`NAME_VERSION` with `NAME_SHA256_AMD64` and `NAME_SHA256_ARM64`, or one `MAVEN_SHA256`; our own sha256 of the release file; no Dockerfile `ARG`. An npm package has `NAME_VERSION` only, which npm checks against the registry's integrity hash) | The image pins of the JDK, uv, shellcheck and hadolint (`versions.env`, the base Dockerfile stages, the selfcheck) | `UBUNTU_IMAGE` stays on purpose as the one image pin |
| The path argument of `sbx-add NAME HOST_PATH` | `HOST_PATH` | | Kept: it names where the path lives, and users type it |

## Spelling

| Concept | Term | Retired (where it was used) | Kept on purpose (why) |
|---|---|---|---|
| English spelling | American: initialized, behavior | "initialised", "uninitialised" (`tests/guard/start.sh`, `tests/host/h34-selfcheck.sh`), "behaviour" (`tests/README.md`) | |
