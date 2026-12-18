FROM python:3.12

# The MDA adapter stages the compiled agent into /app and pip-installs its
# runtime at trial setup. design-studio has an async subagent (format-studio),
# so the trial runner serves the agent with `langgraph dev`, which needs the CLI.
# pytest runs the Verifier.
RUN pip install --no-cache-dir "langgraph-cli[inmem]==0.5.1" "pytest==9.1.1"

WORKDIR /app
