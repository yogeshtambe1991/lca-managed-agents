"""Stop with no reward when the agent's run left no readable evidence.

A missing summary or result means the Harness or runner failed, which is an
infrastructure error, not a wrong design. Exit code 3 tells test.sh to write no
reward.
"""

import pytest

from svg_checks import APP_DIR, InfrastructureError, final_answer, load_agent_result, load_agent_summary

INFRASTRUCTURE_EXIT_CODE = 3
# Replies written by the MDA credential gate (managed_deepagents/_credential_gate.py),
# not by the model: the run ended before the agent could work.
CREDENTIAL_GATE_REPLIES = (
    "I cannot continue because these integrations require an authenticated user",
    "Credential verification is temporarily unavailable",
)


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


@pytest.fixture(scope="session")
def agent_summary():
    return load_agent_summary()


@pytest.fixture(scope="session")
def agent_result():
    return load_agent_result()
