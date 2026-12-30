# C-016: Honour Retry-After while waiting

- **Commit:** 22e26c7
- **Depends on:** C-002

## Problem
The reference asks callers to wait the Retry-After seconds after a 429.

## Implementation
The wait is the longer of Retry-After (capped at 2 minutes) and the usual back-off. Resolves P-006.

## Tests
one test in `tests/test_sequence.py`. Full suite after all four: 56 passed. A local end-to-end run with the repo's clips also passed.

## Originality
A defect in this work's own tool. Checked against the public API reference (https://platform.imagine.art/docs/llms.txt, read 2026-12-30) and the published SDK. No authenticated request was made.

## Limits
The service's real behaviour is unverified.

## Suggested pull request
**Honour Retry-After while waiting**
