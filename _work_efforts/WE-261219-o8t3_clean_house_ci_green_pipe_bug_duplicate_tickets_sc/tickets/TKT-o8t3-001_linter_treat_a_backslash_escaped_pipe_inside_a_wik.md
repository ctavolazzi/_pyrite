---
id: TKT-o8t3-001
title: "Linter: treat a backslash-escaped pipe inside a wikilink as the alias separator, so escaped table links resolve"
status: completed
created: 2026-12-19T10:25:08.880Z
parent: WE-261219-o8t3
labels: ['clean-house']
---

# Linter: treat a backslash-escaped pipe inside a wikilink as the alias separator, so escaped table links resolve

Part of [[WE-261219-o8t3_index|WE-261219-o8t3]]

## Status

- [x] Done

## Done when

Written before the work started.

- Before the change, a fixture table row that links an existing ticket in the escaped form (target stem, backslash, pipe, alias) is reported as a broken wikilink by `tools/obsidian-linter`. Watched red first.
- After the change the same fixture reports no broken link, and the same form pointing at a missing target is still reported, so the check can still fail.
- No fixer rewrites the escaped pipe back to a bare pipe: a file holding an escaped table link is byte-identical after `--fix`.
- The four verify suites still pass, with check counts not lower than 25, 59, 57 and 5.

## Notes

Landed on 2026-12-19, in one commit with the work effort hub.

### What changed

- `tools/obsidian-linter/check.py`: a new `_is_table_row` helper. On a table row, `_check_wikilinks` now reads a backslash followed by a pipe inside a wikilink as the alias separator. The target is the text before the backslash and the alias is the text after the pipe, so an escaped table link resolves exactly as the bare-pipe form does. The message still quotes the link as written. Off a table row the text is parsed exactly as before. `_check_unlinked_references` needed no change: it already counted the whole escaped link as a link, so an id that is only its alias was never flagged. A new check now pins that.
- `tools/obsidian-linter/validate.py`: the same helper and the same rule in `_check_broken_wikilinks`. That method also collects the references the orphan check reads, so a file linked only from an escaped table link is no longer called orphaned.
- `tools/obsidian-linter/fix-obsidian-links.py`: three guards. The ticket link pass and the work effort link pass now hand back an escaped link on a table row unchanged, and give every other match exactly what the old replacement made of it. The Tickets table pass now passes a row that holds an escaped link through whole, before any of its cleanups.
- `tools/obsidian-linter/verify_escaped_pipe.py`: new, 42 checks. It builds fixture vaults in a temp directory, drives the real scripts through subprocess, counts a failed check instead of stopping at it, and exits 1 if any check failed, the same style as `verify_cli.py`.
- `docs/OPERATING-PROMPT.md`: section 3 now lists the new suite with its 42 checks. It is the only place that states the suites as a current fact. `tools/work-effort/README.md` lists only work effort suites and `tools/obsidian-linter/README.md` lists none, so neither changed.

### How a table row is detected

A table row is a line whose first non-blank character is a pipe, which is how every Tickets table the tools write is laid out. A row written without its leading pipe is not recognised, and nor is a table inside a blockquote. A line inside a code fence that starts with a pipe does count, because the linter does not skip code blocks when it checks wikilinks. All three scripts use the same rule, so the linter and the fixer agree about which links are table links.

### Off a table row nothing changes

Measured before the change, on a fixture with an escaped link to a modern ticket in a paragraph and escaped links to a date-keyed ticket and to a work effort in bullets: check.py reports all 3 as broken, validate.py names each target with a trailing backslash and calls both tickets orphaned, and fix-obsidian-links.py rewrites the date-keyed and work effort links to full paths with a bare pipe and leaves the modern one alone, because it only indexes date-keyed tickets. After the change the same fixture gives the same output, line for line, and four checks pin it. Not measured against Obsidian. Nothing here claims how Obsidian renders either form.

### What the fixers did, found by experiment

Before the change, on a hub whose tables held escaped links to a modern ticket, a date-keyed ticket, a missing ticket and a work effort, `lint.py --fix`, `check.py --fix`, `fix-all.py` and `fix-links.py` left the hub byte-identical. `fix-obsidian-links.py` rewrote all 4 rows. It cut the two modern ticket links at the escaped pipe and re-spaced them, so the backslash ended the target and the row gained a column. It turned the date-keyed link into a garbled cell that opens with three brackets and holds two full-path links, and it turned the work effort link into a full path with a spaced bare pipe. After the change all five fixers leave that hub byte-identical.

