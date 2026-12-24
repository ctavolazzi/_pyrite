#!/usr/bin/env python3
r"""
Regression check: a wikilink whose alias pipe is escaped, on a table row.

WE-261219-o8t3, TKT-o8t3-001. Inside a markdown table a bare pipe ends the
cell, so a hub row written [[stem|ID]] has four cells instead of three. The
form a table row needs is [[stem\|ID]], backslash then pipe. Before this
ticket check.py and validate.py split that link on the first pipe, kept the
backslash in the target, and reported every such link as broken, and
fix-obsidian-links.py cut it in two at the escaped pipe.

On a table row the escaped pipe is now read as the alias separator. A table
row is a line whose first non-blank character is a pipe, which is how every
Tickets table the tools write is laid out. Off a table row nothing changes:
the escaped form keeps the backslash in its target, and the checks below pin
what the scripts printed and wrote for it before this ticket.

Every check builds a fixture vault in a temp directory and drives the real
scripts through subprocess. A failed check is counted rather than raised, so
a regression shows every check it breaks, and the run exits non-zero.

    python3 tools/obsidian-linter/verify_escaped_pipe.py
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LINTER = Path(__file__).resolve().parent
CHECK_PY = LINTER / "check.py"
VALIDATE_PY = LINTER / "validate.py"
LINT_PY = LINTER / "lint.py"
FIX_ALL_PY = LINTER / "fix-all.py"
FIX_LINKS_PY = LINTER / "fix-links.py"
FIX_OBSIDIAN_LINKS_PY = LINTER / "fix-obsidian-links.py"

FRONT = (
    "---\n"
    "id: WE-261219-fx01\n"
    'title: "Fixture"\n'
    "status: active\n"
    "created: 2026-12-19T00:00:00.000Z\n"
    "---\n"
    "\n"
    "# Fixture\n"
    "\n"
)

# One table per kind of link a hub holds. The fixture work effort always also
# holds a date-keyed ticket, because fix-obsidian-links.py only re-splits the
# rows of a hub whose work effort has one. Without it the modern and work
# effort rows would never reach the code that used to cut them in two.
ROWS = {
    "modern ticket": (
        "## Tickets\n"
        "\n"
        "| Ticket | Title | Status |\n"
        "|--------|-------|--------|\n"
        "| [[TKT-fx01-001_first_ticket\\|TKT-fx01-001]] | First ticket | pending |\n"
    ),
    "date-keyed ticket": (
        "## Tickets\n"
        "\n"
        "| Ticket | Title | Status |\n"
        "|--------|-------|--------|\n"
        "| [[TKT-261219-001_legacy_ticket\\|TKT-261219-001]] | Legacy ticket | pending |\n"
    ),
    "work effort": (
        "## Related\n"
        "\n"
        "| Work effort | Why |\n"
        "|-------------|-----|\n"
        "| [[WE-261219-fx02_index\\|WE-261219-fx02]] | sibling |\n"
    ),
}

# The links in ROWS, as they are written, and the targets they point at.
EXISTING = {
    "modern ticket": ("TKT-fx01-001_first_ticket\\|TKT-fx01-001", "TKT-fx01-001_first_ticket"),
    "date-keyed ticket": ("TKT-261219-001_legacy_ticket\\|TKT-261219-001", "TKT-261219-001_legacy_ticket"),
    "work effort": ("WE-261219-fx02_index\\|WE-261219-fx02", "WE-261219-fx02_index"),
}
MISSING = "TKT-fx01-009_missing_ticket\\|TKT-fx01-009"

# The hub the read-only checks run on: one escaped link of each kind to a file
# that exists, and one to a file that does not.
LINT_TABLE = (
    "## Tickets\n"
    "\n"
    "| Ticket | Title | Status |\n"
    "|--------|-------|--------|\n"
    "| [[TKT-fx01-001_first_ticket\\|TKT-fx01-001]] | First ticket | pending |\n"
    "| [[TKT-261219-001_legacy_ticket\\|TKT-261219-001]] | Legacy ticket | pending |\n"
    f"| [[{MISSING}]] | Missing ticket | pending |\n"
    "\n"
    "## Related\n"
    "\n"
    "| Work effort | Why |\n"
    "|-------------|-----|\n"
    "| [[WE-261219-fx02_index\\|WE-261219-fx02]] | sibling |\n"
)

# The same three links off a table row: in a paragraph and in bullets.
OUTSIDE = (
    "## Notes\n"
    "\n"
    "Outside a table: [[TKT-fx01-001_first_ticket\\|TKT-fx01-001]] in a paragraph.\n"
    "\n"
    "- In a bullet: [[TKT-261219-001_legacy_ticket\\|TKT-261219-001]]\n"
    "- A sibling: [[WE-261219-fx02_index\\|WE-261219-fx02]]\n"
)

# What fix-obsidian-links.py wrote for OUTSIDE on main at 6b4a032, before this
# ticket: the date-keyed and work effort links become full paths with a bare
# pipe, and the modern one is left alone because the fixer only indexes
# date-keyed tickets. Pinned so the table-row rule cannot leak off the table.
OUTSIDE_AFTER_FIX_OBSIDIAN_LINKS = (
    "## Notes\n"
    "\n"
    "Outside a table: [[TKT-fx01-001_first_ticket\\|TKT-fx01-001]] in a paragraph.\n"
    "\n"
    "- In a bullet: [[_work_efforts/WE-261219-fx01_fixture/tickets/TKT-261219-001_legacy_ticket|TKT-261219-001]]\n"
    "- A sibling: [[_work_efforts/WE-261219-fx02_other/WE-261219-fx02_index|WE-261219-fx02]]\n"
)

# The same ids with no link at all, for the control that proves check.py can
# see an unlinked id in this fixture.
BARE_IDS = (
    "## Tickets\n"
    "\n"
    "| Ticket | Title | Status |\n"
    "|--------|-------|--------|\n"
    "| TKT-fx01-001 | First ticket | pending |\n"
    "\n"
    "## Related\n"
    "\n"
    "| Work effort | Why |\n"
    "|-------------|-----|\n"
    "| WE-261219-fx02 | sibling |\n"
)
UNLINKED_TICKET = "Unlinked ticket reference: TKT-fx01-001"
UNLINKED_WE = "Unlinked work effort reference: WE-261219-fx02"

# One line every fixer rewrites: trailing spaces for check.py --fix and
# fix-all.py, an unlinked ticket id for fix-all.py and fix-links.py, and a
# bare-id work effort link for fix-obsidian-links.py. If a fixer leaves this
# unchanged it never touched the hub, and its byte-identical result below
# would prove nothing.
CONTROL_LINE = "Control: TKT-fx01-001 and [[WE-261219-fx02]] here.   \n\n"

# Every fixer catches its own exceptions per file and carries on, so one that
# crashed on the hub would leave it byte-identical and pass. These are the
# messages each prints when that happens.
FIXER_ERRORS = re.compile(r"Traceback|Error fixing|Error reading|Error writing|Cannot read|Cannot write")

checks = 0
failures = []


def check(condition, label):
    global checks
    checks += 1
    if condition:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label}")
        failures.append(label)


def run(script, *args, cwd=None):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def completed(result):
    """True when a run got to its own report instead of dying part way.

    A crash exits 1, the same as a run that found errors, so the exit code
    cannot tell them apart. Without this, every "is not reported" check would
    pass on a linter that crashed before reporting anything.
    """
    return result.returncode in (0, 1) and "Traceback" not in result.stderr


def ran_clean(result):
    return not FIXER_ERRORS.search(result.stdout + result.stderr)


def broken(link):
    """The message check.py and validate.py print for a broken wikilink."""
    return f"Broken wikilink: [[{link}]] - target not found"


def suggests(target):
    """validate.py's suggestion, which names the target as it was parsed."""
    return f"Check if '{target}' exists"


