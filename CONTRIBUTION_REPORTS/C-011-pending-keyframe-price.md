# C-011: Price every segment when keyframes are still to be made

- **Commit:** 16afb8f
- **Depends on:** C-002, C-004, C-006, C-007, C-009 (apply on top of 232b22b, the head of upstream `pull/10`; conflicts on `pull/9` alone)

## Problem
`plan` gave every pending keyframe the same stand-in URL and then merged identical request bodies. Two segments with the same shots between different keyframes were priced once: 705 credits shown where `keyframes` and `render` would charge 1,365. `--max-credits` still capped actual spending.

## Implementation
Each pending keyframe gets a stand-in built from the identity `keyframes` already uses (prompt and parent, or file contents). Equal pictures are still priced once, including repeated keyframe images, which `plan` used to count more than once. Saved identities in `state.json` are unchanged.

## Tests
`Plan.test_segments_between_different_pending_keyframes_are_each_priced`. Full suite: 45 passed. `check_drift.py --live` in step.

## Originality
A defect in C-002/C-004.

Searched this run: `git ls-remote` of upstream and the fetched upstream branches and PR heads (of those, only #9 and #10, this work, contain `tools/`). Not searched this run: public `cli`, `skills`, `imagine-js` and sibling repos, upstream issues and PR discussion (the run has no API access to upstream), forks, private repos.

## Limits
Prices come from the catalog; no paid run has been made.

## Suggested pull request
**Price every segment when keyframes are still to be made**

`plan` could show about half the real cost of a sequence whose segments share their shots.
