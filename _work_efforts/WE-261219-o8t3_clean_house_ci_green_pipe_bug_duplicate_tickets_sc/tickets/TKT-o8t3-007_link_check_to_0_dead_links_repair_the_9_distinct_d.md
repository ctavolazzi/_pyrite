---
id: TKT-o8t3-007
title: "Link check to 0 dead links: repair the 9 distinct dead links CI reports"
status: pending
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Link check to 0 dead links: repair the 9 distinct dead links CI reports

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [ ] Not started

## Done when

Written before the work started.

- markdown-link-check with `.github/mlc_config.json` reports 0 dead links over every `*.md`, run the way the workflow runs it.
- Each of the 9 links is fixed at the source: the correct path, a live URL, or plain text where the target is gone or private. An ignore pattern is added only for an address that cannot resolve from CI by nature, such as loopback.
- No link that was alive before is dead after.

The 9, from CI run 42696516696:

1. `plugins/todoist/README.md`: api.todoist.com/rest/v2 (410)
2. `mcp-servers/dashboard/tests/debugger/DEVELOPMENT_PROCESS.md`: 127.0.0.1:8090/_/ (loopback)
3. Same file: 127.0.0.1:8090 (loopback)
4. `mcp-servers/dashboard/tests/TESTING_GUIDE.md`: a relative link into `_docs/20-29_development/architecture_category/` (400)
5. `docs/archive/_PYRITE_INTEGRATION_BRIEF.md`: github.com/empirica-ai/empirica (404)
6. `docs/archive/PHASE4_COMPLETE.md`: developer.todoist.com/rest/v1/ (404)
7. `WE-260730-tfxo` hub: github.com/ctavolazzi/sightglass (404)
8. `WE-260102-ph4e` FINAL_VERIFICATION_SUMMARY.md: a relative link to QUICK_START_TODOIST.md (400)
9. `WE-260102-ph4e` CRITICAL_SUBTASK_GAP.md: developer.todoist.com/rest/v1/ (404)

## Notes

Filled in when the ticket lands.
