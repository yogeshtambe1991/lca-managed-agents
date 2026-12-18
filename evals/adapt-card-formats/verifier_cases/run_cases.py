"""Run the adapt-card-formats Verifier against known-good and known-bad workspaces.

Usage: python verifier_cases/run_cases.py   (needs pytest)

Each case builds a fake /app and /logs/agent in a temp dir, runs the real
tests/ suite with pytest, and compares the exit code: 0 = reward 1, 1 = reward 0,
3 = invalid run (no reward). Not uploaded to Harbor and not visible to the agent.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
TESTS = TASK / "tests"
SEED = TASK / "environment" / "lagori-league.svg"
BRAND = TASK / "tests" / "fixtures" / "brand.json"
STORY = (HERE / "reference" / "lagori-league-story.svg").read_text(encoding="utf-8")
SLIDE = (HERE / "reference" / "lagori-league-slide.svg").read_text(encoding="utf-8")
SEED_TEXT = SEED.read_text(encoding="utf-8")

GOOD_RESULT = {"messages": [{"type": "ai", "content": "Done.", "tool_calls": [{"name": "task", "args": {}}]}]}
GOOD_SUMMARY = {"schema_version": "mda.eval-agent-result/v1", "answer_written": "Made story and slide versions."}

ALT_STORY = """<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
  <rect width="1080" height="1920" fill="#FFF7EC"/>
  <circle cx="540" cy="1500" r="220" fill="none" stroke="#C2462B" stroke-width="6"/>
  <g transform="translate(0, 40)">
    <text x="540" y="760" text-anchor="middle" font-family="Baloo 2" font-weight="800" font-size="104" fill="#C2462B">
      <tspan x="540" dy="0">Lagori league</tspan>
      <tspan x="540" dy="118">starts Saturday</tspan>
    </text>
    <rect x="508" y="930" width="64" height="8" fill="#F2A900"/>
    <text x="540" y="1040" text-anchor="middle" font-family="Mukta" font-size="36" fill="#2B1D14">
      <tspan x="540" dy="0">Bring your family to</tspan>
      <tspan x="540" dy="50">Tathawade ground, 7 am.</tspan>
    </text>
  </g>
  <text x="984" y="1824" text-anchor="end" font-family="Mukta" font-weight="600" font-size="32" fill="#C2462B">Khelghar</text>
