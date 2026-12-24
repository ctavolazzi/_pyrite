#!/usr/bin/env python3
"""
Adversarial checks on the work effort and ticket CLI surface.

verify.py covers plugins/helpers.py. This covers the layer above it: the
argument handling, the todo parser, and the sync/close/status verbs, which
until now had been exercised exactly once each, by hand, on happy paths.

Every check is an assert and runs the real scripts through subprocess, so it
tests the CLI as a user meets it rather than the functions underneath.

    python3 tools/work-effort/verify_cli.py

Hostile inputs are the point. A title containing a pipe, a quote, a newline
or a leading dash is not exotic: it is what happens the first time someone
pastes a real todo list.
"""

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent.parent
WE_TOOL = REPO / "tools" / "work-effort" / "create.py"
TKT_TOOL = REPO / "tools" / "ticket" / "create.py"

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


def we(base, *args):
    return subprocess.run(
        [sys.executable, str(WE_TOOL), *args, "--work-efforts-dir", str(base)],
        capture_output=True, text=True,
    )


def tkt(base, *args):
    return subprocess.run(
        [sys.executable, str(TKT_TOOL), *args, "--work-efforts-dir", str(base)],
        capture_output=True, text=True,
    )


def we_id_from(stdout):
    m = re.search(r'(WE-\d{6}-[a-z0-9]{4})', stdout)
    return m.group(1) if m else None


def index_of(base, we_id):
    hits = list(base.glob(f"{we_id}*/{we_id}_index.md"))
    return hits[0] if hits else None


