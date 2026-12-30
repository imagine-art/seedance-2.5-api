# C-007: Recover unanswered submissions

- **Commits:** 1892e9d
- **Depends on:** C-002

## Problem
A lost submission response left the user to search their history, and a blind retry could bill twice.

## Implementation
The next run reads `/v1/generations` and adopts the job only on one exact, unclaimed, recent match. It never resubmits by itself.

## Tests
four tests in `tests/test_sequence.py` (recovery, doubtful matches, edited keyframe). Full suite at 205aa98: 43 passed.

## Originality
Upstream PR #6 advises checking the account by hand. `skills` PR #29 is agent instructions for reconciling batches. imagine-js PR #27 keeps a known ID. No code that recovers an unknown ID was found.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
The shape of history entries follows the SDK types and is unverified against the service.

## Suggested pull request
**Recover unanswered submissions from generation history**

Reads history before asking the user to decide. If history does not echo inputs as sent, behaviour is unchanged.
