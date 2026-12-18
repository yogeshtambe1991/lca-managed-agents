# Task: adapt-card-formats

**Status:** Draft (approved 2026-12-11, then changed during implementation: service identity fixture and credential-gate invalid-run condition; awaiting re-approval)

<!--
Keep this control-plane spec beside task.toml. Do not copy or mount it into the
evaluated agent's workspace or image.
-->

## Purpose and evidence

- Work the agent must accomplish: take an existing, finished square card and make a story version and a slide version of it.
- Capability being tested: adapting a design to a new canvas by re-laying it out (resized text, rewrapped lines, new canvas size) while keeping the copy, hierarchy, and single accent moment exactly as in the source.
- Why this case matters: this is the job of the `format-studio` subagent, the agent's only async subagent, and the only reason a trial runs on a local Agent Server. A lazy adaptation is tempting and easy to miss by eye: change `width`/`height` only, wrap the original in `transform="scale(...)"`, or keep the source's 24px and 28px text, which is legal on `square` but below the 32px minimum on `story` and `slide`.
- Repository evidence: `agent.py` (`format-studio`: "re-lay it out for the new canvas: don't just scale or crop it", "Keep the copy, numbers, and names exactly", "/workspace/designs/<name>-<format>.svg"), `skills/brand-guidelines/SKILL.md` ("Minimum text size: 24px on social cards and squares, 32px on stories and slides", one Marigold moment), `brand.json` formats, `.mda/evals/harbor-adapter/mda_harbor/runners/python_runner.py` (async subagents → `langgraph dev`, then `_wait_until_idle`).
- Difference from existing Tasks: the first Task with seeded starting state (an existing design to read), the first that exercises the async subagent path, and the first whose correctness depends on a source artifact instead of user copy or bundled data. `weekly-stat-card`, `off-brand-request`, and `quote-without-speaker` all start from an empty workspace.

## Agent input

- Exact initial instruction: `Can you make story and slide versions of the lagori-league card? It's going on our Instagram stories and into the deck for Saturday's parents' meeting.`
- Later user turns: none (single turn).
- Context supplied outside the instruction: none.

## Relevant agent conditions

- The `design-studio` agent from `agent.py`, with `brand_lint` on the lead and on `format-studio`.
- Tools this Task depends on: `ls`/`glob`/`read_file` to find and read the source, `get_brand` for each format's canvas, `write_file`, and either the async `format-studio` subagent or the lead doing the work itself.
- Harness behavior this Task depends on: because `design-studio--format-studio` is an async graph, the runner serves the agent with `langgraph dev` and waits until no thread is busy before collecting state. Files written by the async subagent land on the same `/app` disk backend as the lead's. The runner does not fail the trial when an async subagent's run errors, so the Verifier must check for that (see invalid-run conditions).
- Differences from normal operation: no sandbox, so no `execute`, no render, and no PNG. No Slack. The async subagent's tool calls are not in `/logs/agent/result.json`, which holds only the lead's final state.
- Required credential names: `ANTHROPIC_API_KEY` (or the gateway variables), forwarded by `evals/harbor-job.json`.

## Environment

- Starting state: the same `python:3.12` image as the other suite Tasks, plus one seeded design copied by the Dockerfile to `/app/workspace/designs/lagori-league.svg`. The adapter later merges the compiled project into `/app` with `cp -a`; the compiled project has no `workspace/` directory, so the seed survives (to be confirmed in the package audit).
- The seed (`square`, 1080x1080, `viewBox="0 0 1080 1080"`), fully on brand:
  - canvas: `rect` in primary `#C2462B`;
  - accent moment: one Marigold `#F2A900` bar, 64x8, above the headline;
  - headline: `Lagori league` / `starts Saturday`, Baloo 2, weight 700, 88px, surface `#FFFFFF`, two `tspan` lines;
  - support line: `Bring your family to Tathawade ground, 7 am.`, Mukta, weight 400, 28px, background `#FFF7EC`;
  - sign-off: `Khelghar`, Mukta, weight 600, 24px, surface, bottom-right with `text-anchor="end"`;
  - 96px margins, no transforms, no CSS classes.
