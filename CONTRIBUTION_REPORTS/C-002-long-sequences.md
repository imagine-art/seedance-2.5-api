# C-002: Videos longer than 30 s

- **Commits:** fdb45ab
- **Depends on:** C-001

## Problem
One generation stops at 30 seconds.

## Implementation
`tools/sequence.py` chains segments through shared keyframes (`end_image_url`), with a spending cap, saved state and ffmpeg stitching.

## Tests
`tests/test_sequence.py`. Full suite at 205aa98: 43 passed.

## Originality
`skills/short-drama` describes multi-clip stories for an agent; upstream PR #6 resumes a single job. No script doing this was found. First/last-frame chaining is a known technique elsewhere.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Continuity across joins is unverified.

## Suggested pull request
**Make videos longer than 30 s by chaining keyframes**

Adds a resumable renderer with a spending cap. Tested against a local stand-in, not the paid API.
