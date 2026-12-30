# C-005: Renewed links must not bill twice

- **Commits:** b449959
- **Depends on:** C-004

## Problem
Keyframe links last 166 hours; a renewed link would have made `render` pay for finished segments again.

## Implementation
Segments are identified by the generated keyframe, not its current URL.

## Tests
`test_expired_keyframe_links_are_renewed_without_paying_again`. Full suite at 205aa98: 43 passed.

## Originality
A defect in C-004 itself.

Searched: this repo and its history; upstream branches and PR refs; public `cli`, `skills`, `imagine-js` and sibling model repos; published SDK and MCP packages. Not searched: upstream issues (pages refuse automated reading), forks, private repos. "Not found" means not found in these places.

## Limits
none known.

## Suggested pull request
**Keep segments paid for once when links are renewed**

Fix for the keyframe workflow; submit together with C-004.
