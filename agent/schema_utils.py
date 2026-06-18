"""Helpers for converting MCP tool schemas to OpenAI-compatible tools."""


def clean_schema(schema: dict) -> dict:
    """Inline $ref/$defs and strip metadata that some tool-calling APIs reject."""
    defs = schema.get("$defs", {})

    def resolve(node: dict) -> dict:
        if "$ref" in node:
            return resolve(defs.get(node["$ref"].split("/")[-1], {}))

        result = {}
        for key, value in node.items():
            if key in ("title", "$schema", "$defs"):
                continue
            if isinstance(value, dict):
                result[key] = resolve(value)
            elif isinstance(value, list):
                result[key] = [
                    resolve(item) if isinstance(item, dict) else item for item in value
                ]
            else:
                result[key] = value
        return result

    return resolve(schema)


def to_openai_tools(mcp_tools) -> list[dict]:
    """Convert MCP tool schemas to OpenAI function-calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": clean_schema(tool.inputSchema),
            },
        }
        for tool in mcp_tools
    ]


def serialise_assistant_message(message) -> dict:
    """Convert an OpenAI assistant message to a plain dict for history storage."""
    msg: dict = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        msg["tool_calls"] = [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in message.tool_calls
        ]
    return msg
