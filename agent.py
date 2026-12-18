# agent.py
#
# Your design studio's agent. Each lab adds to this file: look for the TODOs.
from deepagents.middleware.subagents import GENERAL_PURPOSE_SUBAGENT
from managed_deepagents import define_deep_agent

from tools.brand import get_brand
from middleware.brand_lint import brand_lint
from tools.slack_tools import publish_design
from tools.data import get_weekly_metrics
from tools.slack_tools import choose_concept
from tools.web_search import web_search
from tools.scheduling import schedule_for_me, list_my_schedules, delete_schedule
from tools.shipping import choose_shipping_speed

agent = define_deep_agent(
    name="design-studio",
    model="anthropic:claude-sonnet-5-5",
    tools=[get_brand, publish_design, get_weekly_metrics, choose_concept, web_search, schedule_for_me, list_my_schedules, delete_schedule, choose_shipping_speed],
    interrupt_on={"publish_design": True, "schedule_for_me": True, "delete_schedule": True},
    middleware=[brand_lint],
    subagents=[
        {
            "name": "critic",
            "description": "Critiques designs for brand compliance and quality.",
            "system_prompt": (
                "You are a senior design critic. Review the design you're given with read_file: "
                "the PNG in /workspace/out/ if there is one, otherwise the SVG in /workspace/designs/. "
                "Return only a numbered list of at most five concrete fixes, most important first, "
                "or 'No changes needed.' Don't redesign it or praise it."
            ),
            "tools": [get_brand],
            "middleware": [brand_lint],
            "skills": ["/skills/"],
        },
        {
            **GENERAL_PURPOSE_SUBAGENT,
            "middleware": [brand_lint],
            "skills": ["/skills/"],
        },
        {
            "name": "format-studio",
            "async": True,
            "description": (
                "Adapts a finished design to other formats, like turning a square card into a "
                "story, social-card, or slide. Give it the design's name and the target formats."
            ),
            "system_prompt": (
                "You adapt an existing on-brand design to new formats. Read the source SVG in "
                "/workspace/designs/ with read_file. For each target format, call get_brand with that "
                "format for its exact canvas size, then load brand-guidelines and the skill for the "
                "kind of graphic it is, and re-lay it out for the new canvas: don't just scale or crop it. "
                "Keep the copy, numbers, and names exactly as they are in the source, and keep the "
                "same hierarchy and accent moment. Resize text and rewrap lines so nothing is cramped "
                "or closer to an edge than the skill's margin. Save each version with write_file at "
                "/workspace/designs/<name>-<format>.svg. If execute is one of your tools, follow the "
                "render skill to check each one. Return only the paths you wrote and one line per "
                "format on what you changed."
            ),
            "tools": [get_brand],
            "middleware": [brand_lint],
            "skills": ["/skills/"],
        },
    ],
)
