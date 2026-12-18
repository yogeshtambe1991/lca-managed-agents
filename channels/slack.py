from managed_deepagents import channels

channel = channels.slack(
    name='Design Studio',
    description='"Makes on-brand graphics. Ask me for a card, a chart, or a slide."',
    background_color='#36a64f',
    trigger_on_all_messages=False,
)
