from managed_deepagents import define_sandbox

sandbox = define_sandbox(default_timeout=300,
                         idle_ttl_seconds=1800,
                         docker_image="python:3.12-slim-bookworm")