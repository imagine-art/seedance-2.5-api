# C-014: What is still to pay

- **Commit:** 3d29a02
- **Depends on:** C-002, C-004, C-006, C-011 (applies on `pull/9` at 0f8ead7)

## Problem
After a partial run or an edit, the remaining cost appeared only in `render`, which submits as soon as it fits under `--max-credits`. `plan` always priced everything.

## Implementation
`plan --out DIR` reads `state.json` and prices only what has not been submitted. Unanswered submissions are counted as due and flagged. It writes nothing and sends nothing.

## Tests
`Render.test_plan_shows_what_is_still_to_pay`. Full suite: 51 passed.

## Originality
Specific to this tool's state file; related to P-004, which it does not replace (no history credits are read). Searched: `git ls-remote` and the fetched upstream branches and PR heads. The published `imagineart`, `@imagineartofficial/mcp` and SDK packages were looked at for the commands and types involved, not exhaustively. Not searched: public repos behind them, upstream issues and PR discussion, forks.

## Limits
Uses current prices, not what was charged. A failed job counts as due.

## Suggested pull request
**Show the remaining cost of a sequence before rendering**
