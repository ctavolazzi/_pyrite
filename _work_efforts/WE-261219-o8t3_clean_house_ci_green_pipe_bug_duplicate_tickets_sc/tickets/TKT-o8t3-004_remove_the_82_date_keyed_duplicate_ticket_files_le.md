---
id: TKT-o8t3-004
title: "Remove the 82 date-keyed duplicate ticket files left by the 2026-01-01 migration, after proving nothing unique is lost"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Remove the 82 date-keyed duplicate ticket files left by the 2026-01-01 migration, after proving nothing unique is lost

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- For each of the 82 pairs, a recorded comparison shows what the date-keyed twin holds that the suffix-keyed original does not. Anything unique is carried into the original before the twin is deleted.
- 82 files removed and 191 ticket files remain. `pyrite ticket list` shows no date-keyed ID in the 14 affected work efforts.
- No remaining reference in the repo points at a removed file.
- The 20 date-keyed tickets that have no twin (in 0b46, 2829, 862f, 5cc6, d5jr and ph2b) are untouched.

## Notes

Filled in when the ticket lands.
