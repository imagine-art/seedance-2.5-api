# Autonomous progress

## Current status
- Working branch: `zakaryaahm3d/continuous-innovations-6`, started from `-5` (36ce94a).
- **Do not add to** `-5` (`refs/pull/14/head`), `-4` (`pull/13`), `-2` (`pull/11`), `zakaryaahm3d/continuous-innovations` (`pull/10`) or `feat/seedance-tooling` (`pull/9`). Check the refs again before every push, as a separate step.
- `pull/9` (2e551e0) holds C-001 to C-018 without tracking files. The owner approved two pushes to it on 2026-12-30; each approval covered that push only.
- For new contributions, branch from `pull/9` and carry the tracking files over, so fix commits apply to it directly.
- The public API reference is at https://platform.imagine.art/docs/llms.txt: check assumptions against it.
- Last full run: 56 tests passed; `check_drift.py --live` in step.
- Empty runs in a row: 0 (the schedule turns off at 3).

## How to resume
1. Read this file, `CONTRIBUTION_REGISTRY.md` and `NEXT_TASKS.md`.
2. `git ls-remote https://github.com/imagine-art/seedance-2.5-api` and look for new PRs. If one has this branch's commit as its head, start a new branch instead of adding to it.
3. `python -m unittest discover -s tests` and `python tools/check_drift.py --live`.

## Preparing pull requests
These tracking files and `CONTRIBUTION_REPORTS/` are for this fork. Leave their commits out of pull requests: cherry-pick the contribution commits (each report lists them and what they depend on).

## Last completed
C-012, keyframe upload folder (first scheduled run; also C-011).

## Current task
None.

## Next
See `NEXT_TASKS.md`.

## Blockers
- No API key, so nothing paid has been run.
- Upstream issues and PR details cannot be read; scheduled runs have git access to upstream but no API access.
- Commits are signed with the cloud environment's key, so GitHub shows "Unverified".

## Schedule
A daily task, "Seedance fork contributions", runs at 02:37 Asia/Karachi (first run 2026-12-31). It builds at most two contributions per run and turns itself off after three runs in a row with nothing worth building.

## History
| When (PKT) | Done |
|---|---|
| 2026-12-30 early | C-001 to C-006 on `feat/seedance-tooling` |
| 2026-12-30 | C-007 to C-009 on the continuous branch; tracking files added |
| 2026-12-30 | C-010; scheduled task blocked |
| 2026-12-30 | Daily task approved by the owner and created |
| 2026-12-30 | First scheduled run: C-011 and C-012 on `zakaryaahm3d/continuous-innovations-2` |
| 2026-12-30 | `pull/11` appeared on `-2` during the run; moved to `-3` |
| 2026-12-30 | Owner asked for more: C-013 and C-014 on `-4` |
| 2026-12-30 | C-013 and C-014 added to `pull/9` at the owner's request |
| 2026-12-30 | Checked paid paths against the API reference without a key: C-015 to C-018 |
| 2026-12-30 | C-015 to C-018 added to `pull/9` at the owner's request |
