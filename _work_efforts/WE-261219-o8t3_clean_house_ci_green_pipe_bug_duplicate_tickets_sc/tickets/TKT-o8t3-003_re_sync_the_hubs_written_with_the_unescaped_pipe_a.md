---
id: TKT-o8t3-003
title: "Re-sync the hubs written with the unescaped pipe and confirm MD056 goes from 58 to 0"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Re-sync the hubs written with the unescaped pipe and confirm MD056 goes from 58 to 0

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- Every hub whose Tickets table carries an unescaped alias pipe is rewritten by `pyrite we sync`, not by hand. Nine on main, plus this work effort's own hub.
- The only changes in each hub are the escaped pipes in the Tickets table and `last_updated`. Any other drift that sync corrects is listed in the notes below.
- markdownlint MD056 over the whole repo: 58 before, 0 after, measured with the CI's linter version (markdownlint-cli2 v0.15.0).

## Notes

Filled in when the ticket lands.
