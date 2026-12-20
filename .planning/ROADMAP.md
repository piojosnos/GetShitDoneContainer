# Roadmap: GSD Agent Sandbox Containers

## Milestones

- ✅ **v1.0 Two-mount sandboxes**: Phases 1 to 5.2 (shipped 2026-11-12, tag `v1.0`)
- 🚧 **v2.0 Simple tooling**: Phases 6 to 11 (in progress; decisions in `.planning/research/v2-simple-tooling-decisions.md`)

## Phases

<details>
<summary>✅ v1.0 Two-mount sandboxes (Phases 1 to 5.2): SHIPPED 2026-11-12</summary>

- [x] Phase 1: Two-Mount Claude Sandbox (4/4 plans), completed 2026-10-04
- [x] Phase 1.1: Automated host tests (4/4 plans), completed 2026-10-04
- [x] Phase 1.2: Best-practices bundle baked into the image (stopgap) (6/6 plans), completed 2026-10-05
- [x] Phase 1.3: Shell script layout (6/6 plans), completed 2026-10-05
- [x] Phase 1.4: Test suite refactor (8/8 plans), completed 2026-10-06
- [x] Phase 1.5: Host test fixes (16/16 plans), completed 2026-10-08
- [x] Phase 2: Pinned Toolchain, GSD, and ccusage (9/9 plans), completed 2026-10-13
- [x] Phase 2.1: Shell diet (11/11 plans), completed 2026-10-16
- [x] Phase 2.2: Best-practices from git, editable from any sandbox (8/8 plans), completed 2026-10-26
- [x] Phase 3: Remembered Sandboxes and One-Command Upgrade (4/4 plans), completed 2026-11-07
- [x] Phase 4: Jump-In and Sandbox Housekeeping (5/5 plans), completed 2026-11-08
- [x] Phase 5: Migration, Docs, and Old-Layout Retirement (5/5 plans), completed 2026-11-08
- [x] Phase 5.2: Trust a company root certificate (3/3 plans), completed 2026-11-11

Full details: `.planning/milestones/v1.0-ROADMAP.md`

</details>

### 🚧 v2.0 Simple tooling (in progress)

**Milestone Goal:** Make the tests, and the tooling they test, simple: tests check our setup with real Docker and simple proxies, not other people's software.

Each phase depends on the one before. Docker does not run in the dev sandbox, so every criterion that needs Docker is proven by `./host-test.sh` on the host.

- [x] **Phase 6: Test diet**: the tests check only our setup, nothing waits for a person, and the guard self-test and every stand-in docker are gone (completed 2026-11-13)
- [x] **Phase 06.1: Cursor agent image** (INSERTED): a separate Cursor image; a sandbox picks Claude or Cursor when it is added (completed 2026-11-14)
- [x] **Phase 7: Separate test images**: a test run builds and checks its own image tags and never replaces the images the sandboxes run (completed 2026-11-14)
- [x] **Phase 8: In-image self-check**: `sbx-selfcheck` in the image checks the sandbox, replaces most host probes and doubles as the doctor (completed 2026-11-15)
- [x] **Phase 9: sbx-init replaces the start hooks**: the user runs `sbx-init` to sync GSD and link the bundle; a container start runs no hooks (completed 2026-11-17)
- [x] **Phase 09.1: Align vocabulary** (INSERTED): code, tests and docs use one set of terms; best-practices, never bundle (completed 2026-11-18)
- [x] **Phase 10: Host side to Python**: the host commands and host tests are Python run through `uv`, with one JSON registry file per sandbox (completed 2026-11-20)
- [x] **Phase 10.1: Practices generator** (INSERTED): the best-practices repo turns its agent-neutral masters into committed, per-agent output for Claude and Cursor (completed 2026-11-24)
- [x] **Phase 10.1.1: Agents link the generated practices** (INSERTED): Claude and Cursor sandboxes link their agent's generated practices, and the selfcheck proves it (completed 2026-11-25)
- [x] **Phase 10.1.2: Shared agent checks** (INSERTED): the Claude and Cursor selfcheck twins become one shared list of agent checks before the third agent arrives (completed 2026-11-25)
- [x] **Phase 10.1.3: Shared installer for the pinned tools** (INSERTED, experiment): one Python installer for the pinned tools, used by the image build and by a user install (completed 2026-12-04)
- [x] **Phase 10.1.3.1: Installer diet** (INSERTED, experiment): the installer keeps its behavior with less code: no retry, no manifest, a smaller test suite (completed 2026-12-04)
- [x] **Phase 10.1.4: Shared core for host and image** (INSERTED, experiment): one `sbx_core` package holds the code the host commands and the image programs share: one `versions.env` reader, one command plumbing (completed 2026-12-07)
- [x] **Phase 10.1.4.1: One layout for image and user install** (INSERTED, experiment): the image and a user install share one layout: three roots, one environment list, everything sbx owns under the prefix (completed 2026-12-14)
- [x] **Phase 10.1.5: Root installer for our code and GSD** (INSERTED, experiment): `sbx-install` runs as root on both layouts, puts our own code under the prefix from one list, and installs the npm packages and GSD into the prefix (completed 2026-12-19)
- [ ] **Phase 10.1.5.1: Agents and the user install through the installer** (INSERTED, experiment): Claude, ccusage and Cursor install through the installer with generated managed settings; a user install is `sudo sbx-install` then `sbx-init`, rerun on every workspace start
- [ ] **Phase 10.1.6: Proxy and the user-install selfcheck** (INSERTED, experiment): proxy and root certificate support in the installer; `SBX_MODE` selects the container-only mount check
- [ ] **Phase 10.1.7: User install proven in a vanilla Ubuntu container** (INSERTED, experiment): `host-test.sh` proves a user install on a vanilla Ubuntu container through a recreate cycle; go or no-go for the experiment
- [ ] **Phase 10.2: OpenCode agent image** (INSERTED): a third agent image with full skills and best-practices support; may split into more phases
- [ ] **Phase 11: CI widened**: GitHub runs the guard, builds the test images and runs the Linux-runnable checks on every PR push

## Phase Details

### Phase 6: Test diet

