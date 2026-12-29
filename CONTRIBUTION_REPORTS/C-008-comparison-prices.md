# C-008: Check other models' prices

- **Commits:** ef94f9f
- **Depends on:** C-003

## Problem
Kling 4 and MiniMax H3 prices in the comparison table were not verified by anything.

## Implementation
The drift check also prices those rows from the live list.

## Tests
`test_other_models_in_the_comparison_are_checked`. Full suite at 205aa98: 43 passed.

## Originality
Extends C-003; no equivalent found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Magi 2 stays `being confirmed`; the list now has a price for it, which is the maintainer's call.

## Suggested pull request
**Check the comparison table's prices**

Submit with C-003.
