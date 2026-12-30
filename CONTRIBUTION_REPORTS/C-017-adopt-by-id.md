# C-017: Resume an unanswered submission by id

- **Commit:** 03b6507
- **Depends on:** C-007, C-015

## Problem
The documented history list has no inputs, so the automatic match in C-007 cannot confirm a job, and there was no way to resume one found by hand.

## Implementation
Likely jobs are listed; `--adopt ID` records one after checking it exists and its model. Nothing is resubmitted.

## Tests
one test in `tests/test_sequence.py`. Full suite after all four: 56 passed. A local end-to-end run with the repo's clips also passed.

## Originality
A defect in this work's own tool. Checked against the public API reference (https://platform.imagine.art/docs/llms.txt, read 2026-12-30) and the published SDK. No authenticated request was made.

## Limits
The service's real behaviour is unverified.

## Suggested pull request
**Resume an unanswered submission by id**
