---
id: TKT-o8t3-002
title: "Escape the wikilink alias pipe in hub Tickets tables at both emit sites, with a check that fails on the old output"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Escape the wikilink alias pipe in hub Tickets tables at both emit sites, with a check that fails on the old output

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- `format_index_file` in `plugins/helpers.py` and `cmd_sync` in `tools/work-effort/create.py` both write the alias separator escaped inside the Tickets table.
- A new check in the verify suites fails against the old emitter. Reverting either site turns the suite red at that check, and the revert is confirmed to have landed before the result is trusted.
- markdownlint MD056 reports 0 errors on a freshly created hub and on a freshly synced hub, measured with the CI's linter version.
- `pyrite lint` on a freshly created work effort reports no broken wikilink for the table links. Depends on TKT-o8t3-001.

## Notes

Filled in when the ticket lands.
