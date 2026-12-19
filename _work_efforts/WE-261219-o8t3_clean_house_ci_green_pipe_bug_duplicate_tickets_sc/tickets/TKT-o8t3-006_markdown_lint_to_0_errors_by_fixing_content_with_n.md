---
id: TKT-o8t3-006
title: "Markdown lint to 0 errors by fixing content, with no rule disabled and no path ignored"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Markdown lint to 0 errors by fixing content, with no rule disabled and no path ignored

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- markdownlint-cli2 at the CI's version (v0.15.0, markdownlint v0.36.1) with the repo config reports 0 errors over `**/*.md`, node_modules excluded, exactly as the workflow runs it.
- `.markdownlint.json` and the workflow globs are unchanged: no rule disabled, no path ignored.
- For every file touched, the rendered HTML before and after is identical, except where the rule itself changes rendering (list numbering, heading punctuation). Those exceptions are listed in the notes below.

## Notes

Filled in when the ticket lands.
