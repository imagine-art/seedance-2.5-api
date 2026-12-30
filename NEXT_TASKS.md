# Next tasks

1. **P-001, real-service check (owner).** `python tools/shotlist.py examples/shotlists/train.json > body.json`, set `resolution` to `480P` and `duration` to 4, send it. 120 credits, about $0.36. Then confirm the charge, the history entry's `input` shape (C-007's automatic match depends on it; the reference shows none, hence C-017) and the upload steps (C-006).
2. Whether an unanswered submission is listed in history at once, and what a private-bucket link looks like (C-018 assumes a query string).
3. **P-004.** Read `credits` from `/v1/generations` for the IDs in `state.json`. Check originality against SDK `generations.list` first.
4. **P-003.** Only if a claim has actually drifted.

Do not add features just to add them. Paid paths that have never run for real are the main risk.
