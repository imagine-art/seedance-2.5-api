# C-013: A valid request body on any console encoding

- **Commit:** 228dab2
- **Depends on:** C-001 (applies on `pull/9` at 0f8ead7)

## Problem
With a legacy code page, such as Windows redirecting `shotlist.py` to `body.json`, an accented prompt was written as invalid UTF-8 and Japanese text crashed the tool, leaving an empty file. A shot list saved with a byte order mark was rejected.

## Implementation
The body is written with ASCII escapes, which is the same JSON. Input is read as `utf-8-sig`.

## Tests
`CommandLine.test_body_is_valid_utf8_under_a_legacy_code_page`. Full suite: 50 passed.

## Originality
A defect in C-001. Searched: `git ls-remote` and the fetched upstream branches and PR heads. The published `imagineart`, `@imagineartofficial/mcp` and SDK packages were looked at for the commands and types involved, not exhaustively. Not searched: public repos behind them, upstream issues and PR discussion, forks.

## Limits
Reproduced with `PYTHONIOENCODING=cp1252`, not on Windows. Windows PowerShell 5.1's `>` writes UTF-16 itself, which this does not change.

## Suggested pull request
**Write a valid shot-list request body on Windows**
