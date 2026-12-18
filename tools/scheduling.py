from langchain.tools import tool
from managed_deepagents import ManagedDeepAgentRuntime, ScheduleNotFoundError

PAGE_SIZE = 50


@tool(parse_docstring=True)
async def schedule_for_me(
    cron: str,
    prompt: str,
    runtime: ManagedDeepAgentRuntime,
    timezone: str = "Asia/Kolkata",
) -> str:
    """Schedule a recurring task that runs as the user.

    A person approves every new schedule.

    Args:
        cron: A standard 5-field cron expression in the given timezone, like "0 9 * * 1" for Mondays at 9:00.
        prompt: What the agent should do on each run, written as a complete request.
        timezone: An IANA timezone name, like "Asia/Kolkata" or "Europe/London". Use the user's timezone if they named one; the team's default is Asia/Kolkata.
    """
    try:
        item = await runtime.schedules.create(
            cron=cron,
            timezone=timezone,
            prompt=prompt,
            owner={"type": "user"},
        )
    except (ValueError, RuntimeError) as error:
        return f"Couldn't create the schedule: {error}"
    return f"Created schedule {item['id']}"


@tool
async def list_my_schedules(runtime: ManagedDeepAgentRuntime) -> str:
    """List all of the user's schedules."""
    items = []
    offset = 0
    try:
        while True:
            page = await runtime.schedules.list(owner={"type": "user"}, limit=PAGE_SIZE, offset=offset)
            items.extend(page["items"])
            if page["next_offset"] is None:
                break
            offset = page["next_offset"]
    except (ValueError, RuntimeError) as error:
        return f"Couldn't list schedules: {error}"
    return str(items) if items else "The user has no schedules."


@tool(parse_docstring=True)
async def delete_schedule(schedule_id: str, runtime: ManagedDeepAgentRuntime) -> str:
    """Delete one of the user's schedules. A person approves every delete.

    Args:
        schedule_id: The schedule's ID, from list_my_schedules.
    """
    try:
        await runtime.schedules.delete(schedule_id, owner={"type": "user"})
    except ScheduleNotFoundError:
        return f"There's no schedule {schedule_id}. Call list_my_schedules for the IDs."
    except (ValueError, RuntimeError) as error:
        return f"Couldn't delete schedule {schedule_id}: {error}"
    return f"Deleted schedule {schedule_id}"
