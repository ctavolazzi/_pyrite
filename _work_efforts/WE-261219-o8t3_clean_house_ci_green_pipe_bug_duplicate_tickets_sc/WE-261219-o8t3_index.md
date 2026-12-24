---
id: WE-261219-o8t3
title: "Clean house: CI green, pipe bug, duplicate tickets, screenshots"
status: active
created: 2026-12-19T10:25:08.880Z
last_updated: 2026-12-19T11:20:09.809Z
objective: "First docs/STRATEGY.md milestone (due 2026-11-08): CI green on 3 of 3 jobs, the hub-table pipe bug fixed, 82 duplicate ticket files and 13 MB of tracked screenshots removed."
labels: ['clean-house']
---

# Clean house: CI green, pipe bug, duplicate tickets, screenshots

## Objective

First docs/STRATEGY.md milestone (due 2026-11-08): CI green on 3 of 3 jobs, the hub-table pipe bug fixed, 82 duplicate ticket files and 13 MB of tracked screenshots removed.

## Description

Baseline measured 2026-12-19 on main at 6b4a032. Markdown Lint: 327 errors in 33 of 590 files (MD004 167, MD056 58, MD029 44, MD007 24, MD026 21, MD009 7, MD024 3, MD050 2, MD038 1). Link Check: 9 distinct dead links in 8 files. Validate Structure: passes. Ticket files: 273, of which 82 are date-keyed twins of suffix-keyed originals. Tracked screenshots: 66 PNG in .playwright-mcp. Verify suites: 25, 59, 57 and 5 checks, all green. Scope is exactly the milestone. Anything else found is filed, not fixed.

## Tickets

| Ticket | Title | Status |
|--------|-------|--------|
| [[TKT-o8t3-001_linter_treat_a_backslash_escaped_pipe_inside_a_wik|TKT-o8t3-001]] | Linter: treat a backslash-escaped pipe inside a wikilink as the alias separator, so escaped table links resolve | completed |
| [[TKT-o8t3-002_escape_the_wikilink_alias_pipe_in_hub_tickets_tabl|TKT-o8t3-002]] | Escape the wikilink alias pipe in hub Tickets tables at both emit sites, with a check that fails on the old output | pending |
| [[TKT-o8t3-003_re_sync_the_hubs_written_with_the_unescaped_pipe_a|TKT-o8t3-003]] | Re-sync the hubs written with the unescaped pipe and confirm MD056 goes from 58 to 0 | pending |
| [[TKT-o8t3-004_remove_the_82_date_keyed_duplicate_ticket_files_le|TKT-o8t3-004]] | Remove the 82 date-keyed duplicate ticket files left by the 2026-01-01 migration, after proving nothing unique is lost | pending |
| [[TKT-o8t3-005_untrack_the_66_playwright_screenshots_13_mb_in_pla|TKT-o8t3-005]] | Untrack the 66 Playwright screenshots (13 MB) in .playwright-mcp and ignore the folder | pending |
| [[TKT-o8t3-006_markdown_lint_to_0_errors_by_fixing_content_with_n|TKT-o8t3-006]] | Markdown lint to 0 errors by fixing content, with no rule disabled and no path ignored | pending |
| [[TKT-o8t3-007_link_check_to_0_dead_links_repair_the_9_distinct_d|TKT-o8t3-007]] | Link check to 0 dead links: repair the 9 distinct dead links CI reports | pending |
| [[TKT-o8t3-008_prove_all_3_ci_jobs_green_on_the_pull_request_and|TKT-o8t3-008]] | Prove all 3 CI jobs green on the pull request and record the run | pending |

## Progress

- Work effort created with 8 tickets
- The Tickets table above is the single record of per-ticket status

## Next Steps

1. Work the tickets above in order
2. Flip each ticket's `status` to completed as it lands
3. Set this work effort's `status` to completed when every ticket is done
