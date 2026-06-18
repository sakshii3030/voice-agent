"""Stage 2 terminal runner for the StockIT text-only agent."""

import asyncio

from agent.llm_client import LLMClient
from agent.mcp_client import MCPRuntime
from agent.orchestrator import StockITAgent


async def main():
    async with MCPRuntime() as mcp:
        print(f"[MCP] Connected - tools loaded: {mcp.tool_names}\n")

        llm = LLMClient()
        agent = StockITAgent(mcp=mcp, llm=llm)

        print("StockIT Agent ready. Type 'quit' to exit.\n")
        print("-" * 55)

        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "q"):
                print("Goodbye.")
                break

            try:
                reply = await agent.respond(user_input)
            except Exception as exc:
                print(f"\n[error] {exc}\n")
                print("-" * 55)
                continue

            print(f"\nAgent: {reply}\n")
            print("-" * 55)


if __name__ == "__main__":
    asyncio.run(main())