The shape of the fix: on a table row, every pass of `fix-obsidian-links.py` leaves an escaped-alias wikilink exactly as written, for modern ticket ids, date-keyed ticket ids and work effort links alike. A row that holds one is passed through whole, because the table pass re-joins a row it has split with new spacing, so nothing short of passing the row through keeps it byte-identical. Rows and links without an escaped pipe take exactly the old path, and the old damage to bare-pipe rows is measured as unchanged below. One side effect: on a row that holds both an escaped link and a bare-pipe link, the bare-pipe link is still rewritten to a full path by the link passes, but the table pass no longer re-spaces it.

### Measurements

- Verify suites, each before the change and after it: `python3 tools/work-effort/verify.py` 25 checks passed, then 25. `python3 tools/work-effort/verify_cli.py` 59 checks and 0 failed, then 59 and 0. `python3 tools/work-effort/verify_edge_cases.py` 57 and 0, then 57 and 0. `python3 tools/obsidian-linter/verify_readonly.py` 5 passed, then 5. Every run exited 0 and no count dropped.
- The new suite, `python3 tools/obsidian-linter/verify_escaped_pipe.py`: 42 checks, 0 failed, exit 0. The same file run from a scratch folder that holds copies of the linter scripts from main at 6b4a032: 42 checks, 13 failed, exit 1.
- The fixture behind the first Done when bullet, built and run by a scratch script. Before: check.py reported 4 broken wikilinks for the 4 escaped table links, 3 of them to files that exist, and validate.py reported the same 4, named each target with a trailing backslash and called both fixture tickets orphaned. After: each script reports 1 broken wikilink, the one whose target does not exist, validate.py names that target without the backslash, and no file is called orphaned.
- Check-only regression guard over the whole repo, the code before the change against the code after it on the same files: `PYTHONHASHSEED=0 python3 tools/obsidian-linter/lint.py --scope .` and the same with `--scope _work_efforts`. The hash seed is pinned because validate.py prints its orphans in set order. For scope `_work_efforts` the output is identical: check.py checked 328 files, 248 with issues, with 103 errors, 266 warnings and 385 info, and validate.py indexed 1308 files and found 213 issues, 22 errors, 12 warnings and 179 info. For scope `.` the check.py half dies with an UnboundLocalError on `file_stem` both times, and validate.py indexed 2204 files and found 557 issues, 123 errors, 70 warnings and 364 info both times. The diff is 6 lines. Four are line numbers in that traceback, each 26 higher because check.py grew by 26 lines. Two are validate.py suggestions for the 2 escaped table links already in the repo, which now name the target without a trailing backslash. Both links are still reported broken, because neither target exists: the one in `tools/work-effort/README.md` at line 68 names a ticket file cut short, and the one in `_work_efforts_backup_20260101_173549/00-09_meta/00_index/00.00_index.md` at line 21 is a relative path, which validate.py never resolves.
- Because check.py dies on scope `.`, a scratch harness calls its `lint_file` on each markdown file in turn and records a crash instead of stopping. Before and after: 591 files, 3 crashes, 2629 issues, and 0 lines of diff.
- The same guard again on the final tree, after this ticket file, the hub and section 3 of the operating prompt were edited and the hub was synced. Both scopes print exactly what the new code printed before those edits. main's linter, run from a scratch copy on the final tree, differs from this branch only in the same 6 lines, plus the scratch path in its traceback. The harness still counts 591 files, 3 crashes and 2629 issues, and differs from before in 1 line: an existing info finding in `docs/OPERATING-PROMPT.md` moved from line 160 to line 161, because the suite list gained a line. main's harness on the final tree matches this branch's exactly.
- `fix-obsidian-links.py` from main and from this branch, each run on its own copy of `_work_efforts` and of `_work_efforts_backup_20260101_173549`: both printed 208 files fixed with 3 ticket tables, and 94 files fixed with 0 tables, and `diff -r` of the two results printed 0 lines, once on the tree before this ticket's markdown edits and again on the final tree. Both rewrite the same 15 table lines across 5 hubs in `_work_efforts`. So the fixer's existing damage to bare-pipe table rows is unchanged. That damage is out of scope and was left alone.
- CI markdown lint replica, `run-lint.sh` from the scratch CI tools: main at 6b4a032 gives 590 files, 327 errors, 58 of them MD056. This branch before this ticket gives 599 files, 335 errors and 66 MD056. The 8 extra MD056 are the rows of this work effort's own hub, which the emitters still write with a bare pipe. After this ticket, on the final tree: 599 files, 335 errors and 66 MD056, and every error line is the same as before.

