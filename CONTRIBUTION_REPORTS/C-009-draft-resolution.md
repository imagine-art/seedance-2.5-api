# C-009: Draft at a lower resolution

- **Commits:** 9914fac
- **Depends on:** C-002

## Problem
Trying a sequence cheaply meant editing the file.

## Implementation
`--resolution` on `plan` and `render` overrides the file.

## Tests
`Plan.test_resolution_can_be_overridden_for_a_draft`. Full suite at 205aa98: 43 passed.

## Originality
No equivalent found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
none known.

## Suggested pull request
**Draft a sequence at 480p before the final render**

A draft is a separate generation and will not match the final frame for frame.
