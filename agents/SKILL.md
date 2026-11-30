---
name: chronos-gateway-run
description: Change a company's database only inside a Chronos Gateway run. Use whenever a task reads or changes rows through Chronos Gateway (you were given a run's `sql_url` or `mcp_url` and a `cgr_` token), and before touching any database a Chronos Gateway sits in front of.
---

# Working in a Chronos Gateway run

You were given a **run**: a private copy (a world) of one tenant's rows in the company's database, an `id`
(`run_...`), a token (`cgr_...`), and two ways in, `sql_url` and `mcp_url`. Everything you change stays in the run
until it is proposed and the gateway's rules let it through, or a person approves it.

This file is a request to you. What enforces it is the gateway: it gives the run's token no way to merge, fork or
drop worlds, checks every proposed change against the company's rules, and holds what breaks them for a person.
Following these rules keeps your work from being refused or held for nothing.

## Rules

1. **Change data only through the run.** Use `sql_url` (`POST` `{"sql": "..."}` with `Authorization: Bearer
   <run token>`) or the MCP tools at `mcp_url` with the same token. Never connect to the database directly, and
   never ask for its password or a developer key (`cgk_...`).
2. **Stay in the run's world.** SQL that would merge, fork, switch, discard, undo, restore or drop worlds is refused;
   don't try other spellings of it.
3. **Look before you change.** Call `describe` first; check your work with `diff` (MCP) or `GET
   /v1/runs/<id>/changes` before you finish.
4. **When done, propose once.** `POST /v1/runs/<id>/propose` with the run token (or tell the backend that started
   the run, if that is how your app works). The answer says what happened:
   - `200 {"status": "merged"}`: within the rules, written to the database. Report it.
   - `202 {"status": "held", "reasons": [...]}`: a rule was broken; the change waits for a person. **Stop**, and
     report the hold with its reasons. Do not change the run to get around the rule, and do not propose again.
   - `409` `conflict`: a row you changed was changed meanwhile. Report it, or settle it as the answer says.
   - `409` `expired`: the run's time ran out. Report it; a new run is the backend's call.
5. **Never approve your own change.** Approving needs a person or the company's backend; don't look for a way.
6. **Report what you changed** in plain words: tables, how many rows, and anything held.

## MCP tools in a run

`tools/list` at `mcp_url` shows these, and only these. The gateway fills in the run's world (`branch`) for you.

| Tool | What it does |
|---|---|
| `describe` | Tables, row counts, fields with types and example values, a sample row. Call first. |
| `find` | Search a table: exact filters, text or vector search, best first. |
| `sql` | Run SQL in the run's world (`SELECT`, `INSERT`, `UPDATE`, `DELETE`, ...). |
| `put` | Create or replace one row. |
| `diff` | What the run changed so far, row by row and field by field. |
| `history` | What happened in the run's world recently: writes, commits. |
| `check_reads` | Whether rows the run read changed since it started, without merging anything. |
| `merge_preview` | What merging would do, row by row: applies cleanly or conflicts, and why. |
| `rebase` | Bring the run up to the database as it is now, keeping your changes on top. |
| `checkpoint` | Name this moment of the run, to roll back to it. |
| `rollback` | Put the run back to a checkpoint. |
| `merge_policies` | The rules a change must keep to merge without a person. |
| `check_merge_policy` | Whether the run's changes, as they are, would merge on their own or wait, and why. |
| `merge_checks` | The checks every merge's result must pass. |

Use `check_merge_policy` before you propose to learn whether the change will be held, and say so in your report.

## HTTP, with the run token

| Call | What it does |
|---|---|
| `POST /v1/runs/<id>/sql` | `{"sql": "..."}`: SQL in the run's world (`sql_url`). |
| `POST /v1/runs/<id>/mcp` | MCP over HTTP (`mcp_url`). |
| `POST /v1/runs/<id>/mongo` | Commands in the run's world, beside MongoDB. |
| `GET /v1/runs/<id>/changes` | The run's changes, in plain words and as rows. |
| `GET /v1/runs/<id>` | The run: its status, tenant, expiry. |
| `PATCH /v1/runs/<id>/meta` | Keep notes with the run (a JSON object; `null` removes a key). |
| `POST /v1/runs/<id>/propose` | Propose the run (rule 4). |

Anything else (starting, approving, rejecting, discarding or undoing runs) needs the developer key, which you
never have.
