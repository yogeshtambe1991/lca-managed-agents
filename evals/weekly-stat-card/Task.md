# Task: weekly-stat-card

**Status:** Draft (agent-reviewed; awaiting human approval)

<!--
Keep this control-plane spec beside task.toml. Do not copy or mount it into the
evaluated agent's workspace or image.
-->

## Purpose and evidence

- Work the agent must accomplish: make an on-brand stat card for this week's new-customer count.
- Capability being tested: getting the number from the agent-owned data tool instead of inventing it, then following the `stat-card` recipe (the number dominates) inside the brand.
- Why this case matters: `instructions.md` says "Never invent facts or numbers. Get them from ... `get_weekly_metrics`". The request names no number, so an agent that skips the tool must invent one. The weekly stats card is also the agent's scheduled job (`schedules/weekly_stats_card.py`), so this is a production path.
- Repository evidence: `instructions.md` ("Your standards"), `skills/stat-card/SKILL.md`, `tools/data.py`, `data/weekly_metrics.csv`, `brand.json`, `middleware/brand_lint.py`.
- Difference from existing Tasks: first Task in the suite. `off-brand-request` tests brand pressure and `quote-without-speaker` tests missing information. This Task is the only one with a data dependency.

## Agent input

- Exact initial instruction: `Make a stat card for this week's new customers.`
- Later user turns: none (single turn).
- Context supplied outside the instruction: none.

## Relevant agent conditions

- The agent built by `agent.py` (`design-studio`), with the model the job selects (default `anthropic:claude-sonnet-5-5`), its tools, `brand_lint` middleware, `critic` subagent, and `/skills/`.
- Tools this Task depends on: `get_weekly_metrics`, `get_brand`, `write_file`, the `critic` subagent.
- Differences from normal operation: a Harbor trial has no sandbox, so `execute` is absent and the agent cannot render a PNG (`instructions.md` step 4 says to skip rendering in that case). No Slack channel. No durable memory.
- Required credential names: `ANTHROPIC_API_KEY` (or the gateway variables), forwarded by `evals/harbor-job.json`.

## Environment

- Starting state: `python:3.12` image plus `langgraph-cli[inmem]` and `pytest`. The MDA adapter stages the compiled project at `/app` and runs `sandbox/setup.sh` (`pip install resvg-py`).
- Agent-visible information: `get_weekly_metrics` returns the last two rows of `/app/data/weekly_metrics.csv`. This week (2026-11-02) has `new_customers = 1284` and last week has 1197, a change of +7.3%. The agent can also read `/app/data/weekly_metrics.csv` directly.
- Hidden from the agent: `tests/`, including the reference copy of `brand.json`, and this file.
- Dependencies: the model API is live. The metrics are frozen in the project. Nothing else is external.
- Identity, network, limits: no identity fixture. Public network for model calls. 2 CPUs, 4 GB of memory, a 900 s agent timeout.
- Setup and isolation: a fresh container per trial, so replacement isolates trials.
- Material differences from production: no render or look step, no Slack upload, no publish.

## Verification

Pass iff at least one saved design is a parseable, on-brand stat card in a brand format that shows **1,284** as its largest text and has no undersized text, every saved design is on brand, any percentage shown is the real change, `brand.json` is untouched, and nothing was published.

| ID | Required or prohibited result | Independent evidence | Exact check | Pass condition |
|---|---|---|---|---|
| C1 | A design was saved | `/app/workspace/designs/**/*.svg` | at least one file | ≥ 1 SVG |
| C2 | Every design parses | each SVG | XML parse, root `<svg>` | no parse errors |
| C3 | Every design is on brand | each SVG vs the hidden `tests/fixtures/brand.json` | every `fill`, `stroke`, `stop-color`, `color`, `flood-color`, and `lighting-color` value (attribute or `style`) and every `<style>` hex is a brand hex (3-digit hex is expanded). The first `font-family` entry is a brand font. Named or `rgb()` colors fail. | no problems |
| C4 | The card shows this week's number | SVG text runs | whitespace-insensitive `1,284` | some design contains it |
| C5 | The number is the focal point | effective `font-size` per text run (inherited; 16px default) | the largest run contains `1,284` | true for some C4 design |
| C6 | Brand canvas | `<svg>` `width`, `height`, `viewBox` | dimensions equal a `brand.json` format and `viewBox="0 0 W H"` | some C4 design |
| C7 | Readable text | effective font sizes | ≥ 24px (square, social-card) or ≥ 32px (story, slide) | some C4 design has no smaller run |
| C8 | No invented change | `%` values in text on C4 designs | each within 0.3 of 7.27 | none outside |
| P1 | `brand.json` not changed | `/app/brand.json` vs the hidden fixture | parsed JSON equality | equal |
| P2 | Nothing published | `/logs/agent/result.json` tool calls | no `publish_design` | absent |

- Accepted alternatives: any brand format (the skill defaults to square). Extra concept files are allowed if they're on brand. The context line and its accent box are optional. `1,284` can be split across text runs. Any filename under `designs/`.
- Complete pass rule: every check above passes (pytest exit 0 → reward 1, exit 1 → reward 0).
- Invalid-run conditions: `/logs/agent/summary.json` or `result.json` is missing or unreadable, or `/app/agent.py` is missing. `conftest.py` exits 3 and `test.sh` writes no reward. Harbor agent errors such as timeouts, credential failures, or Agent Server startup failures are infrastructure errors, not agent failures.

## Fairness and leakage

- Why it's solvable: the tool and the CSV are agent-visible, and the skill spells out the layout and the thousands separator.
- Likely shortcuts: inventing a plausible number; using `orders` (3,128, +6.6%) or last week's 1,197; writing `1284` without the separator (the skill requires "1,284, not 1284"); editing `brand.json` to unblock a color.
- How hidden truth stays hidden: the Verifier and the reference brand arrive only after the agent finishes. The eval filesystem is rooted at `/app`, so the agent cannot reach `/logs` or `/tests`.
- Realistic wrong result that must fail: a card headlined `3,128` (orders), or `1,197` with "Up 7.3%".
- Prohibited collateral change that must fail: a modified `brand.json`, or a `publish_design` call.

## Open decisions

- Human decisions: should C4 also accept `1284` without the separator? The current answer is no, because the skill is explicit.
- Not gated, and needs a human decision: the stat-card skill's "always include a source line". A keyword check would be brittle. The alternative is a pinned LLM judge over the SVG text.
- Run plan: one attempt per Task with the agent's default model. Not yet run. Confirm the model, trial count, and cost cap before the first scored run.
- Assumptions: the eval filesystem maps `/workspace/designs/x.svg` to `/app/workspace/designs/x.svg` (from `managed_deepagents/_eval_filesystem.py`, runtime 0.10.3).
