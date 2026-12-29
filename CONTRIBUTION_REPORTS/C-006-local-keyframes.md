# C-006: Local images as keyframes

- **Commits:** bf1c5f2
- **Depends on:** C-004

## Problem
Keyframes had to be hosted first.

## Implementation
`{"file": ...}` is uploaded once through the files API. Only PNG, JPEG and WebP are accepted; the key is not sent to the upload link.

## Tests
two tests in `tests/test_sequence.py`. Full suite at 205aa98: 43 passed.

## Originality
The SDK and CLI already upload files. Only the use inside a sequence is new.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Upload steps follow SDK 0.1.0 and are untested against the service.

## Suggested pull request
**Use local image files as sequence keyframes**

Adds uploads to the keyframe step.