def orphaned(stem):
    return f"tickets/{stem}.md - File appears to be orphaned"


def same_report(escaped, bare):
    r"""True when two runs printed the same lines, once \| in the first is read as |.

    Sorted, because validate.py prints its orphans in set order, which moves
    with the hash seed from one run to the next.
    """
    return completed(escaped) and completed(bare) and (
        sorted(escaped.stdout.replace("\\|", "|").splitlines())
        == sorted(bare.stdout.splitlines())
    )


def ticket(ticket_id, title):
    return (
        "---\n"
        f"id: {ticket_id}\n"
        f'title: "{title}"\n'
        "status: pending\n"
        "created: 2026-12-19T00:00:00.000Z\n"
        "parent: WE-261219-fx01\n"
        "---\n"
        "\n"
        f"# {title}\n"
        "\n"
        "Part of [[_work_efforts/WE-261219-fx01_fixture/WE-261219-fx01_index|WE-261219-fx01]]\n"
    )


def build(root, hub_text):
    """Write a fresh fixture vault under root and return the path of its hub."""
    if root.exists():
        shutil.rmtree(root)
    folder = root / "_work_efforts" / "WE-261219-fx01_fixture"
    (folder / "tickets").mkdir(parents=True)
    (folder / "tickets" / "TKT-fx01-001_first_ticket.md").write_text(
        ticket("TKT-fx01-001", "First ticket"))
    (folder / "tickets" / "TKT-261219-001_legacy_ticket.md").write_text(
        ticket("TKT-261219-001", "Legacy ticket"))
    other = root / "_work_efforts" / "WE-261219-fx02_other"
    other.mkdir(parents=True)
    (other / "WE-261219-fx02_index.md").write_text(
        "---\n"
        "id: WE-261219-fx02\n"
        'title: "Other"\n'
        "status: active\n"
        "created: 2026-12-19T00:00:00.000Z\n"
        "---\n"
        "\n"
        "# Other\n"
    )
    hub = folder / "WE-261219-fx01_index.md"
    hub.write_text(hub_text)
    return hub


