
import asyncio
import json
import sys
import traceback
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
SERVER_ERROR_LOG = LOG_DIR / "mcp_rag_server_stderr.log"

TIMEOUT_SECONDS = 30

SERVER_CODE = r'''
import json
import logging
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path.cwd()

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stderr,
    force=True
)

logger = logging.getLogger("mcp_rag_diagnostic")

logger.info("SERVER STARTING")

try:
    from rag.retrieval.search_policies import search_policies
    logger.info("RAG MODULE IMPORTED SUCCESSFULLY")
except Exception:
    logger.exception("RAG MODULE IMPORT FAILED")
    raise

mcp = FastMCP("ShopEase RAG Diagnostic Server")


@mcp.tool()
def health_check() -> str:
    logger.info("HEALTH CHECK EXECUTED")
    return "MCP_SERVER_OK"


@mcp.tool()
def search_policy_documents(question: str, k: int = 3) -> str:
    logger.info("POLICY TOOL ENTERED")
    logger.info("Question: %s", question)

    try:
        logger.info("STARTING RAG RETRIEVAL")

        results = search_policies(
            question=question,
            k=k
        )

        logger.info(
            "RAG RETRIEVAL COMPLETED. RESULTS: %s",
            len(results)
        )

        response = {
            "success": True,
            "result_count": len(results),
            "results": results
        }

        output = json.dumps(
            response,
            ensure_ascii=False
        )

        logger.info(
            "JSON RESPONSE CREATED. LENGTH: %s",
            len(output)
        )

        return output

    except Exception:
        logger.exception("POLICY TOOL EXECUTION FAILED")
        raise


if __name__ == "__main__":
    logger.info("STARTING MCP STDIO TRANSPORT")
    mcp.run(transport="stdio")
'''


def print_exception_tree(error, level=0):
    prefix = "  " * level

    print(
        f"{prefix}{type(error).__name__}: {error}"
    )

    if isinstance(error, BaseExceptionGroup):
        for child in error.exceptions:
            print_exception_tree(child, level + 1)


def display_server_log():
    print("\n========== MCP SERVER STDERR LOG ==========")

    if SERVER_ERROR_LOG.exists():
        content = SERVER_ERROR_LOG.read_text(
            encoding="utf-8",
            errors="replace"
        )

        print(content if content.strip() else "(Log is empty)")
    else:
        print("(Server error log was not created)")

    print("========== END SERVER LOG ==========")


async def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    print("==========================================")
    print("MCP + RAG Detailed Diagnostic")
    print("==========================================")

    print("\nPython executable:", sys.executable)
    print("Project directory:", PROJECT_ROOT)
    print("Server log:", SERVER_ERROR_LOG)

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-u", "-c", SERVER_CODE],
        cwd=str(PROJECT_ROOT)
    )

    with open(
        SERVER_ERROR_LOG,
        "w",
        encoding="utf-8"
    ) as server_stderr:

        try:
            async with stdio_client(
                server_params,
                errlog=server_stderr
            ) as (read_stream, write_stream):

                async with ClientSession(
                    read_stream,
                    write_stream
                ) as session:

                    print("\n1. Initializing MCP session...")

                    await asyncio.wait_for(
                        session.initialize(),
                        timeout=TIMEOUT_SECONDS
                    )

                    print("MCP INITIALIZATION: SUCCESS")

                    server_stderr.flush()

                    print("\n2. Testing health check...")

                    health_result = await asyncio.wait_for(
                        session.call_tool(
                            "health_check",
                            arguments={}
                        ),
                        timeout=10
                    )

                    for item in health_result.content:
                        if hasattr(item, "text"):
                            print("Health response:", item.text)

                    print("\n3. Calling policy retrieval tool...")

                    try:
                        result = await asyncio.wait_for(
                            session.call_tool(
                                "search_policy_documents",
                                arguments={
                                    "question":
                                        "Can I return a product after five days?",
                                    "k": 3
                                }
                            ),
                            timeout=TIMEOUT_SECONDS
                        )

                        print("\nPOLICY TOOL RESPONSE")
                        print("Is error:", result.isError)

                        for item in result.content:
                            if hasattr(item, "text"):
                                try:
                                    data = json.loads(item.text)
                                    print(
                                        json.dumps(
                                            data,
                                            indent=2,
                                            ensure_ascii=False
                                        )
                                    )
                                except json.JSONDecodeError:
                                    print(item.text)

                        print("\nPOLICY TOOL CALL COMPLETED")

                    except BaseException as error:
                        print("\nPOLICY TOOL CALL FAILED")

                        print("\n--- IMMEDIATE EXCEPTION ---")
                        traceback.print_exception(
                            type(error),
                            error,
                            error.__traceback__
                        )

                        print("\n--- NESTED EXCEPTION DETAILS ---")
                        print_exception_tree(error)

                        server_stderr.flush()
                        display_server_log()

        except BaseException as error:
            print("\nMCP SESSION OR TRANSPORT FAILED")

            print("\n--- TRANSPORT EXCEPTION ---")
            traceback.print_exception(
                type(error),
                error,
                error.__traceback__
            )

            print("\n--- NESTED EXCEPTION DETAILS ---")
            print_exception_tree(error)

        finally:
            server_stderr.flush()

    display_server_log()

    print("\n==========================================")
    print("DIAGNOSTIC FINISHED")
    print("==========================================")


if __name__ == "__main__":
    asyncio.run(main())
