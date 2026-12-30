# C-018: Renew signed keyframe links

- **Commit:** 96f90ff
- **Depends on:** C-004, C-005

## Problem
With a private bucket, output links last one hour; keyframes were treated as fresh for 160 hours.

## Implementation
A link with a query string is renewed after 50 minutes, by a free status check.

## Tests
one test in `tests/test_sequence.py`. Full suite after all four: 56 passed. A local end-to-end run with the repo's clips also passed.

## Originality
A defect in this work's own tool. Checked against the public API reference (https://platform.imagine.art/docs/llms.txt, read 2026-12-30) and the published SDK. No authenticated request was made.

## Limits
The service's real behaviour is unverified.

## Suggested pull request
**Renew signed keyframe links**
