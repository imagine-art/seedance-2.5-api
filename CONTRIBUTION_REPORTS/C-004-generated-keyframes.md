# C-004: Keyframes from prompts

- **Commits:** 29ee0f5
- **Depends on:** C-002

## Problem
The sequence example only had placeholder image URLs.

## Implementation
A keyframe can be a prompt, optionally editing an earlier frame. `sequence.py keyframes` makes them for review.

## Tests
`tests/test_sequence.py`. Full suite at 205aa98: 43 passed.

## Originality
README and `curl.sh` make one start frame. Linked frames with a review step were not found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Image generation has only run against the stand-in.

## Suggested pull request
**Generate sequence keyframes from prompts**

Makes and links keyframes under the same spending cap and resume rules.
