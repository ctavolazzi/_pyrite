---
id: TKT-o8t3-005
title: "Untrack the 66 Playwright screenshots (13 MB) in .playwright-mcp and ignore the folder"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Untrack the 66 Playwright screenshots (13 MB) in .playwright-mcp and ignore the folder

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- `git ls-files .playwright-mcp` returns nothing and `.playwright-mcp/` is in `.gitignore`.
- No markdown link or image in the repo points into `.playwright-mcp/`. The devlog mentions are expected to be code spans, not links: confirm rather than assume.
- Nothing in the code reads from `.playwright-mcp/` as an input.

## Notes

Filled in when the ticket lands.
