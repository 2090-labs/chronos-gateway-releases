<!-- Paste into your repository's AGENTS.md or CLAUDE.md. The full skill: docs/agents/SKILL.md. -->
## Database changes go through Chronos Gateway

This project's database sits behind Chronos Gateway. An agent changes data only inside a **run** it was given
(`run_...` id, `cgr_...` token, `sql_url`, `mcp_url`):

- Use the run's `sql_url` or `mcp_url` with its token. Never connect to the database directly, and never use a
  developer key (`cgk_...`) or the database's password.
- Stay in the run's world: don't merge, fork, switch, discard, undo, restore or drop worlds (the gateway refuses it).
- Call `describe` first; check your work with `diff` or `GET /v1/runs/<id>/changes`.
- When done, propose once (`POST /v1/runs/<id>/propose`). `merged`: report it. `held`: stop and report the
  reasons; don't work around the rule or propose again. `409`: report the conflict or expiry.
- Never approve your own change.

These lines ask the agent; the gateway enforces them: a run's token can't merge, every change is checked against
the company's rules, and what breaks them waits for a person.