def frontmatter(text):
    """Parse frontmatter the way the obsidian linter does: naive key: value."""
    body = text.split('---', 2)[1]
    out = {}
    for line in body.strip().splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            out[k.strip()] = v.strip()
    return out


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp) / "_work_efforts"
    base.mkdir(parents=True)

    print("todo parsing")
    r = we(base, "create", "--title", "Marker soup",
           "--todo", "plain one",
           "--todo", "- [x] checked",
           "--todo", "1. numbered",
           "--dry-run")
    check(r.returncode == 0, "dry run exits 0")
    check(r.stdout.count("ticket:") == 3, "three todos become three tickets")
    check("-- dry run, nothing written --" in r.stdout, "dry run says it wrote nothing")
    check(not any(base.iterdir()), "dry run genuinely wrote nothing to disk")

    print("\nhostile titles")
    # 1. A pipe in a title lands in a markdown table cell.
    #
    #    Counting raw pipes cannot test this, and my first attempt to do so
    #    was simply wrong: a correct row already holds 4 of them, the cell
    #    delimiters of a three-column row, and the fix escapes to
    #    \| which still contains the character. The question is how many CELLS
    #    a markdown renderer sees, so compare against a title with no pipe.
    def ticket_row(title):
        res = we(base, "create", "--title", f"Row {title[:12]}", "--todo", title)
        wid = we_id_from(res.stdout)
        body = index_of(base, wid).read_text()
        return [ln for ln in body.splitlines() if ln.startswith("| [[")][0]

    def cell_count(row):
        # Split on pipes that are not backslash-escaped, the way a GFM
        # renderer delimits cells.
        return len(re.split(r'(?<!\\)\|', row))

    plain_row = ticket_row("fix ab routing")
    piped_row = ticket_row("fix a|b routing")
    check(
        cell_count(piped_row) == cell_count(plain_row),
        f"a pipe in a title adds no table cells "
        f"(piped {cell_count(piped_row)} vs plain {cell_count(plain_row)})",
    )
    check("a\\|b" in piped_row, "the pipe is escaped rather than dropped")
    # The comparison above is relative, so it passes even when every row is
    # one cell too wide. Pin the absolute count to the header row as well.
    header_cells = cell_count("| Ticket | Title | Status |")
    check(
        cell_count(plain_row) == header_cells,
        f"a ticket row has the header's cell count "
        f"(row {cell_count(plain_row)} vs header {header_cells})",
    )

    # 2. Hostile titles must survive a REAL yaml parser, not a naive one.
    #
    #    The first version of this check asserted that the number of double
    #    quotes in the title line was even. Four quotes satisfy that, so it
    #    happily passed `title: "handle "quoted" input"`, which is invalid
    #    YAML that the dashboard's gray-matter parser throws on. A weak
    #    assertion is worse than no assertion, because it reads as coverage.
    hostile = [
        ('embedded quotes', 'handle "quoted" input'),
        ('colon', 'fix bug: the sequel'),
        ('backslash', r'normalise C:\temp\path'),
        ('leading dash', '- looks like a list item'),
        ('hash', 'strip the # from anchors'),
        ('brace', 'render {{mustache}} tags'),
        ('both quote kinds', 'the "user\'s" account'),
    ]
    for label, title in hostile:
        r = we(base, "create", "--title", f"Hostile {label}", "--todo", title)
        hid = we_id_from(r.stdout)
        check(hid is not None, f"work effort created for a {label} title")
        if not hid:
            continue
        tfile = next(base.glob(f"{hid}*/tickets/TKT-*.md"))
        raw = tfile.read_text()
        try:
            parsed = yaml.safe_load(raw.split('---')[1])
            ok = isinstance(parsed, dict) and parsed.get('title') == title
            detail = f"parsed title={parsed.get('title')!r}" if isinstance(parsed, dict) else 'not a mapping'
        except yaml.YAMLError as exc:
            ok, detail = False, f"YAMLError: {str(exc).splitlines()[0][:60]}"
        check(ok, f"{label}: frontmatter round-trips through a real yaml parser ({detail})")

        idx = index_of(base, hid)
        try:
            iparsed = yaml.safe_load(idx.read_text().split('---')[1])
            iok = isinstance(iparsed, dict) and iparsed.get('status') == 'active'
        except yaml.YAMLError:
            iok = False
        check(iok, f"{label}: the work effort index also parses")

    print("\nsync")
    # 4. Tickets as the final section, with nothing after it.
    r = we(base, "create", "--title", "Tail test", "--todo", "only todo")
    tail_we = we_id_from(r.stdout)
    idx = index_of(base, tail_we)
    text = idx.read_text()
    cut = text.index("## Progress")
    idx.write_text(text[:cut].rstrip() + "\n")  # Tickets is now the last section
    check("## Tickets" in idx.read_text(), "fixture has Tickets as the final section")
    r = we(base, "sync", "--we", tail_we)
    check(r.returncode == 0, f"sync succeeds when Tickets is last (stderr: {r.stderr.strip()[:80]})")
    check("## Tickets" in idx.read_text(), "Tickets section survives that sync")

    # 5. Sync must reflect a status change.
    r = we(base, "create", "--title", "Sync test", "--todo", "alpha", "--todo", "beta")
    sync_we = we_id_from(r.stdout)
    short = sync_we.split("-")[-1]
    tkt(base, "status", "--id", f"TKT-{short}-001", "--status", "completed")
    we(base, "sync", "--we", sync_we)
    body = index_of(base, sync_we).read_text()
    tickets_block = body.split("## Tickets")[1].split("## ")[0]
    check("completed" in tickets_block, "sync writes the new status into the table")
    check(tickets_block.count("| pending |") == 1, "the untouched ticket stays pending")

    # 6. Sync must not clobber hand-written prose.
    idx = index_of(base, sync_we)
    marked = idx.read_text().replace("## Tickets", "## Notes\n\nHAND WRITTEN\n\n## Tickets", 1)
    idx.write_text(marked)
    we(base, "sync", "--we", sync_we)
    check("HAND WRITTEN" in idx.read_text(), "sync preserves hand-written sections")

    # 6b. A work effort created with no todos has no Tickets section at all.
    #     Adding a ticket later with `pyrite ticket create` is a normal
    #     workflow, and sync has to cope with building the section rather than
    #     replacing it.
    r = we(base, "create", "--title", "Grown later")
    grown_we = we_id_from(r.stdout)
    check("## Tickets" not in index_of(base, grown_we).read_text(),
          "a work effort with no todos starts with no Tickets section")
    tkt(base, "create", "--we", grown_we, "--title", "added after the fact")
    r = we(base, "sync", "--we", grown_we)
    check(r.returncode == 0,
          f"sync copes with a missing Tickets section (stderr: {r.stderr.strip()[:70]})")
    body = index_of(base, grown_we).read_text()
    check("## Tickets" in body, "sync creates the Tickets section")
    check("added after the fact" in body, "the late ticket appears in it")
    try:
        check(isinstance(yaml.safe_load(body.split('---')[1]), dict),
              "the index still parses after sync inserted a section")
    except yaml.YAMLError:
        check(False, "the index still parses after sync inserted a section")

    print("\nclose")
    # A work effort with zero tickets must not close on a vacuous truth.
    # "no open tickets" is trivially satisfied by having no tickets, which is
    # the same defect as an assertion that sweeps an empty population.
    r = we(base, "create", "--title", "Empty effort")
    empty_we = we_id_from(r.stdout)
    r = we(base, "close", "--we", empty_we)
    check(r.returncode == 1,
          "close refuses a work effort with no tickets rather than closing vacuously")
    check("no tickets" in (r.stderr + r.stdout).lower(),
          "the refusal explains that there was nothing to check")
    check(we(base, "close", "--we", sync_we).returncode == 1,
          "close refuses while a ticket is open")
    tkt(base, "status", "--id", f"TKT-{short}-002", "--status", "completed")
    r = we(base, "close", "--we", sync_we)
    check(r.returncode == 0, "close succeeds once every ticket is completed")
    check(frontmatter(index_of(base, sync_we).read_text())["status"] == "completed",
          "close writes status: completed")

    print("\nticket status")
    r = tkt(base, "status", "--id", f"TKT-{short}-001", "--status", "banana")
    check(r.returncode == 1, "an invalid status is refused")
    check("banana" in r.stderr, "the refusal names the bad value")
    check(tkt(base, "status", "--id", "TKT-zzzz-999", "--status", "completed").returncode == 1,
          "an unknown ticket id is refused")
    r = tkt(base, "status", "--id", f"TKT-{short}-001", "--status", "completed")
    check(r.returncode == 0 and "already" in r.stdout, "re-setting the same status is idempotent")

    print("\nid allocation")
    # 7. Deleting a ticket must not cause the next one to reuse an id.
    r = we(base, "create", "--title", "Seq test", "--todo", "one", "--todo", "two", "--todo", "three")
    seq_we = we_id_from(r.stdout)
    seq_short = seq_we.split("-")[-1]
    victim = next(base.glob(f"{seq_we}*/tickets/TKT-{seq_short}-002_*.md"))
    victim.unlink()
    tkt(base, "create", "--we", seq_we, "--title", "added after a deletion")
    ids = sorted(p.name.split("_")[0] for p in base.glob(f"{seq_we}*/tickets/TKT-*.md"))
    check(len(ids) == len(set(ids)), f"ticket ids stay unique after a deletion (got {ids})")

    # 8. An explicit WE id that already exists must be refused, not merged.
    r = we(base, "create", "--title", "Collision", "--we", seq_we, "--todo", "x")
    check(r.returncode == 1, "reusing an existing work effort id is refused")
    check("already exists" in r.stderr, "the refusal explains why")

    # 9. An invalid explicit WE id is refused.
    check(we(base, "create", "--title", "Bad id", "--we", "WE-BAD", "--todo", "x").returncode == 1,
          "a malformed work effort id is refused")

    # 10. A RANDOM id collision. generate_we_id draws 4 chars from 36, so
    #     across a few hundred work efforts a repeat is a question of when.
    #     create_work_effort_structure uses mkdir(exist_ok=True), so the
    #     failure mode is not an error, it is two unrelated work efforts
    #     quietly sharing one folder. Simulated by handing the same id back.
    r = we(base, "create", "--title", "First occupant", "--we", "WE-260730-cc11", "--todo", "alpha")
    check(r.returncode == 0, "a fresh explicit id is accepted")
    r = we(base, "create", "--title", "Second occupant", "--we", "WE-260730-cc11", "--todo", "beta")
    check(r.returncode == 1, "a colliding id is refused rather than merged")
    folders = list(base.glob("WE-260730-cc11*"))
    check(len(folders) == 1, f"the collision produced no second folder (got {len(folders)})")
    tickets = list(folders[0].glob("tickets/TKT-*.md")) if folders else []
    check(len(tickets) == 1,
          f"the first occupant's tickets were not joined by the second's (got {len(tickets)})")

    print("\nlisting")
    r = we(base, "list")
    check(r.returncode == 0 and "work efforts" in r.stdout, "we list runs")
    r = we(base, "list", "--filter-status", "completed")
    check(sync_we in r.stdout, "status filter includes the closed work effort")
    check(seq_we not in r.stdout, "status filter excludes an active one")
    r = tkt(base, "list", "--we", seq_we)
    check("tickets" in r.stdout, "ticket list runs for one work effort")

