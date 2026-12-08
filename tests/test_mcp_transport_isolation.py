
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 10

# This code runs in a separate temporary MCP server process.
SERVER_CODE = r'''
import logging
from mcp.server.fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    stream=__import__("sys").stderr
)

mcp = FastMCP("ShopEase Transport Isolation Test")


@mcp.tool()
def sync_test() -> str:
    """Return a response from a synchronous tool."""
    return "SYNC_OK: Synchronous MCP tool executed successfully."


@mcp.tool()
async def async_test() -> str:
    """Return a response from an asynchronous tool."""
    return "ASYNC_OK: Asynchronous MCP tool executed successfully."


if __name__ == "__main__":
    mcp.run(transport="stdio")
'''


def display_result(name, result):
    print(f"\n{name}")

    if result.isError:
        print("TOOL ERROR")

    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)


async def main():
    print("==========================================")
    print("ShopEase MCP Transport Isolation Test")
    print("==========================================")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-u", "-c", SERVER_CODE],
        cwd=str(PROJECT_ROOT)
    )

    try:
        async with stdio_client(
            server_params,
            errlog=sys.stderr
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                print("\n1. Initializing MCP connection...")
                await asyncio.wait_for(
                    session.initialize(),
                    timeout=TIMEOUT_SECONDS
                )
                print("MCP CONNECTION: SUCCESS")

                tools = await asyncio.wait_for(
                    session.list_tools(),
                    timeout=TIMEOUT_SECONDS
                )

                print("\n2. Available test tools:")
                for tool in tools.tools:
                    print("-", tool.name)

                print("\n3. Testing synchronous tool...")

                sync_result = await asyncio.wait_for(
                    session.call_tool(
                        "sync_test",
                        arguments={}
                    ),
                    timeout=TIMEOUT_SECONDS
                )

                display_result("SYNCHRONOUS TOOL RESULT", sync_result)

                if sync_result.isError:
                    print("SYNCHRONOUS TEST: FAILED")
                    return

                print("\n4. Testing asynchronous tool...")

                async_result = await asyncio.wait_for(
                    session.call_tool(
                        "async_test",
                        arguments={}
                    ),
                    timeout=TIMEOUT_SECONDS
                )

                display_result("ASYNCHRONOUS TOOL RESULT", async_result)

                if async_result.isError:
                    print("ASYNCHRONOUS TEST: FAILED")
                    return

                print("\n==========================================")
                print("TRANSPORT ISOLATION TEST COMPLETED")
                print("==========================================")

    except asyncio.TimeoutError:
        print("\nTEST FAILED: An MCP operation timed out.")

    except Exception as error:
        print("\nTEST FAILED")
        print("Error:", type(error).__name__)
        print("Details:", error)


if __name__ == "__main__":
    asyncio.run(main())
