# C-012: Upload keyframe pictures only from the sequence folder

- **Commit:** d373e3a
- **Depends on:** C-006, C-011

## Problem
`{"file": ...}` accepted absolute paths, `../` and symlinks, although the README said the picture sits beside the sequence file. A sequence file from someone else could upload any PNG, JPEG or WebP on the disk to a public URL. The URL is not sent to the file's author, so the exposure needs the user to share the output or the result.

## Implementation
The resolved path must be inside the sequence file's folder, or the run stops before any upload.

## Tests
`Render.test_pictures_outside_the_sequence_folder_are_not_uploaded` (failed before the fix). Full suite: 46 passed.

## Originality
A defect in C-006.

Searched this run: `git ls-remote` of upstream and the fetched upstream branches and PR heads (of those, only #9 and #10, this work, contain `tools/`). Not searched this run: public `cli`, `skills`, `imagine-js` and sibling repos, upstream issues and PR discussion (the run has no API access to upstream), forks, private repos.

## Limits
Anyone who relied on a path outside the folder has to copy the picture into it.

## Suggested pull request
**Keep keyframe uploads inside the sequence folder**

Submit with C-006, or as a follow-up to it.
