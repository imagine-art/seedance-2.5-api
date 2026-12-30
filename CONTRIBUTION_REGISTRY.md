# Contribution registry

Check here before proposing anything. Add rows; do not rewrite history.

## Implemented

| ID | Feature | Found | Status | Originality and details |
|---|---|---|---|---|
| C-001 | Shot-list compiler | 2026-12-30 | Implemented (53b6db1) | [report](CONTRIBUTION_REPORTS/C-001-shot-lists.md) |
| C-002 | Videos longer than 30 s | 2026-12-30 | Implemented (fdb45ab) | [report](CONTRIBUTION_REPORTS/C-002-long-sequences.md) |
| C-003 | README/API drift guard and fixes | 2026-12-30 | Implemented (5e4cb9b, 948f828) | [report](CONTRIBUTION_REPORTS/C-003-drift-guard.md) |
| C-004 | Keyframes from prompts | 2026-12-30 | Implemented (29ee0f5) | [report](CONTRIBUTION_REPORTS/C-004-generated-keyframes.md) |
| C-005 | Renewed links must not bill twice | 2026-12-30 | Implemented (b449959) | [report](CONTRIBUTION_REPORTS/C-005-renewed-links.md) |
| C-006 | Local images as keyframes | 2026-12-30 | Implemented (bf1c5f2) | [report](CONTRIBUTION_REPORTS/C-006-local-keyframes.md) |
| C-007 | Recover unanswered submissions | 2026-12-30 | Implemented (1892e9d) | [report](CONTRIBUTION_REPORTS/C-007-history-recovery.md) |
| C-008 | Check other models' prices | 2026-12-30 | Implemented (ef94f9f) | [report](CONTRIBUTION_REPORTS/C-008-comparison-prices.md) |
| C-009 | Draft at a lower resolution | 2026-12-30 | Implemented (9914fac) | [report](CONTRIBUTION_REPORTS/C-009-draft-resolution.md) |
| C-010 | Report a damaged state file | 2026-12-30 | Implemented (4d1f86a) | [report](CONTRIBUTION_REPORTS/C-010-damaged-state.md) |
| C-011 | Price every segment with pending keyframes | 2026-12-30 | Implemented (16afb8f) | [report](CONTRIBUTION_REPORTS/C-011-pending-keyframe-price.md) |
| C-012 | Uploads only from the sequence folder | 2026-12-30 | Implemented (d373e3a) | [report](CONTRIBUTION_REPORTS/C-012-keyframe-folder.md) |
| - | Null `framing` in a prompt; endless unreadable status replies | 2026-12-30 | In `pull/9` (033621f, 0f8ead7), not from these runs | no report |
| C-013 | Valid request body on any console encoding | 2026-12-30 | Implemented (228dab2) | [report](CONTRIBUTION_REPORTS/C-013-portable-body.md) |
| C-014 | Show what is still to pay | 2026-12-30 | Implemented (3d29a02) | [report](CONTRIBUTION_REPORTS/C-014-still-to-pay.md) |
| C-015 | Keep checking an upload that is still processing | 2026-12-30 | Implemented (0772a57) | [report](CONTRIBUTION_REPORTS/C-015-upload-processing.md) |
| C-016 | Honour Retry-After while waiting | 2026-12-30 | Implemented (22e26c7) | [report](CONTRIBUTION_REPORTS/C-016-retry-after.md) |
| C-017 | Resume an unanswered submission by id | 2026-12-30 | Implemented (03b6507) | [report](CONTRIBUTION_REPORTS/C-017-adopt-by-id.md) |
| C-018 | Renew signed keyframe links | 2026-12-30 | Implemented (96f90ff) | [report](CONTRIBUTION_REPORTS/C-018-hour-long-links.md) |

## Rejected

| ID | Idea | Found | Reason |
|---|---|---|---|
| R-001 | Standalone input validator or price estimator | 2026-12-30 | Open imagine-js PRs #47 and #45 |
| R-002 | Save outputs to disk on its own | 2026-12-30 | imagine-js PR #42 |
| R-003 | Bounded polling and resume in quickstarts | 2026-12-30 | Upstream PR #6 |
| R-004 | Bash response validation | 2026-12-30 | Upstream PR #8 |

## Pending (not yet checked for originality unless said)

| ID | Idea | Priority | Status |
|---|---|---|---|
| P-001 | Verify paid paths against the real service | Critical | Blocked: needs the owner to run it |
| P-003 | Drift check for other claims about sibling models (for example durations) | Low to medium | Open |
| P-004 | Spending ledger: what one `--out` folder has been charged, from history credits | Medium | Open |
| P-005 | Turn a "Share a prompt" issue into a shot-list file | Low | Open |
| P-006 | Honour `Retry-After` while waiting for a segment | Low (upstream PR #6 does this for the quickstarts) | Open |
