"""Slack tools (Lab 3). You wire these in, but you don't need to change them.

- publish_design: posts a finished design's PNG to a public Slack channel. It's
  listed in `interrupt_on` (Lab 1), so a person approves every publish.
- choose_concept: an agent-owned interrupt. It posts its own Slack message with a
  button per concept, then pauses the run until someone clicks. interrupt_on can
  only show Approve and Reject, so a choice needs its own buttons.
"""

import json
import os
import uuid

import httpx
from langchain.tools import tool
from langgraph.types import interrupt
from langsmith import uuid7
from managed_deepagents import INTERRUPT_CORRELATION_KEY, ManagedDeepAgentRuntime, connections


def correlation_id_for(runtime: ManagedDeepAgentRuntime) -> str:
    """The same ID every time this tool call runs, so its resume can recognize its own buttons."""
    if runtime.tool_call_id is None:
        return str(uuid7())
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"design-studio-buttons:{runtime.tool_call_id}"))


def is_answer_to(runtime: ManagedDeepAgentRuntime, correlation_id: str) -> bool:
    """Whether this run was resumed by a click on the buttons posted with correlation_id."""
    event = runtime.channel.event or {}
    return event.get("type") == "user_prompt_response" and event.get("correlation_id") == correlation_id


async def post_buttons(
    runtime: ManagedDeepAgentRuntime, question: str, buttons: list[tuple[str, str]], correlation_id: str
) -> str | None:
    """Post the question with one button per (action_id, label) in the user's Slack thread.

    Returns Slack's error, or None when the message was posted.
    """
    event = runtime.channel.raw_event
    value = json.dumps({INTERRUPT_CORRELATION_KEY: correlation_id})
    elements = [
        {"type": "button", "action_id": action_id, "text": {"type": "plain_text", "text": label[:75]}, "value": value}
        for action_id, label in buttons
    ]
    token = await connections.get("mda/slack-bot-token", {"type": "agent"})
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            posted = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "channel": event["channel"],
                    "thread_ts": event.get("thread_ts") or event["ts"],
                    "text": question,
                    "blocks": [
                        {"type": "section", "text": {"type": "mrkdwn", "text": question}},
                        {"type": "actions", "elements": elements},
                    ],
                },
            )
        result = posted.json()
    except (httpx.HTTPError, ValueError) as error:
        return str(error) or type(error).__name__
    return None if result.get("ok") else str(result.get("error"))


@tool(parse_docstring=True)
async def publish_design(name: str, caption: str, runtime: ManagedDeepAgentRuntime) -> str:
    """Publish a finished design to the brand's public channel.

    Only publish when the user asks you to. A person approves every publish.

    Args:
        name: The design's name, like "launch-card". Its PNG must be at /workspace/out/<name>.png.
        caption: A short caption to post with the design.
    """
    channel_id = os.environ.get("PUBLIC_SLACK_CHANNEL_ID")
    if not channel_id:
        return f"Approved {name}. There's no public channel set up yet, so nothing was posted."

    png = (await runtime.backend.adownload_files([f"/workspace/out/{name}.png"]))[0]
    if png.error or png.content is None:
        return f"There's no PNG for {name!r} yet. Render it first."

    # Slack's upload flow: get an upload URL, send the file, then share it in the channel.
    token = await connections.get("mda/slack-bot-token", {"type": "agent"})
    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            upload = (await client.post(
                "https://slack.com/api/files.getUploadURLExternal",
                headers=headers,
                data={"filename": f"{name}.png", "length": str(len(png.content))},
            )).json()
            if not upload.get("ok"):
                return f"Couldn't publish {name}. Slack said: {upload.get('error')}"
            sent = await client.post(upload["upload_url"], content=png.content)
            if sent.status_code != 200:
                return f"Couldn't publish {name}: the file upload failed with HTTP {sent.status_code}."
            done = (await client.post(
                "https://slack.com/api/files.completeUploadExternal",
                headers=headers,
                json={"files": [{"id": upload["file_id"]}], "channel_id": channel_id, "initial_comment": caption},
            )).json()
    except (httpx.HTTPError, ValueError) as error:
        return f"Couldn't publish {name}: {error or type(error).__name__}"
    return f"Published {name} to Slack." if done.get("ok") else f"Couldn't publish {name}. Slack said: {done.get('error')}"


@tool(parse_docstring=True)
async def choose_concept(question: str, options: list[str], runtime: ManagedDeepAgentRuntime) -> str:
    """Ask the user to pick one concept, with a button for each option.

    Attach the concept images with upload_files before calling this.

    Args:
        question: The question to show, like "Which direction should I take?".
        options: Two to four short concept labels, like ["A: Bold type", "B: Big number"].
    """
    channel = runtime.channel
    if channel is None or channel.provider != "slack":
        return "Concept buttons only work in Slack. Ask the user in chat which concept they prefer."

    correlation_id = correlation_id_for(runtime)
    # On resume the tool runs again from the top, so don't post the buttons again for their own click.
    if not is_answer_to(runtime, correlation_id):
        buttons = [(f"concept-{i}", label) for i, label in enumerate(options)]
        error = await post_buttons(runtime, question, buttons, correlation_id)
        if error:
            return f"Couldn't post the concept buttons: {error}. Ask the user in chat which concept they prefer."

    response = interrupt({INTERRUPT_CORRELATION_KEY: correlation_id})
    action = str(response.get("action", "")) if isinstance(response, dict) else ""
    index = action.removeprefix("concept-")
    if index.isdigit() and int(index) < len(options):
        return f"The user chose: {options[int(index)]}"
    return f"Couldn't tell which concept the user picked ({action!r}). Ask them in chat."