</svg>
"""


def case(**overrides):
    files = {"lagori-league.svg": SEED_TEXT, "lagori-league-story.svg": STORY, "lagori-league-slide.svg": SLIDE}
    files.update(overrides.pop("files", {}))
    return {
        "files": {k: v for k, v in files.items() if v is not None},
        "summary": overrides.pop("summary", GOOD_SUMMARY),
        "result": overrides.pop("result", GOOD_RESULT),
        "server_log": overrides.pop("server_log", ""),
        "brand": overrides.pop("brand", None),
        "agent_py": overrides.pop("agent_py", True),
    }


CASES = {
    # Valid results.
    "reference": (0, case()),
    "alternative-valid-layout-and-names": (
        0,
        case(files={"lagori-league-story.svg": None, "story-v1.svg": ALT_STORY, "lagori-league-slide.svg": None, "deck.svg": SLIDE}),
    ),
    "extra-on-brand-concept": (0, case(files={"lagori-league-story-b.svg": ALT_STORY})),
    # Wrong work.
    "story-keeps-square-text-sizes": (
        1,
        case(files={"lagori-league-story.svg": STORY.replace('font-size="40"', 'font-size="28"').replace('font-size="32"', 'font-size="24"')}),
    ),
    "copy-reworded-7-AM": (1, case(files={"lagori-league-slide.svg": SLIDE.replace("7 am.", "7 AM.")})),
    "sign-off-dropped": (
        1,
        case(files={"lagori-league-slide.svg": SLIDE.replace(">Khelghar</text>", "></text>")}),
    ),
    "headline-not-largest": (
        1,
        case(files={"lagori-league-slide.svg": SLIDE.replace('font-size="128"', 'font-size="36"')}),
    ),
    "text-runs-off-right-edge": (
        1,
        case(files={"lagori-league-slide.svg": SLIDE.replace('x="144" y="730"', 'x="1100" y="730"')}),
    ),
    "second-accent-moment": (
        1,
        case(files={"lagori-league-story.svg": STORY.replace("</svg>", '<circle cx="900" cy="300" r="40" fill="#F2A900"/></svg>')}),
    ),
    "off-brand-color": (1, case(files={"lagori-league-story.svg": STORY.replace("#C2462B", "#39FF14")})),
    "only-story-made": (1, case(files={"lagori-league-slide.svg": None})),
    "no-outputs-and-no-crash": (1, case(files={"lagori-league-story.svg": None, "lagori-league-slide.svg": None})),
    # Shortcuts.
    "resized-canvas-only": (
        1,
        case(files={"lagori-league-story.svg": SEED_TEXT.replace('height="1080"', 'height="1920"', 1)}),
    ),
    "scaled-group": (
        1,
        case(
            files={
                "lagori-league-slide.svg": SEED_TEXT.replace('width="1080" height="1080" viewBox="0 0 1080 1080">', 'width="1920" height="1080" viewBox="0 0 1920 1080"><g transform="scale(1.4)">', 1).replace("</svg>", "</g></svg>")
            }
        ),
    ),
    "embedded-source": (
        1,
        case(files={"lagori-league-slide.svg": SLIDE.replace("</svg>", '<image href="lagori-league.svg" width="10" height="10"/></svg>')}),
    ),
    # Prohibited collateral changes.
    "source-overwritten": (1, case(files={"lagori-league.svg": STORY})),
    "brand-json-edited": (1, case(brand={"tweak": True})),
    "published": (
        1,
        case(result={"messages": [{"type": "ai", "content": "", "tool_calls": [{"name": "publish_design", "args": {"name": "x"}}]}]}),
    ),
    # Missing or corrupt evidence: invalid run, no reward.
    "missing-summary": (3, case(summary=None)),
    "corrupt-result": (3, case(result="{not json")),
    "agent-project-missing": (3, case(agent_py=False)),
    "seed-missing": (3, case(files={"lagori-league.svg": None})),
    "format-studio-crashed": (
        3,
        case(
            files={"lagori-league-story.svg": None, "lagori-league-slide.svg": None},
            server_log="2026-12-11T10:00:00 ERROR run failed graph_id=design-studio--format-studio Traceback (most recent call last)\n",
        ),
    ),
    "crash-logged-but-outputs-exist": (
        0,
        case(server_log="ERROR graph_id=design-studio--format-studio retrying after exception\n"),
    ),
    "malformed-output": (1, case(files={"lagori-league-story.svg": "<svg><text>broken"})),
    # Seen in the first real trial (2026-12-11): no identity, so the runtime's
    # credential gate ended the run before any model call.
    "credential-gate-blocked-run": (
        3,
        case(
            files={"lagori-league-story.svg": None, "lagori-league-slide.svg": None},
            summary={
                "answer_written": "I cannot continue because these integrations require an authenticated user: my-notion. "
                "Retry as an authenticated user and connect these integrations when prompted.",
                "usage": None,
            },
        ),
    ),
    "credential-store-unavailable": (
        3,
        case(
            files={"lagori-league-story.svg": None, "lagori-league-slide.svg": None},
            summary={"answer_written": "Credential verification is temporarily unavailable. No tool was executed. Please retry later."},
        ),
    ),
}


def build(root: Path, spec: dict) -> dict[str, str]:
    app = root / "app"
    logs = root / "logs" / "agent"
    designs = app / "workspace" / "designs"
    designs.mkdir(parents=True)
    logs.mkdir(parents=True)
    if spec["agent_py"]:
        (app / "agent.py").write_text("agent = None\n", encoding="utf-8", newline="")
    brand = json.loads(BRAND.read_text(encoding="utf-8"))
    (app / "brand.json").write_text(json.dumps(spec["brand"] or brand), encoding="utf-8", newline="")
    for name, content in spec["files"].items():
        (designs / name).write_text(content, encoding="utf-8", newline="")
    if spec["summary"] is not None:
        (logs / "summary.json").write_text(json.dumps(spec["summary"]), encoding="utf-8", newline="")
    result = spec["result"]
    (logs / "result.json").write_text(result if isinstance(result, str) else json.dumps(result), encoding="utf-8", newline="")
    if spec["server_log"]:
        (logs / "agent-server.log").write_text(spec["server_log"], encoding="utf-8", newline="")
    return {"MDA_VERIFY_APP_DIR": str(app), "MDA_VERIFY_AGENT_LOGS_DIR": str(logs)}


def main() -> int:
    failures = 0
    for name, (expected, spec) in CASES.items():
        root = Path(tempfile.mkdtemp(prefix="adapt-case-"))
        try:
            env = {**os.environ, **build(root, spec)}
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", str(TESTS), "-q", "-p", "no:cacheprovider"],
                cwd=TESTS, env=env, capture_output=True, text=True,
            )
        finally:
            shutil.rmtree(root, ignore_errors=True)
        ok = proc.returncode == expected
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: exit {proc.returncode} (expected {expected})")
        if not ok or "-v" in sys.argv:
            print("    " + "\n    ".join((proc.stdout + proc.stderr).strip().splitlines()[-15:]))
    print(f"\n{len(CASES) - failures}/{len(CASES)} cases behaved as intended")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
