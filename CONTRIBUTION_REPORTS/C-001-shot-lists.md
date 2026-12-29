# C-001: Shot-list compiler

- **Commits:** 53b6db1
- **Depends on:** none

## Problem
Timestamps, total duration, prompt length and price were all worked out by hand.

## Implementation
`tools/shotlist.py` builds the request from a JSON shot list, validates it against a saved copy of the model catalog and prices it.

## Tests
`tests/test_shotlist.py`. Full suite at 205aa98: 43 passed.

## Originality
`skills` has agent instructions that write shot lists and the README has a prompt formula. No code that compiles them was found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Limits come from the public catalog; the request has not been sent to the paid endpoint.

## Suggested pull request
**Plan Seedance 2.5 shots and see the price before submitting**

Adds a dependency-free compiler from a JSON shot list to a validated request body and its credit cost. No API key is needed.