print("\nlauncher through a symlink")
# The launcher used to look for its tools beside the path it was started by.
# Through a link such as ~/bin/pyrite that is ~/bin, so every verb failed
# with "can't open file .../bin/tools/...". Each call starts outside the
# checkout, the way a launcher on PATH is used.
LAUNCHER = REPO / "pyrite"
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    ledger = tmp / "_work_efforts"
    ledger.mkdir()
    bindir = tmp / "bin"
    bindir.mkdir()
    absolute = bindir / "pyrite"
    absolute.symlink_to(LAUNCHER)
    relative = bindir / "pyrite-relative"
    relative.symlink_to(os.path.relpath(LAUNCHER, bindir))
    chained = tmp / "pyrite-chained"
    chained.symlink_to(absolute)

    def via(link, *args):
        return subprocess.run(
            [sys.executable, str(link), *args, "--work-efforts-dir", str(ledger)],
            capture_output=True, text=True, cwd=tmp,
        )

    r = via(absolute, "we", "list")
    check(r.returncode == 0,
          f"we list runs through an absolute symlink (stderr: {r.stderr.strip()[:70]})")
    check("No work efforts found" in r.stdout, "the symlinked launcher reached the real tool")
    r = via(relative, "ticket", "list")
    check(r.returncode == 0,
          f"ticket list runs through a relative symlink (stderr: {r.stderr.strip()[:70]})")
    r = via(chained, "we", "create", "--title", "Through a link", "--todo", "one")
    wid = we_id_from(r.stdout)
    check(wid is not None and index_of(ledger, wid) is not None,
          "we create through a symlink to a symlink writes into the given ledger")

