"""Search the web with Tavily.

Lets the agent look up current facts, quotes, and references before it designs.
Needs TAVILY_API_KEY in the environment.
"""

from __future__ import annotations

import json
import os
from typing import Literal

import httpx
from langchain.tools import tool

TAVILY_URL = "https://api.tavily.com/search"


@tool
def web_search(
    query: str,
    max_results: int = 5,
    topic: Literal["general", "news", "finance"] = "general",
) -> str:
    """Search the web and get a short answer plus the top results.

    Use this for facts, quotes, statistics, or news the brand file and bundled
    data don't cover. Cite the result URLs when you use what you find.

    Args:
        query: What to search for.
        max_results: How many results to return, 1 to 10.
        topic: "news" for recent events, "finance" for markets, otherwise "general".
    """
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "Web search isn't set up: TAVILY_API_KEY is missing."

    try:
        response = httpx.post(
            TAVILY_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "query": query,
                "max_results": max(1, min(max_results, 10)),
                "topic": topic,
                "include_answer": True,
            },
            timeout=30,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        return f"Web search failed ({e.response.status_code}): {e.response.text[:200]}"
    except httpx.HTTPError as e:
        return f"Web search failed: {e}"

    data = response.json()
    return json.dumps(
        {
            "answer": data.get("answer"),
            "results": [
                {"title": r.get("title"), "url": r.get("url"), "content": r.get("content")}
                for r in data.get("results", [])
            ],
        },
        indent=2,
    )
