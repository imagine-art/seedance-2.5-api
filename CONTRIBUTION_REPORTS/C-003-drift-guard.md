# C-003: README/API drift guard and fixes

- **Commits:** 5e4cb9b, 948f828
- **Depends on:** C-001

## Problem
README prices and inputs had fallen behind the API.

## Implementation
`tools/check_drift.py` compares prices, inputs and examples with the catalog; `.github/workflows/checks.yml` runs it, weekly against the live API.

## Tests
`tests/test_drift.py`. Full suite at 205aa98: 43 passed.

## Originality
No equivalent found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
Prices not compared with a real charge. The social preview image and repo description still show old values.

## Suggested pull request
**Update prices, document two inputs, and check for drift in CI**

Prices and inputs were read from `/v1/cost` and `/v1/models` on 2026-12-30. Please confirm prices against billing.