### Red and green, per check

Every check was watched red before it was trusted. Running the suite against main's code turned 13 red. Every other break was made in a scratch copy of the scripts, never in the repo, and `cmp` and `diff` against the repo copy showed that exactly the intended change had landed before each run. After the breaks the repo copy ran again: 42 checks, 0 failed.

- check.py resolves an escaped table link, 3 checks, one each for a modern ticket, a date-keyed ticket and a work effort: red on main's code, and red when check.py was made to raise on a table-row link.
- validate.py resolves an escaped table link, the same 3 kinds: red on main's code.
- No orphan for a ticket linked only from an escaped table link: red on main's code, and red when validate.py skipped table-row links or only the escaped ones.
- The escaped table prints the same report as its bare-pipe twin, one check per script: both red on main's code. The check.py one also went red when check.py skipped only escaped table links, when `_check_unlinked_references` stopped counting escaped links as links, and when check.py raised. The validate.py one also went red when validate.py skipped only escaped table links.
- check.py still reports an escaped table link to a missing file: green on main's code, which reports it too, and red when check.py skipped table-row links, skipped only the escaped ones, or raised.
- validate.py still reports it: red when validate.py skipped table-row links or only the escaped ones.
- validate.py names the missing target without the backslash: red on main's code and under both validate.py skips.
- The 4 off-table pins: the check.py pin went red when check.py applied the rule on every line, both validate.py pins went red when validate.py did, and the fixer pin went red when the fixer guard dropped its table-row condition, when the fixer never wrote, and when the suite pointed the fixers at a scope with no files.
- The unlinked id checks: the control went red when check.py was made never to flag an unlinked ticket id, and while it was red the two checks after it stayed green, which is what the control is for. Those two, a ticket id and a work effort id that are only the alias of an escaped table link, went red when `_check_unlinked_references` stopped counting escaped links as links, and when check.py raised.
- The 15 byte-identical checks, 3 per fixer. The 3 for `fix-obsidian-links.py` went red on main's code, when its row guard was switched off, and when it raised on a row holding an escaped link. Dropping only the ticket link guard turned the date-keyed one red, and dropping only the work effort link guard turned the work effort one red. The 3 for `check.py --fix` went red when its fix pass turned escaped pipes into bare ones and when check.py raised. The 3 for `fix-all.py` and the 3 for `lint.py --fix` went red when `fix-all.py` turned escaped pipes into bare ones, and the `lint.py --fix` ones also when check.py raised. The 3 for `fix-links.py` went red when it turned escaped pipes into bare ones.
- The 8 fixer controls, one per fixer that shows it does rewrite a hub, and three that show `fix-obsidian-links.py` rewrites the bare-pipe twin of each row: all 8 went red when the suite pointed every fixer at a scope with no files, and the 4 for `fix-obsidian-links.py` also went red when it never wrote. Under both breaks the byte-identical checks stayed green, which is why the controls are there.
- The two crash guards were tested by turning each off on top of a crash. With check.py raising and `completed()` returning True, 6 checks that had been red went green. With `fix-obsidian-links.py` raising and `ran_clean()` returning True, the whole suite passed, 42 checks and 0 failed. So both guards carry weight.

### Noticed and left alone

- check.py dies on `--scope .` with an UnboundLocalError on `file_stem` in `_check_frontmatter`, on 3 of 591 markdown files.
- `tools/work-effort/README.md` says `verify_cli.py` has 52 checks. It has 59.
- `tools/obsidian-linter/README.md` describes five tools and leaves out `fix-obsidian-links.py` and both verify suites.
- `fix-obsidian-links.py` still damages bare-pipe table rows, turns bare date-keyed ids into garbled links, picks another work effort's ticket when two work efforts share a date-keyed id, turns a hub's own heading into a link, and splits an escaped pipe in a title cell. A row without a leading pipe that holds an escaped link is still mangled, because it is not a table row by the rule above.
- `fix-links.py` decides whether a line is in a table the wrong way round, and `fix-all.py` does not look for tables at all, so either would write a bare-pipe alias into a table row when it links an unlinked id.
- validate.py never resolves a relative-path wikilink, its case check would crash on a case collision, and it prints orphans in set order.
- `lint.py --fix` runs check.py read-only and leaves the fixing to `fix-all.py`.
- The linter checks wikilinks inside code spans and code fences.
- CI runs markdown lint, a link check and a structure check, and none of the verify suites, so it does not run the new one either.
