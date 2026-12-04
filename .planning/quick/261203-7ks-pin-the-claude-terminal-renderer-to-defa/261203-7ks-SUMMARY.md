---
phase: quick-261203-7ks
plan: 01
subsystem: claude-image
tags: [claude-code, managed-settings, selfcheck, tui]
requires: []
provides:
  - "tui pinned to default in the Claude image's managed settings"
  - "claude-managed-settings check requires tui == default"
affects: [claude/managed-settings.json, claude/selfcheck/090_managed_settings.py, README.md]
key-files:
  modified:
    - claude/managed-settings.json
    - claude/selfcheck/090_managed_settings.py
    - claude/Dockerfile
    - tests/unit/selfcheck/test_claude_managed_settings.py
    - README.md
decisions:
  - "Extended the existing claude-managed-settings check; no check added, selfcheck count unchanged (Claude 55, Cursor 53)"
metrics:
  tasks: 2
  completed: 2026-12-03
status: complete
commits: 2
plan_head_before: 59e5193517ea7caa516bd40634faaddb0e1b1cda
plan_head_after: 6c4db81be3846530d5cd6dcc4c98f804b68706e6
actuals:
  tokens: 4000
  tasks: 2
  commits: 2
---

# Quick 261203-7ks: Pin the Claude terminal renderer to default

The Claude image's managed settings now carry `"tui": "default"`, and the `claude-managed-settings` check requires it, so no sandbox lands in the fullscreen renderer whose mouse capture breaks select-to-copy in macOS Terminal.

## Commits

| Task | Commit | Subject |
| ---- | ------ | ------- |
| 1 | f6a2710 | fix: pin the Claude terminal renderer to default |
| 2 | 6c4db81 | docs: describe the pinned Claude terminal renderer |

Nothing pushed. Both commits are on `fix/pin-claude-tui-default`.

## Red bites (TDD)

1. After the tests, before the check change:
   `test_managed_settings_result_fails_for_a_missing_or_other_tui` failed at `assert not unset_result.passed` (the check passed a file without `tui`). Seven other tests passed, including the repo-file test.
2. After the check change, before the setting:
   `test_the_repo_managed_settings_pass_the_check_with_the_image_paths` failed at `assert result.passed, result.detail` with detail `tui is None, expected default`. The tui test passed.

## Verification

- `uv run pytest tests/unit/init tests/unit/selfcheck tests/unit/sbx tests/guard -q`: 992 passed, 1 skipped (baseline 990 passed, 1 skipped; two new tests).
- Selfcheck count test untouched and passing.
- Source, tests and README are ASCII only; no dashes as punctuation in the README diff; no planning IDs in code or commit messages; no attribution lines in commit messages.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Comment line over 82 columns**
- **Found during:** Task 1 (pre-commit width check)
- **Issue:** The two-line comment above the `tui` check had a first line of 83 columns.
- **Fix:** Rewrapped it to two lines within 82 columns; amended the unpushed task commit (f6a2710).
- **Files modified:** claude/selfcheck/090_managed_settings.py

Otherwise none; the plan was executed as written.

## Known Stubs

None.

## Threat Flags

None.

## Host-side verification (for the user)

Docker is not available in the dev sandbox. On the host, from this feature checkout: run `./host-test.sh` and read `host-test.log` (every `sbx-selfcheck` line must PASS, including `claude-managed-settings ... pins tui to default`, 55 Claude checks); then `./bin/sbx-upgrade NAME`, `sbx-shell NAME`, `sbx-init`, `sbx-claude`, and drag-select text in macOS Terminal.

## Self-Check: PASSED

- FOUND: f6a2710 and 6c4db81 on `fix/pin-claude-tui-default`
- FOUND: all five modified files; working tree clean for `claude`, `tests`, `README.md`
