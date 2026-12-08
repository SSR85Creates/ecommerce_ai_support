
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ==================================================
# PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SERVER_SCRIPT = PROJECT_ROOT / "mcp_server" / "server.py"

PYTHON_EXECUTABLE = sys.executable

TOOL_TIMEOUT_SECONDS = 45


# ==================================================
# DISPLAY MCP TOOL RESPONSE
# ==================================================

def display_tool_result(result):

    if result.isError:
        print("\nMCP tool reported an error.")

    for item in result.content:

        if hasattr(item, "text"):

            try:
                response = json.loads(item.text)
                print(json.dumps(response, indent=2, ensure_ascii=False))

            except json.JSONDecodeError:
                print(item.text)


# ==================================================
# MAIN MCP CLIENT
# ==================================================

async def main():

    print("======================================")
    print("ShopEase MCP Integration Test")
    print("======================================")

    print(f"\nPython interpreter: {PYTHON_EXECUTABLE}")
    print(f"MCP server: {SERVER_SCRIPT}")

    if not SERVER_SCRIPT.exists():
        print("\nERROR: MCP server file not found.")
        return

    server_params = StdioServerParameters(
        command=PYTHON_EXECUTABLE,
        args=[
            "-u",
            str(SERVER_SCRIPT)
        ],
        cwd=str(PROJECT_ROOT)
    )

    print("\nStarting MCP server...")

    try:

        async with stdio_client(
            server_params,
            errlog=sys.stderr
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                print("\nInitializing MCP session...")

                await session.initialize()

                print("MCP connection successful!")

                # ----------------------------------
                # LIST AVAILABLE TOOLS
                # ----------------------------------

                tools_result = await session.list_tools()

                print("\nAvailable MCP tools:")

                for tool in tools_result.tools:
                    print(f"- {tool.name}")

                # ----------------------------------
                # HEALTH CHECK
                # ----------------------------------

                print("\nTesting health_check...")

                health_result = await asyncio.wait_for(
                    session.call_tool(
                        "health_check",
                        arguments={}
                    ),
                    timeout=10
                )

                display_tool_result(health_result)

                if health_result.isError:
                    print("\nHealth check failed.")
                    return

                # ----------------------------------
                # POLICY RETRIEVAL
                # ----------------------------------

                print("\nTesting policy retrieval through MCP...")

                print(
                    f"Maximum waiting time: "
                    f"{TOOL_TIMEOUT_SECONDS} seconds"
                )

                policy_result = await asyncio.wait_for(
                    session.call_tool(
                        "search_policy_documents",
                        arguments={
                            "question": (
                                "Can I return a product "
                                "after five days?"
                            ),
                            "k": 3
                        }
                    ),
                    timeout=TOOL_TIMEOUT_SECONDS
                )

                display_tool_result(policy_result)

                print("\nMCP policy retrieval test completed.")

    except asyncio.TimeoutError:

        print(
            f"\nERROR: MCP policy retrieval did not respond "
            f"within {TOOL_TIMEOUT_SECONDS} seconds."
        )

        print(
            "Check the MCP server diagnostic messages "
            "printed above."
        )

    except Exception as error:

        print("\nMCP integration test failed.")

        print(f"Error type: {type(error).__name__}")
        print(f"Error details: {error}")

        raise


# ==================================================
# APPLICATION ENTRY POINT
# ==================================================

if __name__ == "__main__":

    asyncio.run(main())
