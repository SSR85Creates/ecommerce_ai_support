
import asyncio
import json
import logging
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    stream=sys.stderr,
    force=True
)

logger = logging.getLogger("shopease_mcp")

try:
    from rag.retrieval.search_policies import (
        search_policies,
        get_policy_vector_store
    )

    logger.info("Policy retrieval module loaded successfully")

except Exception:
    logger.exception("Unable to load policy retrieval module")
    raise


mcp = FastMCP("ShopEase E-Commerce Support MCP Server")


@mcp.tool()
def health_check() -> str:
    """Check whether the MCP server is operational."""

    logger.info("Health check requested")

    return json.dumps({
        "success": True,
        "message": "ShopEase MCP server is operational."
    })


@mcp.tool()
async def search_policy_documents(
    question: str,
    k: int = 3
) -> str:
    """
    Search ShopEase policy documents using FAISS RAG.
    Returns the most relevant policy document chunks.
    """

    logger.info("Policy search requested")

    try:
        if not question or not question.strip():
            raise ValueError("Customer question cannot be empty.")

        if not isinstance(k, int) or not 1 <= k <= 10:
            raise ValueError("k must be an integer between 1 and 10.")

        logger.info("Customer question: %s", question)
        logger.info("Requested policy results: %s", k)

        results = await asyncio.to_thread(
            search_policies,
            question.strip(),
            k
        )

        logger.info(
            "Policy retrieval completed. Results returned: %s",
            len(results)
        )

        return json.dumps({
            "success": True,
            "question": question,
            "result_count": len(results),
            "results": results
        }, ensure_ascii=False, indent=2)

    except Exception as error:
        logger.exception("Policy retrieval failed")

        return json.dumps({
            "success": False,
            "question": question,
            "error": str(error)
        }, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    logger.info("Starting ShopEase E-Commerce Support MCP Server")

    try:
        logger.info("Preloading FAISS policy index...")
        get_policy_vector_store()
        logger.info("FAISS policy index is ready.")

    except Exception:
        logger.exception("FAISS startup initialization failed")
        raise

    logger.info("Starting MCP stdio transport")
    mcp.run(transport="stdio")
