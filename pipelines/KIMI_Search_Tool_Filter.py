"""
title: KIMI Search Tool Filter
author: Shirasawa
author_url: https://github.com/ShirasawaSama
version: 1.0.0
license: Apache License 2.0
description: Replacing web_search tool with KIMI internal search tool
"""

from typing import Callable
import requests
from pydantic import BaseModel


class Filter:
    class Valves(BaseModel):
        BASE_URL: str = ""
        API_KEY: str = ""
        MODEL: str = ""

    def __init__(self):
        self.valves = self.Valves()

    async def inlet(self, body: dict, __event_emitter__: Callable) -> dict:
        if (
            self.valves.BASE_URL
            and self.valves.API_KEY
            and body.get("features", {}).pop("web_search")
        ):
            await __event_emitter__(
                {
                    "type": "status",
                    "data": {
                        "action": "web_search",
                        "description": "Searching the web",
                        "done": False,
                    },
                }
            )

            r = requests.post(
                url=f"{self.valves.BASE_URL}/chat/completions",
                json={
                    "model": self.valves.MODEL or body.get("model", ""),
                    "messages": body.get("messages", []),
                    "tools": [
                        {
                            "type": "builtin_function",
                            "function": {"name": "$web_search"},
                        }
                    ],
                    "stream": False,
                },
                headers={
                    "Authorization": f"Bearer {self.valves.API_KEY}",
                    "Content-Type": "application/json",
                },
            )

            r.raise_for_status()
            response = r.json()

            has_web_search = False
            messages = body.setdefault("messages", [])
            choice = response["choices"][0]
            finish_reason = choice["finish_reason"]
            if finish_reason == "tool_calls":
                for tool_call in choice["message"]["tool_calls"]:
                    tool_call_name = tool_call["function"]["name"]
                    if tool_call_name == "$web_search":
                        has_web_search = True
                        messages.append(choice["message"])
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call["id"],
                                "name": tool_call_name,
                                "content": tool_call["function"]["arguments"],
                            }
                        )

            if has_web_search:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "action": "web_search",
                            "description": "联网搜索成功",
                            "done": True,
                        },
                    }
                )
                body.setdefault("tools", []).append(
                    {
                        "type": "builtin_function",
                        "function": {"name": "$web_search"},
                    }
                )

        return body
