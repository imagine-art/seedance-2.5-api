# C-015: Keep checking an upload that is still processing

- **Commit:** 0772a57
- **Depends on:** C-006

## Problem
The reference documents HTTP 500 from the upload status check as still processing. The tool reported a failed upload.

## Implementation
Transient errors are retried for up to 60 seconds.

## Tests
two tests in `tests/test_sequence.py`. Full suite after all four: 56 passed. A local end-to-end run with the repo's clips also passed.

## Originality
A defect in this work's own tool. Checked against the public API reference (https://platform.imagine.art/docs/llms.txt, read 2026-12-30) and the published SDK. No authenticated request was made.

## Limits
The service's real behaviour is unverified.

## Suggested pull request
**Keep checking an upload that is still processing**