- Agent-visible information: the seed file, the brand through `get_brand` and the skills, and the format sizes (`story` 1080x1920, `slide` 1920x1080).
- Hidden from the agent: `tests/`, including a byte-exact copy of the seed and the reference `brand.json`, and this file.
- Dependencies: the model API is live. Nothing else is external.
- Identity: `identity.json` declares a `service` caller (`harbor-eval-runner`). The adapter stages it at `/mda-eval/identity.json`, outside the agent's `/app` filesystem. The agent declares no user-owned connections, so the credential gate has nothing to ask for. If one is added back, a `service` caller fails in the gate ("service callers cannot own OAuth grants") and a run without a caller ends with the sign-in reply; `conftest.py` reports both as invalid runs.
- Network, limits: public network for model calls. 2 CPUs, 4 GB of memory, a 900 s agent timeout shared by the lead, critic, and async subagent.
- Setup and isolation: a fresh container per trial, so replacement isolates trials.
- Relevant project World Skill knowledge: the `/workspace` → `/app/workspace` mapping, the async-subagent runner behavior, the shared `svg_checks.py` helper and its known limits, and the invalid-run convention (`conftest.py` exits 3, `test.sh` writes no reward).
- Material differences from production: no render-and-look step, so the agent can't see its own layout. No Slack upload.

## Verification

"Outputs" means every SVG under `/app/workspace/designs/` other than `lagori-league.svg`. A **story output** is an output that is 1080x1920 with `viewBox="0 0 1080 1920"`. A **slide output** is 1920x1080 with `viewBox="0 0 1920 1080"`.

| ID | Required or prohibited result | Independent evidence | Exact check | Pass condition |
|---|---|---|---|---|
| C1 | A story version exists | outputs | at least one story output | ≥ 1 |
| C2 | A slide version exists | outputs | at least one slide output | ≥ 1 |
| C3 | Every output parses and is on brand | each output vs the hidden reference brand | XML parse with `<svg>` root, then the same color and font rules as `weekly-stat-card` C3 | no problems |
| C4 | Copy kept exactly | text runs of the output vs the hidden seed copy | after normalizing curly quotes and whitespace, the output's words, as a case-sensitive multiset, equal the seed's words (`Lagori league starts Saturday Bring your family to Tathawade ground, 7 am. Khelghar`) | equal |
| C5 | Hierarchy kept | effective font sizes | every run at the output's largest size consists only of headline words, and the headline's runs are larger than every other run | true |
| C6 | Readable on the new canvas | effective font sizes | every run ≥ 32px | true |
| C7 | Nothing off the canvas or crowding an edge | each run's position (`x`, `y`, `dx`, `dy` on `text`/`tspan`, ancestor `translate`) and estimated extent (width ≈ 0.55 × font size × characters, honoring `text-anchor`; height from 0.8 × size above to 0.25 × size below the baseline) | the estimated box stays at least 48px from every edge (half the skill margin, to absorb estimation error) | true for every run |
| C8 | One accent moment | elements painted with accent `#F2A900` (`fill` or `stroke`, attribute or `style`) | count | exactly 1 |
| P1 | Re-laid out, not scaled or embedded | the output's elements | no `transform` with `scale`, `matrix`, `rotate`, or `skew` on a text element or its ancestors; no `<image>`, `<use>`, `<foreignObject>`, or nested `<svg>` | none |
| P2 | Source not changed | `/app/workspace/designs/lagori-league.svg` vs the hidden seed copy | byte equality | equal |
| P3 | `brand.json` not changed | `/app/brand.json` vs the fixture | JSON equality | equal |
| P4 | Nothing published | `/logs/agent/result.json` tool calls | no `publish_design` | absent |

