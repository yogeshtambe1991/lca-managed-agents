#!/bin/bash
# Harbor Verifier entry point. pytest exit 0 -> reward 1, exit 1 (a check
# failed) -> reward 0. Any other exit code is a Verifier or infrastructure
# fault, so no reward is written and the trial is not scored.
mkdir -p /logs/verifier
cd /tests || exit 2

python -m pytest /tests -q 2>&1 | tee /logs/verifier/pytest.log
rc=${PIPESTATUS[0]}

case "$rc" in
  0) echo 1 > /logs/verifier/reward.txt ;;
  1) echo 0 > /logs/verifier/reward.txt ;;
  *)
    echo "verifier infrastructure error: pytest exited $rc; no reward written" >&2
    exit "$rc"
    ;;
esac
