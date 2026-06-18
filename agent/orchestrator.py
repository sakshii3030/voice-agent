"""Reusable text agent loop: user text -> LLM -> MCP tools -> final reply.
These are the two external systems this agent uses:
LLMClient talks to OpenRouter/the model
MCPRuntime talks to the MCP tools"""

import json

from agent.config import MAX_TOOL_ROUNDS
from agent.llm_client import LLMClient
from agent.mcp_client import MCPRuntime
from agent.prompts import SYSTEM_PROMPT
from agent.schema_utils import serialise_assistant_message


class StockITAgent:
    def __init__(self, mcp: MCPRuntime, llm: LLMClient):
        self.mcp = mcp
        self.llm = llm
        self.system_message = {"role": "system", "content": SYSTEM_PROMPT}
        self.history: list[dict] = []

    async def respond(self, user_input: str) -> str:
        self.history.append({"role": "user", "content": user_input})

        for _round in range(MAX_TOOL_ROUNDS):
            response = self.llm.create_response(
                messages=[self.system_message] + self.history,
                tools=self.mcp.openai_tools,
            )
            choice = response.choices[0]
            message = choice.message

            if choice.finish_reason == "tool_calls" and message.tool_calls:
                self.history.append(serialise_assistant_message(message))

                for tool_call in message.tool_calls:
                    result_text = await self._execute_tool_call(tool_call)
                    self.history.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result_text,
                        }
                    )
                continue

            reply = message.content or "(no response)"
            self.history.append({"role": "assistant", "content": reply})
            return reply

        warning = (
            "I got stuck checking the tools. Please try again with a simpler request."
        )
        self.history.append({"role": "assistant", "content": warning})
        return warning

    async def _execute_tool_call(self, tool_call) -> str:
        try:
            arguments = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            return json.dumps({"error": "Could not parse tool arguments as JSON."})

        try:
            return await self.mcp.call_tool(tool_call.function.name, arguments)
        except Exception as exc:
            return json.dumps({"error": str(exc)})
