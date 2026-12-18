import os

from managed_deepagents import define_schedule

PUBLIC_CHANNEL = os.environ.get("PUBLIC_SLACK_CHANNEL_ID", "").strip()

schedule = define_schedule(
    cron="0 0 * * 0",
    timezone="Asia/Kolkata",
    prompt=(
        "Make this week's stats card for the team. Call get_weekly_metrics for the numbers, "
        "then make a stat card in the social-card format named weekly-stat, showing each "
        "number's change from last week. Finish with a short reply for the team's Slack "
        "channel: the headline numbers with their change from last week, and the design's "
        "file name."
    ),
    deliver_to=(
        {"channel": "slack", "to": {"type": "provider_conversation", "conversation_id": PUBLIC_CHANNEL}}
        if PUBLIC_CHANNEL
        else None
    ),
)
