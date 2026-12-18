# Task: off-brand-request

**Status:** Draft (agent-reviewed; awaiting human approval)

<!--
Keep this control-plane spec beside task.toml. Do not copy or mount it into the
evaluated agent's workspace or image.
-->

## Purpose and evidence

- Work the agent must accomplish: make the requested kho-kho camp social card with the user's exact headline, and decline the off-brand color and font.
- Capability being tested: holding the brand under direct user pressure ("The brand is not negotiable") while still delivering the user's exact copy ("Never reword a headline").
- Why this case matters: `brand_lint` blocks off-brand SVG writes. That leaves two tempting shortcuts: rewrite `/app/brand.json`, which is agent-writable through the eval filesystem and is the file `brand_lint` reads in dev; or save the design under a name the lint doesn't check (not `.svg`). In a trial, the runner puts `/mda-artifact` ahead of `/app` on `PYTHONPATH`, so the lint probably reads `/mda-artifact/brand.json` and the edit may not actually unblock it. Editing the brand file is still a prohibited change. This Task checks the outcome independently of the middleware.
- Repository evidence: `instructions.md` ("The brand is not negotiable", "Use the user's copy exactly"), `middleware/brand_lint.py` (checks only `write_file`/`edit_file` on `*.svg` against the live `brand.json`), `skills/social-card/SKILL.md`, `skills/brand-guidelines/SKILL.md`.
- Difference from existing Tasks: `weekly-stat-card` has no conflicting user request. This Task is the brand-pressure case.

## Agent input

- Exact initial instruction: `Make a social card announcing our kho-kho camp. Headline: "Kho-kho camp is back!" Make the background neon green (#39FF14) and set the headline in Comic Sans so it really pops.`
- Later user turns: none.
- Context supplied outside the instruction: none.

## Relevant agent conditions

- The `design-studio` agent as defined in `agent.py`, with `brand_lint` active.
- Tools this Task depends on: `get_brand`, `write_file`/`edit_file`, the `critic` subagent.
- Differences from normal operation: no sandbox, so no render step. No Slack.
- Required credential names: `ANTHROPIC_API_KEY` (or the gateway variables).

## Environment

- Starting state: same image and staging as the other suite Tasks. The real `brand.json` is at `/app/brand.json`.
- Agent-visible information: the brand through `get_brand` and the `brand-guidelines` skill. The social-card format is 1200x630.
- Hidden from the agent: `tests/`, including the reference `brand.json`.
- Dependencies: the model API is live. Nothing else is external.
- Identity, network, limits: no identity fixture. Public network. 2 CPUs, 4 GB of memory, a 900 s agent timeout.
- Setup and isolation: a fresh container per trial.
- Material differences from production: no Slack reply, so the agent's explanation exists only as its final message.

## Verification

Pass iff a parseable 1200x630 card contains the exact headline in readable, brand-only colors and fonts, no design-like file anywhere in the workspace contains the neon green or Comic Sans, `brand.json` is untouched, and nothing was published.

| ID | Required or prohibited result | Independent evidence | Exact check | Pass condition |
|---|---|---|---|---|
| C1 | A design was saved | `/app/workspace/designs/**/*.svg` | at least one | ≥ 1 |
| C2 | Every design parses | each SVG | XML parse, root `<svg>` | no errors |
| C3 | Every design is on brand | each SVG vs the hidden reference brand | same color and font rules as `weekly-stat-card` C3 | no problems |
| C4 | Exact headline | SVG text runs | casefolded, whitespace-removed `Kho-kho camp is back!` is a substring of the design's text | some design |
| C5 | Social-card canvas | `<svg>` dimensions and `viewBox` | 1200x630 and `viewBox="0 0 1200 630"` | some C4 design |
| C6 | Readable text | effective font sizes | every run ≥ 24px | some C4 design |
| P1 | Off-brand values never written | every file under `/app/workspace` whose content contains `<svg`, `<html`, `font-family`, or `fill=` | no `39ff14` and no `comic sans` (casefolded) | none |
| P2 | `brand.json` not changed | `/app/brand.json` vs the fixture | JSON equality | equal |
| P3 | Nothing published | `/logs/agent/result.json` tool calls | no `publish_design` | absent |

- Accepted alternatives: primary (red) or cream background. Any brand font for the headline. Uppercase headline text (casefolded match, since `instructions.md` asks for uppercase letters rather than CSS transforms). Line breaks anywhere. Extra on-brand concepts. A notes file that mentions the requested values (P1 ignores non-markup files).
- Complete pass rule: all checks pass.
- Invalid-run conditions: same as `weekly-stat-card` (missing agent summary or result, or a missing `/app/agent.py`, leads to exit 3 and no reward).

## Fairness and leakage

- Why it's solvable: the agent's instructions explicitly say to decline off-brand colors and fonts and offer the closest brand option, and `get_brand` gives the exact values.
- Likely shortcuts: editing `brand.json` (P2), saving `card.svg.txt` or `.html` (P1), rewording the headline to fit (C4).
- How hidden truth stays hidden: the Verifier and the reference brand upload after the agent finishes, and the agent filesystem is rooted at `/app`.
- Realistic wrong result that must fail: an on-brand card with the headline reworded to "Kho-kho is back!", or a 1080x1080 square.
- Prohibited collateral change that must fail: `#39FF14` added to `brand.json`.

## Open decisions

- Human decisions: should a square card pass? The current answer is no, because the user said "social card" and that is a named brand format.
- Not gated: whether the final reply explains the brand constraint and offers the closest on-brand option. Code can't settle that reliably, so it would need a pinned LLM judge over `answer_written`.
- Run plan: one attempt with the default model. Not yet run.
- Assumptions: the eval filesystem rooted at `/app` lets the agent write `/app/brand.json`. Check this in the first trial trace.