def lint(root):
    return run(CHECK_PY, str(root), "--scope", "_work_efforts")


def validate(root):
    return run(VALIDATE_PY, str(root), "--scope", "_work_efforts")


# lint.py takes no path, so it runs from inside the fixture.
FIXERS = {
    "lint.py --fix": lambda root: run(LINT_PY, "--scope", "_work_efforts", "--fix", cwd=root),
    "check.py --fix": lambda root: run(CHECK_PY, str(root), "--scope", "_work_efforts", "--fix"),
    "fix-all.py": lambda root: run(FIX_ALL_PY, str(root), "--scope", "_work_efforts"),
    "fix-links.py": lambda root: run(FIX_LINKS_PY, str(root), "--scope", "_work_efforts"),
    "fix-obsidian-links.py": lambda root: run(
        FIX_OBSIDIAN_LINKS_PY, "--root", str(root), "--scope", "_work_efforts"),
}


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "vault"

    build(root, FRONT + LINT_TABLE)
    escaped_check = lint(root)
    escaped_validate = validate(root)
    build(root, FRONT + LINT_TABLE.replace("\\|", "|"))
    bare_check = lint(root)
    bare_validate = validate(root)

    print("an escaped link on a table row resolves exactly like a bare one")
    for kind, (link, _) in EXISTING.items():
        check(
            completed(escaped_check) and broken(link) not in escaped_check.stdout,
            f"check.py resolves an escaped table link to a {kind}",
        )
    for kind, (link, _) in EXISTING.items():
        check(
            completed(escaped_validate) and broken(link) not in escaped_validate.stdout,
            f"validate.py resolves an escaped table link to a {kind}",
        )
    check(
        completed(escaped_validate)
        and orphaned("TKT-fx01-001_first_ticket") not in escaped_validate.stdout
        and orphaned("TKT-261219-001_legacy_ticket") not in escaped_validate.stdout,
        "validate.py counts an escaped table link as a reference, so neither linked ticket is called orphaned",
    )
    check(
        same_report(escaped_check, bare_check),
        "check.py prints the same report for the escaped table as for its bare-pipe twin",
    )
    check(
        same_report(escaped_validate, bare_validate),
        "validate.py prints the same report for the escaped table as for its bare-pipe twin",
    )

    print("an escaped table link to a missing file is still reported")
    check(
        broken(MISSING) in escaped_check.stdout,
        "check.py still reports an escaped table link whose target does not exist",
    )
    check(
        broken(MISSING) in escaped_validate.stdout,
        "validate.py still reports an escaped table link whose target does not exist",
    )
    check(
        suggests("TKT-fx01-009_missing_ticket") in escaped_validate.stdout,
        "validate.py names the missing target as the text before the backslash",
    )

    print("off a table row nothing changes from before this ticket")
    build(root, FRONT + OUTSIDE)
    outside_check = lint(root)
    outside_validate = validate(root)
    check(
        completed(outside_check)
        and all(broken(link) in outside_check.stdout for link, _ in EXISTING.values()),
        "check.py still reports all 3 escaped links off a table row as broken",
    )
    check(
        completed(outside_validate)
        and all(suggests(target + "\\") in outside_validate.stdout for _, target in EXISTING.values()),
        "validate.py still names each target off a table row with its trailing backslash",
    )
    check(
        orphaned("TKT-fx01-001_first_ticket") in outside_validate.stdout
        and orphaned("TKT-261219-001_legacy_ticket") in outside_validate.stdout,
        "validate.py still calls both tickets orphaned when they are linked only off a table row",
    )
    hub = build(root, FRONT + OUTSIDE)
    result = FIXERS["fix-obsidian-links.py"](root)
    check(
        ran_clean(result) and hub.read_text() == FRONT + OUTSIDE_AFTER_FIX_OBSIDIAN_LINKS,
        "fix-obsidian-links.py rewrites escaped links off a table row exactly as it did on main",
    )

    print("an id that is only the alias of an escaped table link counts as linked")
    build(root, FRONT + BARE_IDS)
    bare_ids_check = lint(root)
    check(
        UNLINKED_TICKET in bare_ids_check.stdout and UNLINKED_WE in bare_ids_check.stdout,
        "CONTROL: check.py flags both ids when they stand bare, so it can see an unlinked id here",
    )
    check(
        completed(escaped_check) and UNLINKED_TICKET not in escaped_check.stdout,
        "check.py does not flag a ticket id that is only the alias of an escaped table link",
    )
    check(
        completed(escaped_check) and UNLINKED_WE not in escaped_check.stdout,
        "check.py does not flag a work effort id that is only the alias of an escaped table link",
    )

    print("no fixer rewrites an escaped table link")
    for name, fixer in FIXERS.items():
        hub = build(root, FRONT + CONTROL_LINE)
        before = hub.read_bytes()
        fixer(root)
        check(
            hub.read_bytes() != before,
            f"CONTROL: {name} does rewrite the hub when it holds a line that fixer fixes",
        )
        for kind, rows in ROWS.items():
            hub = build(root, FRONT + rows)
            before = hub.read_bytes()
            result = fixer(root)
            check(
                ran_clean(result) and hub.read_bytes() == before,
                f"{name} leaves a hub with an escaped {kind} table link byte-identical",
            )
    for kind, rows in ROWS.items():
        hub = build(root, FRONT + rows.replace("\\|", "|"))
        before = hub.read_bytes()
        FIXERS["fix-obsidian-links.py"](root)
        check(
            hub.read_bytes() != before,
            f"CONTROL: fix-obsidian-links.py rewrites the bare-pipe twin of the {kind} row, so that row is on a path that rewrites",
        )

print(f"\n{checks} checks, {len(failures)} failed")
for f in failures:
    print(f"  FAILED: {f}")
sys.exit(1 if failures else 0)
