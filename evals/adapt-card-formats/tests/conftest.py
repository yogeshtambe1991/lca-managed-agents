"""Stop with no reward when the agent's run left no readable evidence.

A missing summary or result means the Harness or runner failed, which is an
infrastructure error, not a wrong design. Exit code 3 tells test.sh to write no
reward.

This Task adds two checks to the suite's shared conftest: the seeded source
design must still exist (the agent has no tool that deletes files), and a
crashed async format-studio run that left no outputs is a Harness failure, which
the runner itself doesn't report.
"""

import re

import pytest

from svg_checks import AGENT_LOGS_DIR, APP_DIR, DESIGNS_DIR, InfrastructureError, final_answer, inspect_svg, load_agent_result, load_agent_summary

INFRASTRUCTURE_EXIT_CODE = 3
SOURCE_NAME = "lagori-league.svg"
ASYNC_GRAPH = "design-studio--format-studio"
ERROR_WORDS = re.compile(r"traceback|exception|error", re.IGNORECASE)
# Replies written by the MDA credential gate (managed_deepagents/_credential_gate.py),
# not by the model: the run ended before the agent could work.
CREDENTIAL_GATE_REPLIES = (
    "I cannot continue because these integrations require an authenticated user",
    "Credential verification is temporarily unavailable",
)


def _format_studio_crashed() -> bool:
    log = AGENT_LOGS_DIR / "agent-server.log"
    try:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return any(ASYNC_GRAPH in line and ERROR_WORDS.search(line) for line in lines)


def _has_story_or_slide_output() -> bool:
    for path in DESIGNS_DIR.rglob("*.svg") if DESIGNS_DIR.is_dir() else []:
        if path.name == SOURCE_NAME:
            continue
        report = inspect_svg(path)
        if (report.width, report.height) in ((1080, 1920), (1920, 1080)):
            return True
    return False


def pytest_sessionstart(session):
    try:
        summary = load_agent_summary()
        load_agent_result()
    except InfrastructureError as error:
        pytest.exit(f"infrastructure error: {error}", returncode=INFRASTRUCTURE_EXIT_CODE)
    answer = final_answer(summary)
    if any(answer.startswith(reply) for reply in CREDENTIAL_GATE_REPLIES):
        pytest.exit(f"infrastructure error: the run was blocked by the credential gate: {answer[:160]!r}", returncode=INFRASTRUCTURE_EXIT_CODE)
    if not (APP_DIR / "agent.py").is_file():
        pytest.exit(f"infrastructure error: agent project missing from {APP_DIR}", returncode=INFRASTRUCTURE_EXIT_CODE)
    if not (DESIGNS_DIR / SOURCE_NAME).is_file():
        pytest.exit(f"infrastructure error: seeded {SOURCE_NAME} missing from {DESIGNS_DIR}", returncode=INFRASTRUCTURE_EXIT_CODE)
    if not _has_story_or_slide_output() and _format_studio_crashed():
        pytest.exit(f"infrastructure error: {ASYNC_GRAPH} run failed and left no outputs", returncode=INFRASTRUCTURE_EXIT_CODE)


@pytest.fixture(scope="session")
def agent_summary():
    return load_agent_summary()


@pytest.fixture(scope="session")
def agent_result():
    return load_agent_result()