print("\nPython 3.9")
# `str | None` in an annotation is a TypeError on 3.9 unless the file defers
# annotations, and one of those stopped every `we` verb from starting there.
# Read from the source, so the check works on any Python.


def eager_unions(path):
    """Lines whose annotation uses X | Y in a file that evaluates it."""
    tree = ast.parse(path.read_text())
    if any(isinstance(n, ast.ImportFrom) and n.module == "__future__"
           and any(a.name == "annotations" for a in n.names) for n in tree.body):
        return []
    notes = [getattr(n, field, None) for n in ast.walk(tree)
             for field in ("annotation", "returns")]
    return sorted({b.lineno for a in notes if a is not None for b in ast.walk(a)
                   if isinstance(b, ast.BinOp) and isinstance(b.op, ast.BitOr)})


for path in (LAUNCHER, WE_TOOL, TKT_TOOL, REPO / "plugins" / "__init__.py",
             REPO / "plugins" / "base.py", REPO / "plugins" / "helpers.py",
             REPO / "plugins" / "daily_note" / "plugin.py"):
    found = eager_unions(Path(path))
    check(not found, f"{Path(path).relative_to(REPO)} loads on 3.9 (X | Y at lines {found})")

print("\ndefault ledger")
# With no --work-efforts-dir both tools used to read and write this
# checkout's own _work_efforts, whatever repo you stood in. The default is
# now $PYRITE_WORK_EFFORTS_DIR, else _work_efforts at the git root of the
# cwd, and this checkout only outside any git repo. Nothing here may write
# to this checkout's ledger: the one create runs only after a read-only
# list has shown that the default points into the throwaway repo.
ENV_NAME = "PYRITE_WORK_EFFORTS_DIR"
OWN_LEDGER = REPO / "_work_efforts"
own_before = sorted(p.name for p in OWN_LEDGER.iterdir())


