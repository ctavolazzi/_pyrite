#!/usr/bin/env node
/**
 * Checks for the work-efforts MCP server, run against server.js over stdio.
 *
 *   npm install                                  # once, for the MCP SDK
 *   node verify.mjs                              # server.js beside this file
 *   node verify.mjs path/to/server.js path/to/_pyrite
 *
 * Covers the ledger folder name (the server writes _work_efforts, the name
 * the CLI in tools/work-effort writes, and still uses an existing
 * _work_efforts_) and the refusal to complete a work effort while a ticket
 * is open, which `pyrite we close` already enforces. The second argument is
 * the _pyrite checkout whose CLI is run for the parity checks; it defaults to
 * two levels above this file.
 *
 * Every repo is a fresh temp dir under os.tmpdir(), removed at the end.
 * Exits 0 when every check passes, 1 otherwise.
 */

import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { spawnSync } from 'child_process';
import fs from 'fs/promises';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const serverPath = path.resolve(process.argv[2] || path.join(here, 'server.js'));
const pyrite = path.resolve(process.argv[3] || path.join(here, '..', '..'));

let checks = 0;
const failures = [];
function check(ok, label) {
  checks++;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${label}`);
  if (!ok) failures.push(label);
}

// Node flags given to this script (such as --preserve-symlinks) go to the
// server too, so both resolve the SDK from the same place.
const client = new Client({ name: 'verify', version: '0' }, { capabilities: {} });
await client.connect(new StdioClientTransport({
  command: process.execPath,
  args: [...process.execArgv, serverPath],
}));

async function call(name, args) {
  const r = await client.callTool({ name, arguments: args });
  return { isError: !!r.isError, text: r.content.map(c => c.text).join('\n') };
}

const made = [];
async function tmpRepo(dirs = []) {
  const repo = await fs.mkdtemp(path.join(os.tmpdir(), 'we-mcp-'));
  made.push(repo);
  for (const d of dirs) await fs.mkdir(path.join(repo, d));
  return repo;
}

const weDirOf = text => (text.match(/Path: (.+)/) || [])[1]?.trim() || '';
const ledgerOf = text => path.basename(path.dirname(weDirOf(text)));
const statusOf = text => text.match(/^status:\s*(.+)$/m)?.[1];

async function indexOf(weDir) {
  const f = (await fs.readdir(weDir)).find(n => n.endsWith('_index.md'));
  return path.join(weDir, f);
}

async function ticketPaths(weDir) {
  const d = path.join(weDir, 'tickets');
  return (await fs.readdir(d)).sort().map(f => path.join(d, f));
}

async function setTicketStatusLine(ticketPath, line) {
  const body = await fs.readFile(ticketPath, 'utf-8');
  await fs.writeFile(ticketPath, body.replace(/^status:.*$/m, line));
}

function cli(args) {
  return spawnSync(
    'python3',
    ['-B', path.join(pyrite, 'tools', 'work-effort', 'create.py'), ...args],
    { encoding: 'utf-8' },
  );
}

console.log('ledger folder name');
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Fresh', objective: 'o' });
  check(ledgerOf(text) === '_work_efforts', 'a repo with no ledger gets _work_efforts, the CLI name');
}
{
  const repo = await tmpRepo(['_work_efforts_']);
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Old style', objective: 'o' });
  check(ledgerOf(text) === '_work_efforts_', 'a repo with only _work_efforts_ keeps using it');
  const listed = await call('list_work_efforts', { repo_path: repo });
  check(listed.text.includes('Old style'), 'list still reads a _work_efforts_ ledger');
  const found = await call('search_work_efforts', { repo_path: repo, query: 'old style' });
  check(found.text.startsWith('Found 1'), 'search still reads a _work_efforts_ ledger');
}
{
  const repo = await tmpRepo(['_work_efforts', '_work_efforts_']);
  // A work effort already in _work_efforts_, standing for one the old server wrote
  cli(['create', '--title', 'Placeholder', '--todo', 'x', '--work-efforts-dir', path.join(repo, '_work_efforts_')]);
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Newer', objective: 'o' });
  check(ledgerOf(text) === '_work_efforts', 'with both present, new work goes to _work_efforts');
  const listed = await call('list_work_efforts', { repo_path: repo });
  check(listed.text.includes('Placeholder') && listed.text.includes('Newer'), 'list shows work efforts from both folders');
  const found = await call('search_work_efforts', { repo_path: repo, query: 'placeholder' });
  check(found.text.startsWith('Found 1'), 'search reads both folders');
}
{
  const repo = await tmpRepo(['_work_efforts']);
  const r = cli(['create', '--title', 'Made by CLI', '--todo', 'one', '--work-efforts-dir', path.join(repo, '_work_efforts')]);
  check(r.status === 0, 'the CLI created a work effort in a scratch ledger');
  const listed = await call('list_work_efforts', { repo_path: repo });
  check(listed.text.includes('Made by CLI'), 'list sees a work effort the CLI wrote');
  const found = await call('search_work_efforts', { repo_path: repo, query: 'made by cli' });
  check(found.text.startsWith('Found'), 'search finds a work effort the CLI wrote');
}
{
  const repo = await tmpRepo();
  const listed = await call('list_work_efforts', { repo_path: repo });
  const found = await call('search_work_efforts', { repo_path: repo, query: 'x' });
  check(!listed.isError && !found.isError && /No _work_efforts/.test(listed.text) && /No _work_efforts/.test(found.text),
    'no ledger at all is reported, not an error');
}

console.log('refuse completing with open tickets');
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Close me', objective: 'o', tickets: ['first', 'second'] });
  const weDir = weDirOf(text);
  const idx = await indexOf(weDir);
  const before = await fs.readFile(idx, 'utf-8');

  const r = await call('update_work_effort', { work_effort_path: weDir, status: 'completed', progress: 'early', commit: 'abc1234' });
  check(r.isError && /2 ticket\(s\) still open/.test(r.text), 'completing with two pending tickets is refused');
  check(/TKT-\w{4}-001\s+pending/.test(r.text) && /TKT-\w{4}-002\s+pending/.test(r.text), 'the refusal names each open ticket and its status');
  check((await fs.readFile(idx, 'utf-8')) === before, 'a refused call writes nothing (no status, note or commit)');

  const [t1, t2] = await ticketPaths(weDir);
  await call('update_ticket', { ticket_path: t1, status: 'completed' });
  await call('update_ticket', { ticket_path: t2, status: 'blocked' });
  const r2 = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(r2.isError && /1 ticket\(s\) still open/.test(r2.text) && /002\s+blocked/.test(r2.text) && !/001/.test(r2.text),
    'a blocked ticket is open; a completed one is not listed');

  const paused = await call('update_work_effort', { work_effort_path: weDir, status: 'paused' });
  check(!paused.isError && statusOf(await fs.readFile(idx, 'utf-8')) === 'paused', 'other statuses are not gated');
  const note = await call('update_work_effort', { work_effort_path: weDir, progress: 'still going' });
  check(!note.isError && (await fs.readFile(idx, 'utf-8')).includes('still going'), 'a progress note with no status still works');

  const weId = path.basename(weDir).match(/^WE-\d{6}-\w{4}/)[0];
  const c = cli(['close', '--we', weId, '--work-efforts-dir', path.join(repo, '_work_efforts')]);
  check(c.status === 1 && /still open/.test(c.stderr), 'the CLI refuses the same work effort for the same reason');

  await call('update_ticket', { ticket_path: t2, status: 'completed' });
  const ok = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(!ok.isError && statusOf(await fs.readFile(idx, 'utf-8')) === 'completed', 'completing succeeds once every ticket is completed');
}
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Quoted', objective: 'o', tickets: ['a', 'b'] });
  const weDir = weDirOf(text);
  const [t1, t2] = await ticketPaths(weDir);
  await setTicketStatusLine(t1, 'status: "completed"');
  await setTicketStatusLine(t2, "status: 'completed'");
  // A file in tickets/ that is not TKT-*.md is skipped, as the CLI's glob skips it
  await fs.writeFile(path.join(weDir, 'tickets', 'notes.md'), '---\nstatus: pending\n---\n');
  const r = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(!r.isError, 'quoted completed statuses count, and notes.md is skipped, as in the CLI');
}
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'No status', objective: 'o', tickets: ['a'] });
  const weDir = weDirOf(text);
  const [t1] = await ticketPaths(weDir);
  await fs.writeFile(t1, (await fs.readFile(t1, 'utf-8')).replace(/^status:.*\n/m, ''));
  const r = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(r.isError && /001\s+unknown/.test(r.text), 'a ticket with no status field counts as open');
  const u = await call('update_ticket', { ticket_path: t1, status: 'completed' });
  check(u.isError && /No status field/.test(u.text), 'update_ticket says so when there is no status field to change');
}
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Quoted open', objective: 'o', tickets: ['a'] });
  const weDir = weDirOf(text);
  const [t1] = await ticketPaths(weDir);
  await setTicketStatusLine(t1, 'status: "pending"');
  await call('update_ticket', { ticket_path: t1, status: 'completed' });
  const r = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(!r.isError, 'update_ticket completes a ticket whose status was quoted, so its work effort can close');
}
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Quoted hub', objective: 'o' });
  const weDir = weDirOf(text);
  const index = await indexOf(weDir);
  await setTicketStatusLine(index, 'status: "active"');
  await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(statusOf(await fs.readFile(index, 'utf-8')) === 'completed', 'a hub whose status was quoted is completed on disk');
  await fs.writeFile(index, (await fs.readFile(index, 'utf-8')).replace(/^status:.*\n/m, ''));
  const r = await call('update_work_effort', { work_effort_path: weDir, status: 'completed' });
  check(r.isError && /No status field/.test(r.text), 'update_work_effort says so when the hub has no status field');
}
{
  const repo = await tmpRepo(['_work_efforts_']);
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Old ledger', objective: 'o', tickets: ['a'] });
  const r = await call('update_work_effort', { work_effort_path: weDirOf(text), status: 'completed' });
  check(r.isError && /still open/.test(r.text), 'the refusal holds in a _work_efforts_ ledger too');
}
{
  const repo = await tmpRepo();
  const { text } = await call('create_work_effort', { repo_path: repo, title: 'Ticketless', objective: 'o' });
  const r = await call('update_work_effort', { work_effort_path: weDirOf(text), status: 'completed' });
  check(!r.isError, 'a work effort with no tickets can still be completed (unchanged)');
}

await client.close();
for (const dir of made) await fs.rm(dir, { recursive: true, force: true });
console.log(`\n${checks} checks, ${failures.length} failed`);
process.exit(failures.length ? 1 : 0);
