from langchain.tools import tool
from langgraph.types import interrupt
from managed_deepagents import INTERRUPT_CORRELATION_KEY, ManagedDeepAgentRuntime

from tools.slack_tools import correlation_id_for, is_answer_to, post_buttons

SPEEDS = {
    "shipping-standard": "Standard",
    "shipping-express": "Express",
    "shipping-overnight": "Overnight",
}


@tool(parse_docstring=True)
async def choose_shipping_speed(question: str, runtime: ManagedDeepAgentRuntime) -> str:
    """Ask the user to pick a shipping speed: Standard, Express, or Overnight.

    Args:
        question: The question to show, like "How fast should we ship your order?".
    """
    channel = runtime.channel
    if channel is None or channel.provider != "slack":
        return "Shipping buttons only work in Slack. Ask the user in chat: Standard, Express, or Overnight?"

    correlation_id = correlation_id_for(runtime)
    # On resume the tool runs again from the top, so don't post the buttons again for their own click.
    if not is_answer_to(runtime, correlation_id):
        error = await post_buttons(runtime, question, list(SPEEDS.items()), correlation_id)
        if error:
            return f"Couldn't post the shipping buttons: {error}. Ask the user in chat: Standard, Express, or Overnight?"

    response = interrupt({INTERRUPT_CORRELATION_KEY: correlation_id})
    action = response.get("action") if isinstance(response, dict) else None
    speed = SPEEDS.get(action)
    if speed is None:
        return f"Couldn't tell which shipping speed the user picked ({action!r}). Ask them in chat."
    return f"The user chose {speed} shipping."