def bare(tool, cwd, *args, env=None):
    """Run a tool with no --work-efforts-dir and no inherited env var."""
    clean = {k: v for k, v in os.environ.items() if k != ENV_NAME}
    clean.update(env or {})
    return subprocess.run(
        [sys.executable, str(tool), *args],
        capture_output=True, text=True, cwd=cwd, env=clean,
    )


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp).resolve()
    repo = tmp / "repo"
    deep = repo / "sub" / "deeper"
    deep.mkdir(parents=True)
    (repo / ".git").mkdir()
    ledger = repo / "_work_efforts"
    ledger.mkdir()

    r = bare(WE_TOOL, deep, "list")
    points_here = r.returncode == 0 and f"in {ledger}" in r.stdout
    check(points_here, "we list from two levels down reads <git root>/_work_efforts")
    r = bare(TKT_TOOL, repo / "sub", "list")
    check(r.returncode == 0 and "No tickets found" in r.stdout, "ticket list reads the same ledger")
    if points_here:
        r = bare(WE_TOOL, repo / "sub", "create", "--title", "Probe", "--todo", "one")
        wid = we_id_from(r.stdout)
        check(wid is not None and index_of(ledger, wid) is not None,
              "we create with no flag writes into the repo you stand in")
        tid = f"TKT-{wid.split('-')[-1]}-001" if wid else "TKT-none-001"
        r = bare(TKT_TOOL, deep, "status", "--id", tid, "--status", "completed")
        check(r.returncode == 0, "ticket status finds that ticket with no flag")
    else:
        check(False, "we create with no flag (not run: the default is not the temp repo)")
        check(False, "ticket status with no flag (not run, as above)")

    worktree = tmp / "worktree"
    (worktree / "src").mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: /somewhere/else\n")
    (worktree / "_work_efforts").mkdir()
    r = bare(WE_TOOL, worktree / "src", "list")
    check(f"in {worktree / '_work_efforts'}" in r.stdout,
          "a .git file (a worktree or a submodule) marks the root too")

    empty = tmp / "empty"
    (empty / "sub").mkdir(parents=True)
    (empty / ".git").mkdir()
    # --dry-run, so a regression cannot write: the existence check comes first.
    r = bare(WE_TOOL, empty / "sub", "create", "--title", "Probe", "--todo", "one", "--dry-run")
    check(r.returncode == 1 and f"not found: {empty / '_work_efforts'}" in r.stderr,
          "a repo with no _work_efforts is refused, and the error names its ledger")
    check(ENV_NAME in r.stderr and "--work-efforts-dir" in r.stderr,
          "the refusal says how to point somewhere else")
    check(not (empty / "_work_efforts").exists(), "the refusal created nothing")
    (empty / "_work_efforts_").mkdir()
    r = bare(TKT_TOOL, empty, "list")
    check(r.returncode == 1 and f"{empty / '_work_efforts_'} exists" in r.stderr,
          "a _work_efforts_ ledger beside it is named, not used")

    elsewhere = tmp / "elsewhere" / "_work_efforts"
    elsewhere.mkdir(parents=True)
    r = bare(WE_TOOL, deep, "list", env={ENV_NAME: str(elsewhere)})
    check(f"in {elsewhere}" in r.stdout, f"{ENV_NAME} beats the git root")
    written = tmp / "written" / "_work_efforts"
    written.mkdir(parents=True)
    r = bare(WE_TOOL, deep, "create", "--title", "Probe", "--todo", "one",
             env={ENV_NAME: str(written)})
    check(f"Created: {written}{os.sep}" in r.stdout,
          "we create prints the full path, so a write to another ledger shows")
    r = bare(TKT_TOOL, deep, "create", "--we", we_id_from(r.stdout) or "WE-none",
             "--title", "Two", env={ENV_NAME: str(written)})
    check(f"Created: {written}{os.sep}" in r.stdout, "and so does ticket create")
    r = bare(WE_TOOL, deep, "list", "--work-efforts-dir", str(worktree / "_work_efforts"),
             env={ENV_NAME: str(elsewhere)})
    check(f"in {worktree / '_work_efforts'}" in r.stdout,
          f"--work-efforts-dir beats {ENV_NAME}")
    r = bare(WE_TOOL, deep, "list",
             env={ENV_NAME: "~/_work_efforts", "HOME": str(elsewhere.parent)})
    check(f"in {elsewhere}" in r.stdout, f"a ~ in {ENV_NAME} is expanded")
    r = bare(WE_TOOL, empty, "list", env={ENV_NAME: ""})
    check(f"not found: {empty / '_work_efforts'}" in r.stderr,
          f"an empty {ENV_NAME} counts as unset")

    # Inside this checkout, and outside any git repo, the answer is the old one.
    expected = we(OWN_LEDGER, "list").stdout
    r = bare(WE_TOOL, REPO / "mcp-servers", "list")
    check(r.returncode == 0 and r.stdout == expected,
          "from a subdirectory of _pyrite the default is still its own ledger")
    loose = tmp / "loose"
    loose.mkdir()
    if any((p / name).exists() for p in (loose, *loose.parents)
           for name in (".git", "_work_efforts")):
        print("  skip outside-git checks: the temp dir is inside a git repo or a ledger")
    else:
        r = bare(WE_TOOL, loose, "list")
        check(r.returncode == 0 and r.stdout == expected,
              "outside any git repo the default falls back to this checkout")
        check(str(OWN_LEDGER) in r.stderr, "and a note on stderr names that ledger")

        # A folder with a ledger but no git yet. This used to write into this
        # checkout and print "Created: _work_efforts/...", which reads as if
        # it had landed in the folder you were standing in.
        nogit = tmp / "nogit"
        (nogit / "sub").mkdir(parents=True)
        (nogit / "_work_efforts").mkdir()
        r = bare(WE_TOOL, nogit / "sub", "list")
        points_here = f"in {nogit / '_work_efforts'}" in r.stdout
        check(points_here and not r.stderr,
              "with no git, a _work_efforts at or above the cwd is used, with no note")
        if points_here:
            r = bare(WE_TOOL, nogit / "sub", "create", "--title", "Probe", "--todo", "one")
            wid = we_id_from(r.stdout)
            check(wid is not None and index_of(nogit / "_work_efforts", wid) is not None,
                  "and we create writes there")
        else:
            check(False, "we create with no git (not run: the default is not the temp folder)")

check(sorted(p.name for p in OWN_LEDGER.iterdir()) == own_before,
      "this checkout's own ledger was not touched")

print(f"\n{checks} checks, {len(failures)} failed")
for f in failures:
    print(f"  FAILED: {f}")
sys.exit(1 if failures else 0)