**Goal**: The test suite checks only our own setup and runs with nobody at the keyboard. The manual helpers, the checks of Claude, GSD, Docker and Maven Central behaviour, the guard self-test and every stand-in docker are deleted, and simple proxies cover what the helpers used to prove. Deletions only, no rewrite.
**Depends on**: Nothing in v2.0 (builds on v1.0 at tag `v1.0`)
**Requirements**: DIET-01, DIET-02, DIET-03, DIET-04, DIET-05
**Success Criteria** (what must be TRUE):
  1. `tests/host/manual/`, `tests/host/support/fake-claude-api.js`, `tests/selftest/guard/`, `tests/selftest/entrypoint/start-library.sh` and both stand-in `docker` scripts (the scripted fake and the fence) are gone; the sbx self-test refusal cases run with `DOCKER_HOST` pointing nowhere.
  2. No host check drives Claude or checks Claude, GSD, Docker or Maven Central behaviour: H-02, H-18, H-21 and H-24 are gone, H-00 is one preflight line in `host-test.sh`, H-11 is part of H-28, and H-13, H-15, H-16 and H-23 keep only the parts that check our setup.
  3. A host check plants a fake credentials file and a fake session file, and both are still there after a recreate and after `sbx-upgrade`; the same run shows `DISABLE_UPDATES` set, the managed settings present and the bundle links resolving.
  4. The guard asserts the managed deny entries and the one-FROM rule, and no longer carries the `sbx-rm` source-line rule or the three start rules H-20 covers.
  5. On the Mac, `./host-test.sh` runs from start to end without asking anything and passes; in the dev sandbox, the guard and the remaining self-tests pass.

**Plans**: 6/6 plans complete

