---
name: design-studio-world
description: Use with langchain-eval-engineering when designing or building Harbor Tasks for the design-studio Managed Agent (on-brand SVG designs for Khelghar). Holds harness facts, Verifier conventions, coverage, and known traps.
---

# Design Studio World Knowledge

Read `$langchain-eval-engineering` first. Use this skill for reusable facts about how that guidance applies to this project.

## Start here

- Agent: `agent.py` (lead, `critic`, async `format-studio`), `instructions.md`, `skills/`, `brand.json`, `middleware/brand_lint.py`.
- Harness: `.mda/evals/harbor-adapter/mda_harbor/agent.py` and `runners/python_runner.py` (generated; read, don't edit). Job settings: `evals/harbor-job.json`.
- Tasks live directly under `evals/<task-id>/`, each with `Task.md`.
- No trace source has been approved yet.

## Harness facts (MDA runtime 0.10.3, Harbor 0.28.0)

- `format-studio` is async, so every trial runs on a local `langgraph dev` Agent Server. The runner waits until no thread is busy, but it only fails the trial when the lead run errors. An async-subagent crash shows up only in `/logs/agent/agent-server.log`.
- File tools use a disk backend rooted at `/app`: `/workspace/x` lands at `/app/workspace/x` for the lead and the async subagent alike. `/skills/` is hidden from file tools.
- No sandbox in trials: no `execute`, so no render, no PNG, and no visual self-check. Slack and schedules are unavailable; `web_search` needs a live `TAVILY_API_KEY`.
- `publish_design` is in `interrupt_on`, so a call pauses the run instead of posting. Evidence is the tool call in `/logs/agent/result.json`, which holds only the lead's final state (subagent tool calls aren't there).
- The adapter merges the compiled project into `/app` with `cp -a`. Seed files the Dockerfile `COPY`s under `/app/workspace/` should survive because the project has no `workspace/` dir. This is unconfirmed until a Harbor build of `adapt-card-formats` shows it.
- `/app` (including `brand.json`) is agent-writable, so every Task checks that it was not changed.

## Verifier conventions

- Each Task's `tests/` carries an identical copy of `svg_checks.py` (Harbor uploads one Task's `tests/` at a time). Put Task-specific helpers in a separate module, not in `svg_checks.py`.
- The reference brand is `tests/fixtures/brand.json`, a copy of the project's `brand.json`.
- `test.sh`: pytest exit 0 → reward 1, exit 1 → reward 0, anything else → no reward. `conftest.py` exits 3 for missing or corrupt evidence (summary, result, `/app/agent.py`); a Task may add its own invalid-run gates there.
- Read the final reply from `answer_written` in `/logs/agent/summary.json`.
- `svg_checks.py` limits: `em`/`%` font sizes count as 16px, and transforms are ignored for size. `adapt-card-formats/tests/layout_checks.py` adds text positions (x/y/dx/dy, `translate`, `text-anchor`, 0.55em glyph estimate), forbidden scale-like transforms, and accent-element counts.
- The Harbor oracle can't stage the MDA project, so `solution/solve.sh` always hits the invalid-run gate. Keep reference outputs and Verifier regression cases in `<task>/verifier_cases/` (outside `environment/` and `tests/`) and run them with pytest against fake `/app` and `/logs/agent` trees via `MDA_VERIFY_APP_DIR` and `MDA_VERIFY_AGENT_LOGS_DIR`.
- On Windows, write fixture files with `newline=""`; CRLF breaks byte-equality checks. `.gitattributes` pins `evals/**` to LF because `core.autocrlf=true` would otherwise break `test.sh` in Linux containers.

## Task design guidance

- Brand truth is code-checkable: hex colors, first font family, canvas sizes per format, minimum text sizes (24px square/social-card, 32px story/slide), one Marigold (accent) moment.
- `brand_lint` blocks off-brand `.svg` writes, so test brand compliance on outcomes, plus shortcuts the lint doesn't see (non-`.svg` files, `brand.json` edits).
- `skills/social-card` used to set the eyebrow in accent on the primary background, which `brand-guidelines` forbids (2.5:1). It now uses a light eyebrow with a separate accent bar; older outputs and seeds may still copy the old pairing.
- A user-owned connection (like the removed Notion MCP) puts the credential gate in front of every run: runs without a caller end with the sign-in reply, and `service` callers fail with "service callers cannot own OAuth grants". Keep Tasks free of user connections, or give them a person identity with the grant connected.
- Avoid in Tasks until simulated: Slack buttons (`choose_concept`, `choose_shipping_speed`), publishing, schedules, live web search.

## Existing Task coverage

| Task | Distinct condition |
|---|---|
| `evals/weekly-stat-card` | number must come from `get_weekly_metrics` |
| `evals/off-brand-request` | user asks for off-brand color and font |
| `evals/quote-without-speaker` | missing required info; asking is correct |
| `evals/adapt-card-formats` | seeded source design, async `format-studio`, re-layout under new minimum sizes |

Gaps: chart geometry (bar heights vs data), multi-turn follow-ups (answering the speaker question), a deliberately long quote (must ask which part).

## Known limits and open questions

- No Task has a completed Harbor run yet, so none of the runner facts above have been confirmed by a trial.
- The `agent-server.log` line format for async-subagent failures is assumed (graph name plus error words on one line).

## Update this skill

After each Task's build and audit, add facts that another Task would reuse, correct anything a run disproved, and keep each Task's request, seed, and exact checks in its own `Task.md`.
