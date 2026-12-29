# C-010: Report a damaged state file

- **Commit:** 4d1f86a
- **Depends on:** C-002

## Problem
A `state.json` that parsed but had the wrong layout crashed `render` with a traceback.

## Implementation
`load_state` checks the layout and stops with a clear message before anything is submitted.

## Tests
`test_damaged_state_is_reported_and_nothing_is_submitted`. Full suite: 44 passed.

## Originality
A defect in C-002; no other work covers this file.

## Suggested pull request
**Report a damaged sequence state file clearly**

Submit together with C-002.
