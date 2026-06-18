"""MCP runtime wrapper used by the text agent and future voice pipeline."""

import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.config import MOCK_MCP_MODULE, PROJECT_ROOT
from agent.schema_utils import to_openai_tools


class MCPRuntime:
    """Owns the lifecycle of the local mock MCP server process."""

    def __init__(self, server_module: str = MOCK_MCP_MODULE):
        self.server_module = server_module
        self.session = None
        self.mcp_tools = []
        self.openai_tools = []
        self._stdio_cm = None
        self._session_cm = None

    async def __aenter__(self):
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", self.server_module],
            cwd=PROJECT_ROOT,
        )

        self._stdio_cm = stdio_client(server_params)
        read, write = await self._stdio_cm.__aenter__()

        self._session_cm = ClientSession(read, write)
        self.session = await self._session_cm.__aenter__()
        await self.session.initialize()

        tools_response = await self.session.list_tools()
        self.mcp_tools = tools_response.tools
        self.openai_tools = to_openai_tools(self.mcp_tools)
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self._session_cm is not None:
            await self._session_cm.__aexit__(exc_type, exc, tb)
        if self._stdio_cm is not None:
            await self._stdio_cm.__aexit__(exc_type, exc, tb)

    @property
    def tool_names(self) -> list[str]:
        return [tool["function"]["name"] for tool in self.openai_tools]

    async def call_tool(self, name: str, arguments: dict) -> str:
        if self.session is None:
            raise RuntimeError("MCPRuntime is not connected.")

        result = await self.session.call_tool(name, arguments)
        if not result.content:
            return "{}"

        first_content = result.content[0]
        return getattr(first_content, "text", json.dumps({"result": str(first_content)}))
