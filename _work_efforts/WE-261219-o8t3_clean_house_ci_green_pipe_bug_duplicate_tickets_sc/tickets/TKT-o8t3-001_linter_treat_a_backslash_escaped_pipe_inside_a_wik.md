---
id: TKT-o8t3-001
title: "Linter: treat a backslash-escaped pipe inside a wikilink as the alias separator, so escaped table links resolve"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Linter: treat a backslash-escaped pipe inside a wikilink as the alias separator, so escaped table links resolve

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- Before the change, a fixture table row that links an existing ticket in the escaped form (target stem, backslash, pipe, alias) is reported as a broken wikilink by `tools/obsidian-linter`. Watched red first.
- After the change the same fixture reports no broken link, and the same form pointing at a missing target is still reported, so the check can still fail.
- No fixer rewrites the escaped pipe back to a bare pipe: a file holding an escaped table link is byte-identical after `--fix`.
- The four verify suites still pass, with check counts not lower than 25, 59, 57 and 5.

## Notes

Filled in when the ticket lands.