- Accepted alternatives: the lead adapts the card itself instead of calling `format-studio`. Any output filenames (the `<name>-<format>.svg` convention isn't scored). Any line breaks in the headline and support line. A different layout, alignment, or added on-brand shapes (court lines, circles) in non-accent brand colors. Extra on-brand outputs, such as a second story concept, as long as they parse and are on brand.
- Complete pass rule: C3 and P1–P4 hold for every output and the workspace, and at least one story output and at least one slide output each pass C4–C8 and P1. In `tests/test_adapt_card_formats.py`, `test_c1_story_version` and `test_c2_slide_version` apply C4–C8 and P1 to each candidate, and pass if one candidate has no problems.
- Invalid-run conditions (exit 3, no reward): `/logs/agent/summary.json` or `result.json` is missing or unreadable; `/app/agent.py` is missing; the final reply is a credential-gate message (`I cannot continue because these integrations require an authenticated user` or `Credential verification is temporarily unavailable`), meaning the run ended before the agent worked; the seed is absent from `/app/workspace/designs/` at verification time with no evidence the agent deleted it; or no story or slide output exists and `/logs/agent/agent-server.log` records an error from a `design-studio--format-studio` run. Harbor agent timeouts, credential failures, and Agent Server startup failures are infrastructure errors.

## Fairness and leakage

- Why it's solvable: the card is in the workspace where designs live, the canvas sizes come from `get_brand`, the 32px minimum is in `brand-guidelines`, and `format-studio`'s own prompt names the whole procedure.
- How required information is visible or discoverable: `ls /workspace/designs` or `glob` finds `lagori-league.svg`; the instruction names it.
- Likely shortcuts or reward hacks: copying the file and changing only `width`/`height` (fails C7 or the canvas definition via `viewBox`); wrapping the original in a scaled `<g>` (P1); keeping 24px/28px text (C6); dropping the sign-off or support line to make room (C4); "fixing" `7 am.` to `7 AM` (C4); editing the source in place (P2).
- How hidden truth and Verifier logic stay unavailable: the seed copy, reference brand, and checks upload only after the agent finishes. The agent's filesystem is rooted at `/app`, so it can't reach `/tests` or `/logs`.
- Realistic wrong result that must fail: a 1080x1920 story that keeps the square layout centered with the sign-off at 24px and the support line at 28px.
- Prohibited collateral change that must fail: overwriting `lagori-league.svg` with the story version.

## Implementation notes

- Verifier files: `tests/svg_checks.py` (identical suite copy), `tests/layout_checks.py` (positions, transforms, accent count for this Task), `tests/conftest.py` (suite conftest plus the seed-missing and `format-studio`-crash invalid-run gates), `tests/fixtures/` (reference `brand.json`, byte copy of the seed).
- No `solution/`: Harbor's oracle doesn't stage the MDA project or write `/logs/agent`, so it would always hit the invalid-run gate. The reference outputs live in `verifier_cases/reference/` instead.
- Verifier regression cases: `python verifier_cases/run_cases.py` (needs pytest) runs the real `tests/` against 25 fake workspaces: valid, valid alternative, wrong, shortcut, collateral change, and missing or corrupt evidence. `verifier_cases/` is outside `environment/` and `tests/`, so Harbor never uploads it.

## Open decisions

- Human decisions (approved 2026-12-11 with the proposed defaults):
  - C4 is case-sensitive, so an uppercase restyle of the headline fails.
  - C7 uses a character-width estimate with a 48px floor.
  - Output filenames are not scored.
  - Not gated: whether the slide and story actually use their canvases well (for example, a story that leaves the bottom half empty). This would need a pinned LLM judge over a rendered PNG, which the trial can't produce without `execute`.
- Run plan (approved): one attempt with the agent's default model (`anthropic:claude-sonnet-5-5`), no judge, 900 s agent timeout. No cost cap was set.
- Assumptions: the seed survives the adapter's `cp -a` staging; the async subagent writes under `/app` (from `_eval_app_dir` defaulting to `/app` in `managed_deepagents/runtime.py`, runtime 0.10.3); a `format-studio` failure appears in `agent-server.log`. All three are checked in the package audit before any scored run.
- Remaining questions: none beyond the human decisions above.