Plans:
**Wave 1**
- [x] 06-01-PLAN.md: sbx self-test with no stand-in docker; refusal cases run with `DOCKER_HOST` pointing nowhere (wave 1)
- [x] 06-03-PLAN.md: `tests/host/lib-login.sh`; H-09 and H-29 plant and check fake credentials and session files (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 06-02-PLAN.md: guard gains the deny-entry and one-FROM rules, drops three start rules and the `sbx-rm` pin; guard self-test, `start-library.sh` and the entrypoint name cases go (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 06-04-PLAN.md: H-00 becomes a preflight; H-02, H-18, H-21, H-24 go; H-11 folds into H-28; H-13, H-15, H-16, H-23 trimmed (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 06-05-PLAN.md: `tests/host/manual/` and every pointer to it go (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 06-06-PLAN.md: dev-sandbox phase gate, then the Mac run of `./host-test.sh` (wave 5, checkpoint)

### Phase 06.1: Cursor agent image (INSERTED)

**Goal**: A sandbox can run Cursor instead of Claude, from its own image, so work can be spread over both subscriptions. Scrappy: few new tests; a login and a short run on the Mac are the gate.
**Depends on**: Phase 6
**Requirements**: TBD
**Success Criteria** (what must be TRUE):
  1. `build.sh` builds `sbx-cursor:local` from `cursor/Dockerfile` (FROM the base image) next to `sbx-claude:local`; the Cursor CLI is pinned in `versions.env` and installed by download, never piped to a shell. GSD, `sbx-gh-login` and `sbx-bundle-clone` move to the base image, so both agent images share them.
  2. `sbx-add NAME HOST_PATH [claude|cursor]` records the sandbox's agent (`claude` by default), Compose starts the matching image, and `sbx-shell` opens bash in both, where the user starts `claude` or `cursor-agent`.
  3. The Cursor login and settings live under `state/`, so they survive a recreate and `sbx-upgrade`.
  4. GSD is installed for Cursor in a Cursor sandbox, and existing Claude sandboxes work as before.
  5. On the Mac, a Cursor sandbox logs in, answers a prompt in its workspace, and `./host-test.sh` still passes.

**Plans**: 5/5 plans complete

Plans:
**Wave 1**
- [x] 06.1-01-PLAN.md: tracer; `SBX_AGENT=cursor` starts `sbx-cursor:local` built from the pinned, checksummed Cursor package; `sbx-add` takes `[claude|cursor]`; login under `state/cursor` (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 06.1-02-PLAN.md: GSD, `sbx-gh-login`, `sbx-bundle-clone` and the shared bundle linker move to `sbx-base`; Claude works as before (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 06.1-03-PLAN.md: Cursor start hooks (self-update off, GSD sync, bundle skills); guard and self-tests cover them (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 06.1-04-PLAN.md: list of bundle items that do not work in Cursor; README and test docs (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 06.1-05-PLAN.md: dev-sandbox suites, then the Mac gate with a Cursor login and one prompt (wave 5)

### Phase 7: Separate test images

**Goal**: A test run builds and checks its own images, so it never replaces the `sbx-base:local` and `sbx-claude:local` images the user's sandboxes run.
**Depends on**: Phase 6
**Requirements**: IMG-01, IMG-02
**Success Criteria** (what must be TRUE):
  1. `./host-test.sh` builds its own test image tags and runs every host check against them; the log names the test tags, and no host check names a `:local` tag.
  2. On the Mac, the image IDs of `sbx-base:local` and `sbx-claude:local` are the same before and after a full `./host-test.sh` run.
  3. `build.sh`, `sbx-upgrade` and the user's sandboxes still build and run the `:local` tags; only a test run uses the test tags.

**Plans**: 3/3 plans complete

Plans:
**Wave 1**
- [x] 07-01-PLAN.md: tracer; `SBX_IMAGE_TAG` (`local` or `test`, anything else refused) picks the tag in `bin/sbx-lib.sh`, `compose.yml` and `build.sh`; guard rule `compose_image_follows_agent_and_tag`; dockerless self-test group `image-tag.sh` (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 07-02-PLAN.md: tracer; `./host-test.sh` and `host_init` set `SBX_IMAGE_TAG=test`; every host check, the linter stand-ins and H-03 use the test images; guard rule `host_tests_never_name_the_local_tag` (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 07-03-PLAN.md: docs and comments, the dev-sandbox gate, then the Mac gate with the before and after `:local` image IDs (wave 3, checkpoint)

### Phase 8: In-image self-check

**Goal**: One command inside the image tells whether a sandbox is set up right, and the host run asks it instead of probing piece by piece. It doubles as the sandbox doctor: each failure comes with its fix.
**Depends on**: Phase 7
**Requirements**: CHECK-01, CHECK-02, CHECK-03, CHECK-04
**Success Criteria** (what must be TRUE):
  1. `sbx-selfcheck` prints one PASS or FAIL line per named check: the base image ships the runner and the shared checks, and each agent image adds its own checks file to a fixed folder the runner reads; there is no SKIP.
  2. In `./host-test.sh` on the Mac, one host check runs `sbx-selfcheck` with `docker exec` in a Claude and in a Cursor test sandbox and fails on any FAIL line or on a check count other than that agent's expected one; H-01, H-04, H-05, H-13, H-14, H-15, H-22 and H-30 are deleted, and H-06, H-12 and H-25 keep only the parts that need the Mac.
  3. `./host-test.sh` makes a throwaway root certificate with `openssl`, builds it into the test base image, and the self-check finds it in the system bundle and in Java `cacerts`; no certificate is committed.
  4. Each FAIL line carries a fix hint, with the Mac command when the fix is on the Mac; no skill wraps the self-check.

**Plans**: 13/13 plans complete

Plans:
**Wave 1**
- [x] 08-01-PLAN.md: the runner (tracer): `sbx-selfcheck`, its pytest harness pinned to 9.2.0, and the image wiring (wave 1)
- [x] 08-02-PLAN.md: host check H-34 in a Claude and a Cursor test sandbox, with the reused throwaway root certificate (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 08-03-PLAN.md: shared checks for the sandbox, user, git, environment, state and image paths (wave 2)
- [x] 08-04-PLAN.md: H-01, H-04, H-05, H-13, H-14, H-15, H-22 and H-30 deleted; H-06, H-12 and H-25 slimmed; docs (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 08-05-PLAN.md: shared checks for the toolchain (one line per tool), the versions records and the extra root certificates (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 08-06-PLAN.md: the Claude and Cursor checks files; check counts tied to H-34 (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 08-07-PLAN.md: dev-sandbox phase gate, then the Mac run of `./host-test.sh` (wave 5, checkpoint)

Gap closure, from the phase verification (the `no-root-owned-state` fix line cannot work in the sandbox) and the code review:

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 08-08-PLAN.md: the owner fix hint becomes a Mac command (tracer), unreadable folders are named instead of crashing, and the runner fails when no agent check ran

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 08-09-PLAN.md: `tool-bash` and `tool-keytool` (counts 41, 53, 51), and H-34 runs the owner fix round trip on real Docker

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 08-10-PLAN.md: the review's info findings: settings message, shape suffixes, type hints, loops instead of comprehensions

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 08-11-PLAN.md: dispositions recorded, the dev-sandbox gate, the Mac run (checkpoint), then CHECK-01 to CHECK-04 marked complete

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 08-12-PLAN.md: the two review warnings fixed (an unsearchable state folder and a malformed CHECK_LIST), the info findings deferred to Phase 10

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 08-13-PLAN.md: the last two review findings fixed (a check that returns no CheckResult, and one failing state entry no longer marks its whole folder)

### Phase 9: sbx-init replaces the start hooks

**Goal**: A container start only keeps the container alive. The user runs `sbx-init` to sync GSD and link the bundle and sees each step's result, so no entrypoint, hook, poll or wait sits between `up` and a usable shell.
**Depends on**: Phase 8
**Requirements**: INIT-01, INIT-02, INIT-03, INIT-04, INIT-05, INIT-06
**Success Criteria** (what must be TRUE):
  1. In a fresh sandbox, `sbx-init` syncs GSD and links the bundle and prints each step with OK or FAIL; a second run gives the same result, and a run started while another holds the lock stops without touching anything.
  2. A container start runs no hooks and no entrypoint: the container only sleeps, and the entrypoint, the start-hook runner, `start.d/`, the readiness poll, their guard rules and the entrypoint self-test are gone.
  3. `sbx-claude` and `sbx-cursor` in a container where init has not run fail at once with a message to run `sbx-init`; they neither wait nor run init. `claude` and `cursor-agent` are not on a plain shell's PATH.
  4. A user skill with the same name as a bundle skill is still there after `sbx-init`, which reports the clash as a FAIL; init removes only its own links into the bundle.
  5. After `sbx-init` on the Mac, every file in `state/claude` is owned by `sandbox`, not root, and `./host-test.sh` passes.

**Plans**: 14/14 plans complete

Plans:

**Wave 1**
- [x] 09-01-PLAN.md: `sbx-init` launcher and runner (tracer), run lock, init marker and the state folders step (wave 1)
- [x] 09-08-PLAN.md: the host lib owns the sandbox name rule; the readiness poll goes (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 09-02-PLAN.md: the GSD sync step for both agents and Cursor's static channel step (wave 2)
- [x] 09-03-PLAN.md: the state-owner step and one shared root-owned scan; the self-check stops tolerating root-owned GSD files (wave 2)
- [x] 09-04-PLAN.md: the best-practices links step that never touches a user skill, and the check without the list file (wave 2)
- [x] 09-05-PLAN.md: self-check `init-marker`, `claude-off-path` and `cursor-off-path`; counts 55 and 53 (wave 2)
- [x] 09-06-PLAN.md: `sbx-claude` and `sbx-cursor` refuse until init passed; `sbx-bundle-clone` runs `sbx-init`; `sbx-gh-login` precondition (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 09-07-PLAN.md: images without an entrypoint, `sbx-init` installed, agents in `/opt/sbx/agents/bin`, image roots, step inventory (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 09-09-PLAN.md: the entrypoint, start library, start hooks, bash linker and entrypoint self-test deleted; two new guard rules (wave 4)
- [x] 09-10-PLAN.md: `compose_up` and H-34 run `sbx-init`; H-12, H-17 and H-20 go; hook waits removed from H-28, H-29 and H-31 (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 09-11-PLAN.md: H-27 and H-16 rewritten for the first run and the clash rule; new H-35 for ownership and the lock (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 09-12-PLAN.md: README, MIGRATION, ZSCALER, the memory prompt and the test docs follow the new start (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 09-13-PLAN.md: dev-sandbox phase gate, then the Mac run of `./host-test.sh` (wave 7, checkpoint)

**Gap closure**
- [x] 09-14-PLAN.md: review warning fixes: an interrupted `sbx-init` stops the GSD installer, an incomplete clone folder gets its own fix, and H-27 and H-34 check login shells (checkpoint)

### Phase 09.1: Align vocabulary across code and docs (INSERTED)

**Goal**: Code, tests and docs use one set of terms. The user's rules and skills repo is called best-practices everywhere, never bundle, and any other inconsistent names the sweep finds are fixed.
**Requirements**: TBD (decisions D-01 to D-19 in 09.1-CONTEXT.md are the contract)
**Depends on**: Phase 9

**Plans**: 14/14 plans complete

Plans:
**Wave 1**
- [x] 09.1-01-PLAN.md: GLOSSARY.md drafted and linked from the README, then the blocking glossary checkpoint (wave 1, checkpoint)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 09.1-02-PLAN.md: the best-practices repo rule loses its sandbox details, on its own branch in that repo (wave 2)
- [x] 09.1-03-PLAN.md: the agreed glossary recorded; the clone command, its variable, the repo URL pin and the environment check renamed, with the MIGRATION note (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 09.1-04-PLAN.md: the best-practices links module, link and no-copy checks, host test library, H-27 and the fixture repo renamed; the guard's scan list follows (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 09.1-05-PLAN.md: "the host" in hints, scripts and tests; H-06 renamed (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 09.1-06-PLAN.md: directory, selfcheck side: `state-dirs` twin, `project-dir`, the selfcheck library and its tests (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 09.1-07-PLAN.md: directory, rest of the image: sbx-init, in-image commands, agent wrappers, agent files, Dockerfiles (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 09.1-08-PLAN.md: directory, host scripts and the sbx selftest (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 09.1-09-PLAN.md: directory, host tests and guard; H-10 renamed (wave 8)

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 09.1-10-PLAN.md: remaining pairs: `sbx-selfcheck` bug hint, image-root-owned checks, agent wrapper wording, `AGENT_CONFIG_DIR`, selftest and spelling (wave 9)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 09.1-11-PLAN.md: README, MIGRATION, ZSCALER, the memory prompt and the test docs follow the glossary (wave 10)

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 09.1-12-PLAN.md: live planning docs (PROJECT, open requirements, future roadmap text, two todos) (wave 11)

**Wave 12** *(blocked on Wave 11 completion)*
- [x] 09.1-13-PLAN.md: `.claude/CLAUDE.md` links the glossary and follows it (wave 12)

**Wave 13** *(blocked on Wave 12 completion)*
- [x] 09.1-14-PLAN.md: dev-sandbox gate, local PR branches, then the host run (wave 13, checkpoint)

### Phase 10: Host side to Python

**Goal**: Every host command and its tests are short Python run through `uv`, with one JSON registry file per sandbox. The command names stay, and the bash host scripts, the bash host tests and the last of the fake docker are gone.
**Depends on**: Phase 9
**Requirements**: HOST-01, HOST-02, HOST-03, HOST-04, HOST-05
**Success Criteria** (what must be TRUE):
  1. On a macOS host with only `brew install uv` added, every `bin/sbx-*` command, `build.sh` and `./host-test.sh` run under the same names as before; each is a two-line launcher into Python run through `uv`.
  2. `sbx-add` writes `~/.config/sbx/sandboxes/NAME.json` with `path` and `agent`, and every other command reads the sandbox from that file.
  3. `sbx-add` refuses a directory that is, holds or sits inside another sandbox's directory, also when it is given through a symlink or a `..` path, because both paths are resolved before they are compared.
  4. On the host, the pytest suite runs these scenarios for Claude and for Cursor: persistence across one `sbx-upgrade`, a failed upgrade that changes nothing, refusal, smoke (add, start, stop, shell, list, rm and git on a repo made on the host), isolation, first run and relink, init and selfcheck pass, init gives root-owned state back, and images match `versions.env`; a scenario stops at its first failed step and names it.
  5. No host logic is in bash (launchers only): no bash host script, bash host test or fake docker is left, and `./host-test.sh` passes on the host.
  6. The host tests are one shared harness run for each agent: the checks common to both agents are written once, and only a few small checks differ between Claude and Cursor.

**Plans**: 11/11 plans complete

Plans:
**Wave 1**
- [x] 10-01-PLAN.md: tracer; `sbx-list` and the new `sbx-migrate-registry` run through uv launchers on the JSON registry, Docker as a parameter; read-only host check on a copy of the real registry (wave 1, checkpoint)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10-02-PLAN.md: `sbx-add` with the overlap check that resolves both paths, and `sbx-start`, `sbx-stop`, `sbx-shell` in Python (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10-03-PLAN.md: `build.sh`, `sbx-upgrade`, `sbx-rm`, `sbx-fix-modes` in Python; `bin/sbx-lib.sh` and the bash unit harness go (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 10-04-PLAN.md: the guard in pytest (20 rules plus the launcher rule); the bash guard goes (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 10-05-PLAN.md: tracer; the integration harness, `./host-test.sh` in Python with a live log, the init and selfcheck scenario for both agents; host run (wave 5, checkpoint)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 10-06-PLAN.md: scenarios: persistence across one `sbx-upgrade`, failed upgrade, the two plain-Compose refusals, isolation (wave 6)

**Wave 7** *(blocked on Wave 6 completion)*
- [x] 10-07-PLAN.md: smoke scenarios: lifecycle, list, rm, shell through a pseudo-terminal, git on a host-made repo (wave 7)

**Wave 8** *(blocked on Wave 7 completion)*
- [x] 10-08-PLAN.md: scenarios: first run and relink, owner fix, images match `versions.env`; the pin digest test (wave 8)

**Wave 9** *(blocked on Wave 8 completion)*
- [x] 10-09-PLAN.md: `clean.sh` in Python; review of the old-check map; `tests/host/` goes; guard rule against host logic in shell (wave 9, checkpoint)

**Wave 10** *(blocked on Wave 9 completion)*
- [x] 10-10-PLAN.md: README, MIGRATION, ZSCALER, test docs, glossary; `.claude/CLAUDE.md` stack notes; the D-19 amendment of the criteria and HOST-04 (wave 10)

**Wave 11** *(blocked on Wave 10 completion)*
- [x] 10-11-PLAN.md: dev-sandbox phase gate, local PR branches, then the host run of `./host-test.sh` (wave 11, checkpoint)

### Phase 10.1: Practices generator (INSERTED)

**Goal:** The best-practices repo holds agent-neutral masters (`rules/`, `skills/`) and a small Python generator that reads them into a model and renders it through one Jinja template set per agent into committed output under `generated/claude/` and `generated/cursor/`. A drift check proves the output matches the masters, and an `update-practice` skill and the rewritten `best-practices.md` rule make an agent edit the masters and regenerate, never the output. Work happens in the best-practices repo only; sandboxes change nothing yet.
**Requirements**: TBD
**Depends on:** Phase 10
**Plans:** 5/5 plans complete

Plans:
**Wave 1**
- [x] 10.1-01-PLAN.md: package check (jinja2, pyyaml, pytest pins), then the tracer: rule masters to committed Claude and Cursor output through the reader, profiles and templates, with the drift check (wave 1, checkpoint)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1-02-PLAN.md: the strict rule dialect in the reader; golden Claude and Cursor rule output, YAML round trip, literal Jinja (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10.1-03-PLAN.md: skills end to end with extra files; stable layout, safe rewrite and a drift check that catches every difference (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 10.1-04-PLAN.md: agent-neutral masters and the rewritten practices rule; the `update-practice` skill, the README and the real-repo output tests (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 10.1-05-PLAN.md: phase gate and sandbox-repo fence; push go for `feat/practices-generator`, then push and PR against `main` only with it (wave 5, checkpoint)

### Phase 10.1.1: Agents link the generated practices (INSERTED)

**Goal:** The linker becomes agent-neutral: it links what `generated/<agent>/` holds into that agent's config directory (the rules folder whole, one link per skill), so Cursor gets rules for the first time and Claude moves its links from the masters to `generated/claude/` on the next `sbx-init`. The selfcheck and the integration scenario prove the links for both agents, and an attended Mac step shows Cursor lists the rules and skills.
**Requirements**: TBD
**Depends on:** Phase 10.1
**Plans:** 5/5 plans complete

Plans:

**Wave 1**
- [x] 10.1.1-01-PLAN.md: agent-neutral linker and check (tracer: both agents link `generated/<agent>/`, any link into the clone is init's own, fail closed without generated output); the integration fixture gains `generated/{claude,cursor}/` in the same plan (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1.1-02-PLAN.md: unit proof that Claude's old master links heal and a masters-only clone fails closed; `AGENT_NAME` pinned per agent (wave 2)
- [x] 10.1.1-03-PLAN.md: AgentSpec `rules_extension` replaces the flag; the first-run and relink scenarios work on the generated layout for both agents (wave 2)
- [x] 10.1.1-04-PLAN.md: README (generated links, migration checklist, Cursor rules, fix text), GLOSSARY terms, the attended step in the host checklist (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10.1.1-05-PLAN.md: dev-sandbox gate, local PR branches, then `./host-test.sh` and the attended step on the host (wave 3, checkpoint)

### Phase 10.1.2: Shared agent checks before the third agent (INSERTED)

**Goal:** The selfcheck files that Claude and Cursor repeat with only a different agent config directory, root list or flag become one shared list of agent checks, built from a small per-agent description. Each agent keeps only its truly specific checks, so the OpenCode image starts from the shared list instead of a third copy. Output stays the same; the check counts in H-34 do not change.
**Requirements**: TBD
**Depends on:** Phase 10.1.1
**Plans:** 4/4 plans complete

Plans:
**Wave 1**
- [x] 10.1.2-01-PLAN.md: tracer; `AgentDescription`, `agent_check_list` and one `030_agent_checks.py` per agent replace the 16 selfcheck twin files, Claude first, then Cursor; output unchanged (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1.2-02-PLAN.md: `gsd_sync_step_list` and `best_practices_links_step_list` behind two one-line step files per agent; init order unchanged (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10.1.2-03-PLAN.md: README selfcheck paragraph, GLOSSARY row, tests README catches (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 10.1.2-04-PLAN.md: dev-sandbox phase gate, local PR branches, then the host run of `./host-test.sh` (wave 4, checkpoint)

### Phase 10.1.3: Shared installer for the pinned tools (INSERTED)

**Goal:** One Python installer downloads, checksum-verifies and unpacks every pinned tool (Node, gh, JDK, Maven, uv, shellcheck, hadolint) into a prefix, and installs the system packages through apt. It is idempotent, and a rerun with new pins upgrades. The base Dockerfile calls it instead of its own `RUN` download steps, so the image and a user install share one install path. Image contents and versions stay the same.
**Requirements**: TBD
**Depends on:** Phase 10.1.2
**Plans:** 8/8 plans complete

Plans:
**Wave 1**
- [x] 10.1.3-01-PLAN.md: tracer; `sbx-install tools` installs the pinned Node from versions.env into a prefix end to end (package `sbx_install`, layout, manifest, Node sha256 pins, guard accepts the pin format) (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1.3-02-PLAN.md: rerun skips, new pin upgrades in place, cut runs redone; mismatch, cut download, retry, bad input, hostile archive, umask (wave 2)
- [x] 10.1.3-03-PLAN.md: `sbx-install apt` from `apt-packages.json`, as root or through sudo; the three command forms (wave 2)
- [x] 10.1.3-04-PLAN.md: selfcheck reads the version pins and finds JAVA_HOME and the image roots under `/opt/sbx` (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10.1.3-05-PLAN.md: bare binary and one-file shapes; the six other tools and their pins; spec, pin and reader parity; real install of all seven (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 10.1.3-06-PLAN.md: base Dockerfile cutover (bootstrap, `sbx-install apt`, one `sbx-install tools` RUN, PATH, JAVA_HOME, npm prefix, gh link); image pins gone; guard bans installer-pin ARGs (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 10.1.3-07-PLAN.md: README, ZSCALER.md, tests README and GLOSSARY follow the installer (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 10.1.3-08-PLAN.md: dev-sandbox phase gate, local PR branches against `exp/user-install`, then the host run of `./host-test.sh` (wave 6, checkpoint)

### Phase 10.1.3.1: Installer diet (INSERTED)

**Goal:** `sbx-install` does the same job for the image and a user install with clearly less code: the download retry goes, the manifest gives way to a version check, and the near-duplicate tests go. No behavior the image or the user install relies on changes.
**Why:** 10.1.3 added about 600 lines of real Python and as many test lines against about 80 Dockerfile lines removed. Most of it replaces what Docker gave for free (layer cache, atomic build, `COPY --from`), but a review found parts no decision asked for.
**Scope:** see `10.1.3.1-CONTEXT.md` (pre-seeded; the discussion stays short). The `cli.py` merge and the pin readers stay in 10.1.4.
**Requirements**: TBD
**Depends on:** Phase 10.1.3
**Plans:** 2/2 plans complete

Plans:
**Wave 1**
- [x] 10.1.3.1-01-PLAN.md: tracer; a rerun keeps a tool whose version command prints its pin (links first), the record file goes, the JDK version text holds its build; each download is tried once (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1.3.1-02-PLAN.md: the test short list (50 to 44 tests), the docs, and the dev-sandbox gate: seven installed, one moved pin reinstalls one tool, seven kept, line counts (wave 2)

### Phase 10.1.4: Shared core for host and image (INSERTED)

**Goal:** One package, `sbx_core`, at the repo root holds the code every sbx program needs, so the host commands in `sbx/` and the programs in the image (installer, `sbx-init`, selfcheck) stop keeping copies. `sbx_core/cli.py` holds the error classes, exit codes and `run_command`; `sbx_core/pins.py` holds the one `versions.env` reader. The host imports it from the checkout; the image copies it in.
**Carry-in from 10.1.3:** the three pin readers (`read_pins` in `sbx/build.py`, `base/selfcheck/pins.py`, the installer's own) and their parity test. This phase merges them into `sbx_core/pins.py` and drops the parity test.
**Carry-in from 10.1.3.1:** `base/install/sbx_install/cli.py` copies `sbx/cli.py`. This phase merges them into `sbx_core/cli.py`.
**Scope:** see `10.1.4-CONTEXT.md`. The layout itself is 10.1.4.1.
**Requirements**: TBD
**Depends on:** Phase 10.1.3.1
**Plans:** 4/4 plans complete

Plans:
**Wave 1**
- [x] 10.1.4-01-PLAN.md: tracer; `sbx_core` (cli, pins) and `sbx-install` on it end to end: its launcher finds the core in the image layout, the base image copies it in, same lines and exit codes, no catch-all; the core's own tests (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 10.1.4-02-PLAN.md: `sbx-selfcheck` reads the pins through `sbx_core` (missing file still means no pins), its launcher finds the core, `/usr/local/lib/sbx-core` is a base root (wave 2)
- [x] 10.1.4-03-PLAN.md: the host commands run on `sbx_core`; `REPO_DIR` moves to `sbx/repo.py`, `sbx/cli.py` and `build.sh`'s reader go; the guard reads the core (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 10.1.4-04-PLAN.md: docs (and `.claude/CLAUDE.md` on its own branch), the dev-sandbox gate (no second copy), then `./host-test.sh` on the host (wave 3, checkpoint)

### Phase 10.1.4.1: One layout for image and user install (INSERTED)

**Goal:** The image and a user install share one layout with three configurable roots: `SBX_PREFIX` (tools and our own code; `/opt/sbx` in the image, `~/.sbx` for a user install), `SBX_STATE_DIR` (what the agents write) and `SBX_BEST_PRACTICES_DIR` (the practices clone). `sbx_core/layout.py` is the one list of paths and environment variables; the installer writes it as `<prefix>/etc/sbx-env.sh`, which the shells, the agent launcher and the Dockerfile `RUN` steps load. Everything sbx owns moves under the prefix, and `sbx-init` runs on either layout.
**Scope:** see `10.1.4.1-CONTEXT.md`. One phase, four PRs in order: core move, layout module, move under the prefix, `sbx-init` outside the container.
**Requirements**: TBD
**Depends on:** Phase 10.1.4
**Plans:** 11/11 plans complete

Plans:
**Step 0, PR `chore/core-move`**
- [x] 10.1.4.1-01-PLAN.md: tracer; the modules init and selfcheck share and the path helpers move into `sbx_core`, `sbx-init` finds the core; their tests move to `tests/unit/core` in a second commit (wave 1)
- [x] 10.1.4.1-02-PLAN.md: docs, dev-sandbox gate (same test count), host run, PR after the go (wave 2, checkpoint)

**Step a, PR `chore/layout-module`** *(after step 0's PR merged)*
- [x] 10.1.4.1-03-PLAN.md: tracer; `sbx_core/layout.py`, the installer writes `<prefix>/etc/sbx-env.sh` (root options, URL pin, `--image`), the Dockerfiles set only the roots and `BASH_ENV`, the env guard (wave 3)
- [x] 10.1.4.1-04-PLAN.md: `sbx-init` reads the layout and refuses without it, marker and lock in HOME, one state dir list; `sbx-run-agent` loads the env file (wave 4)
- [x] 10.1.4.1-05-PLAN.md: agent descriptions relative to the roots; agent libraries in their own directory; init borrows nothing from the selfcheck (wave 5)
- [x] 10.1.4.1-06-PLAN.md: check `env-layout` compares the whole list, 120 keeps the pin, 130 goes; every check on the layout; `paths.py` deleted (wave 6)
- [x] 10.1.4.1-07-PLAN.md: docs, dev-sandbox gate, host run, PR after the go (wave 7, checkpoint)

**Step b, PR `chore/layout-prefix`** *(after step a's PR merged)*
- [x] 10.1.4.1-08-PLAN.md: tracer; everything sbx owns under the prefix in `layout.py` and the images; image roots are the prefix; the host reads through `SBX_PREFIX` (wave 8)
- [x] 10.1.4.1-09-PLAN.md: comments and docs, dev-sandbox gate, host run, PR after the go (wave 9, checkpoint)

**Step c, PR `chore/layout-init-anywhere`** *(after step b's PR merged)*
- [x] 10.1.4.1-10-PLAN.md: tracer; `sbx-init` makes the home links and never deletes a real directory, runs on a temp layout; images drop their links; `state-owner` for the running user (wave 10)
- [x] 10.1.4.1-11-PLAN.md: docs, `.claude/CLAUDE.md` on its own branch, dev-sandbox gate, host run, PRs after the go, planning close (wave 11, checkpoint)

### Phase 10.1.5: Root installer for our code and GSD (INSERTED)

**Goal:** `sbx-install` runs as root on both layouts (the Docker build, and `sudo` on a vanilla Ubuntu), so everything it installs is root-owned and the agent, running as the user, cannot change it. It puts our own code (`sbx_core`, `sbx-init`, the selfcheck, the commands, the agent files) under the prefix from one source-to-target list, which the Dockerfiles call instead of their `COPY` blocks. The npm packages and GSD install into `<prefix>/tools/<name>`, and the `NPM_CONFIG_PREFIX` stopgap goes.
**Carry-in from 10.1.3:** the `NPM_CONFIG_PREFIX=/usr/local` stopgap (D-13).
**Backfill:** what earlier phases built for a user-owned prefix (the installer's own `sudo` for apt, the `~/.sbx` default, the docs) moves to the root model in the first PR.
**Scope:** see `10.1.5-CONTEXT.md`. One phase, three PRs in order: root model, our code through the installer, npm packages and GSD.
**Requirements**: TBD
**Depends on:** Phase 10.1.4.1
**Plans:** 11/11 plans complete

Plans:
**PR 0, `chore/root-installer`**
- [x] 10.1.5-01-PLAN.md: tracer; `sbx-install` runs as root only (injected check), `/opt/sbx` default, state and clone under the `SUDO_USER` home, apt without its own sudo, one umask for the run (wave 1)
- [x] 10.1.5-02-PLAN.md: docs backfill, dev-sandbox gate, host run, PR after the go (wave 2, checkpoint)

**PR a, `chore/installer-places-our-code`** *(after PR 0 merged)*
- [x] 10.1.5-03-PLAN.md: PR 0 merged checkpoint; tracer; `sbx-install code` places our files from one list (`code_list.py`), compiled, launchers linked; layout target properties; launcher finds the core in a checkout (wave 3, checkpoint)
- [x] 10.1.5-04-PLAN.md: refusals (links, no match, syntax error), completeness against git, rerun prune outside the shared dirs, `.dockerignore` (wave 4)
- [x] 10.1.5-05-PLAN.md: one versions-line renderer in `sbx_core`; the installer writes the pin record, the versions line and the two `/etc/bash.bashrc` lines (wave 5)
- [x] 10.1.5-06-PLAN.md: Dockerfiles run the installer from bind-mounted source and copy none of our code; guard and placement tests on the list (wave 6)
- [x] 10.1.5-07-PLAN.md: docs, dev-sandbox gate, host run, PR after the go (wave 7, checkpoint)

**PR b, `chore/npm-packages-in-prefix`** *(after PR a merged)*
- [x] 10.1.5-08-PLAN.md: PR a merged checkpoint; tracer; the `NPM` tool kind with the real npm against a local registry, its own npm config, a throwaway home (wave 8, checkpoint)
- [x] 10.1.5-09-PLAN.md: GSD through the installer, `NPM_CONFIG_GLOBALCONFIG` replaces `NPM_CONFIG_PREFIX`, the CA `npmrc` under the prefix, the Claude npm bridge, in one commit; a real install proves the spec (wave 9)
- [x] 10.1.5-10-PLAN.md: docs, dev-sandbox gate, host run and a manual `SBX_CA_CERT` build, PR after the go (wave 10, checkpoint)

**Close**
- [x] 10.1.5-11-PLAN.md: `.claude/CLAUDE.md` on its own branch and PR after the go; planning close (wave 11, checkpoint)

### Phase 10.1.5.1: Agents and the user install through the installer (INSERTED)

**Goal:** Claude Code, ccusage and the Cursor agent install through the installer into the prefix, so the agent Dockerfiles call it too. Each `--agent` run adds an agent, so both can live on one machine, and `sbx-env.sh` lists every installed agent. A user install is two commands, `sudo sbx-install --agent NAME --versions versions.env` then `sbx-init`, rerun on every workspace start: the rerun restores what a restart wiped (system packages) and upgrades on new pins, while the state survives.
**Carry-in from 10.1.4.1:** `claude/managed-settings.json` hard-codes the practices clone and the Claude state folder; the installer generates it from `sbx_core/layout.py` and writes it to `/etc/claude-code/` on both layouts.
**Carry-in from 10.1.5:** with Claude and Cursor in one prefix, each agent's versions check fails; it must accept the other agent's line. The code step's prune skips `bin` and `lib/sbx-agents`, so a file dropped from our code stays there on a rerun until the prefix is installed fresh. The `/etc/bash.bashrc` load line names `$SBX_PREFIX`, which nothing sets before that file runs, so on a direct install every interactive shell fails to load `sbx-env.sh`; the installer must write the real prefix path.
**Rename:** "user install" becomes "direct install" (installed directly on a Linux machine with `sudo`, no container) in GLOSSARY, README, the tests, and the roadmap entries of 10.1.5.1 to 10.1.7. The branch `exp/user-install` keeps its name.
**Open question for the discussion:** does a workspace restart really wipe `/opt` and the system packages? Check on the real workspace (`sudo touch /opt/sbx-probe`, restart, `ls -l /opt/sbx-probe`). If the file survives, the install runs once plus a rerun on new pins: no workspace-start hook, and 10.1.7 tests a plain rerun instead of a recreate cycle.
**Scope:** see `10.1.5-CONTEXT.md` (decisions for both phases); the discussion stays short. Two PRs in order: agents, user install.
**Requirements**: TBD
**Depends on:** Phase 10.1.5
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd-discuss-phase 10.1.5.1 to confirm the scope)

### Phase 10.1.6: Proxy and the user-install selfcheck (INSERTED)

**Goal:** Behind a proxy, the installer honours `HTTPS_PROXY` and wires `SBX_CA_CERT` into the system store, Node, Java, pip and uv. `SBX_MODE` (`image` or `user`) selects the one container-only selfcheck (the mount); the root-ownership checks hold on both layouts, since `sbx-install` runs as root on both. A user install gets a prerequisites check instead.
**Requirements**: TBD
**Depends on:** Phase 10.1.5.1
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd-discuss-phase 10.1.6 to scope it)

### Phase 10.1.7: User install proven in a vanilla Ubuntu container (INSERTED)

**Goal:** `host-test.sh` gains a scenario on a vanilla Ubuntu container that stands in for a Coder workspace: a non-root user with sudo and home on a volume. It runs `sudo sbx-install` and `sbx-init`, recreates the container while keeping home, reruns both, proves the agent cannot write under `/opt/sbx`, and proves that state and tools survive; one run is on emulated amd64. The README documents the user install. The experiment ends here with a go or no-go for merging `exp/user-install` into main.
**Requirements**: TBD
**Depends on:** Phase 10.1.6
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd-discuss-phase 10.1.7 to scope it)

### Phase 10.2: OpenCode agent image with full skills and best-practices support (INSERTED)

**Goal:** An OpenCode agent image next to Claude and Cursor, with the same skills and best-practices support from the start, and its own selfcheck files. Its practices come from new OpenCode templates in the best-practices repo, rendered into `generated/opencode/`. This may become more than one phase; that is decided at discuss time.
**Requirements**: TBD
**Depends on:** Phase 10.1.7
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd-discuss-phase 10.2 to scope it)

### Phase 11: CI widened

**Goal**: GitHub runs every check that does not need the host on each PR push and shows the result on the PR. The host is left for what only Docker Desktop shows.
**Depends on**: Phase 10
**Requirements**: CI-01, CI-02
**Success Criteria** (what must be TRUE):
  1. Every push to a PR runs the guard on GitHub, and the PR shows it as a check; breaking a guard rule on a PR branch turns the check red, and fixing it turns it green.
  2. On GitHub, the same PR push builds the test images and runs the selfcheck and the Linux-runnable host checks against them, and the PR shows the result.
  3. Nothing CI runs touches the host or a sandbox: there is no git hook, and nothing the agent can edit is executed by the host.
  4. Each check CI runs still works the same way by hand, and `./host-test.sh` on the host still passes.

**Plans**: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 6 → 7 → 8 → 9 → 10 → 11

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 6. Test diet | v2.0 | 6/6 | Complete    | 2026-11-13 |
| 7. Separate test images | v2.0 | 3/3 | Complete    | 2026-11-14 |
| 8. In-image self-check | v2.0 | 13/13 | Complete    | 2026-11-15 |
| 9. sbx-init replaces the start hooks | v2.0 | 14/14 | Complete    | 2026-11-17 |
| 10. Host side to Python | v2.0 | 11/11 | Complete    | 2026-11-20 |
| 10.1. Practices generator | v2.0 | 5/5 | Complete    | 2026-11-24 |
| 10.1.1. Agents link the generated practices | v2.0 | 5/5 | Complete    | 2026-11-25 |
| 10.1.2. Shared agent checks | v2.0 | 4/4 | Complete    | 2026-11-25 |
| 10.1.3. Shared installer for the pinned tools | v2.0 | 8/8 | Complete    | 2026-12-04 |
| 10.1.3.1. Installer diet | v2.0 | 2/2 | Complete    | 2026-12-04 |
| 10.1.4. Shared core for host and image | v2.0 | 4/4 | Complete    | 2026-12-07 |
| 10.1.4.1. One layout for image and user install | v2.0 | 11/11 | Complete    | 2026-12-14 |
| 10.1.5. Root installer for our code and GSD | v2.0 | 11/11 | Complete    | 2026-12-19 |
| 10.1.5.1. Agents and the user install through the installer | v2.0 | 0/TBD | Not started | - |
| 10.1.6. Proxy and the user-install selfcheck | v2.0 | 0/TBD | Not started | - |
| 10.1.7. User install proven in a vanilla Ubuntu container | v2.0 | 0/TBD | Not started | - |
| 10.2. OpenCode agent image | v2.0 | 0/TBD | Not started | - |
| 11. CI widened | v2.0 | 0/TBD | Not started | - |

## Backlog

### Phase 999.3: More tools in the image (BACKLOG)

**Goal:** The image grows the tools real projects ask for, each pinned in `versions.env` like the rest, so an agent can build in the sandbox what today only builds on the host.
**Source phase:** 05 (the RadioPractice migration)
**Deferred at:** 2026-11-08
**First request:** audio for RadioPractice. Its MP3s need `ffmpeg` and Piper (`pip install piper-tts`). The project's `.venv` is the host's and does not run in the container, so Piper needs its own Python environment there.
**Options:**
- [ ] Bake `ffmpeg` and `piper-tts` into the image, pinned; Piper in its own venv under the image home so it never clashes with a project's `.venv`.
- [ ] Keep `sbx-claude` small and add an opt-in tool layer (a second image or a build option) for heavy or project-specific tools.
- [ ] Gather other missing tools before planning, so one phase covers them together.

### Phase 999.4: Split the integration scenario helpers (BACKLOG)

**Goal:** `tests/integration/scenario_helpers.py` (528 lines) holds one topic per file again, so a scenario author finds a helper by its kind.
**Source:** review of PR #80 (step a of 10.1.4.1)
**Deferred at:** 2026-12-12
**Why:** it mixes three topics: running commands (`run_timeout`, `run_streamed`, process groups), Docker calls (`docker_exec`, `inspect_container`, ...) and throwaway sandboxes. The other long files were reviewed and left as they are (one topic each).
**Options:**
- [ ] Move the Docker calls into `tests/integration/docker_helpers.py`; keep the command runners and `step()` in `scenario_helpers.py`.
- [ ] Also move the throwaway sandboxes into their own module if they keep growing.
