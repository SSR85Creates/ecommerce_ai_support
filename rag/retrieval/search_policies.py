
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

FAISS_DIR = PROJECT_ROOT / "data" / "faiss_index"

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)

logger = logging.getLogger("shopease_rag")


# ==================================================
# 2. SHARED OBJECTS
# ==================================================

_embeddings = None
_vector_store = None


# ==================================================
# 3. INITIALIZE EMBEDDINGS AND FAISS
# ==================================================

def get_policy_vector_store():

    global _embeddings, _vector_store

    if _vector_store is not None:
        return _vector_store

    logger.info("RAG STEP 1: Initializing OpenAI embeddings")

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is missing.")

    if not (FAISS_DIR / "index.faiss").exists():
        raise FileNotFoundError(
            f"FAISS index not found at: {FAISS_DIR}"
        )

    _embeddings = OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        request_timeout=20.0,
        max_retries=0
    )

    logger.info("RAG STEP 2: Loading local FAISS index")

    _vector_store = FAISS.load_local(
        str(FAISS_DIR),
        _embeddings,
        allow_dangerous_deserialization=True
    )

    logger.info("RAG STEP 3: FAISS index loaded successfully")

    return _vector_store


# ==================================================
# 4. SEARCH POLICY DOCUMENTS
# ==================================================

def search_policies(question: str, k: int = 3):

    if not question or not question.strip():
        raise ValueError("Customer question cannot be empty.")

    if not isinstance(k, int) or not 1 <= k <= 10:
        raise ValueError("k must be an integer between 1 and 10.")

    try:

        # Stage 1: Load FAISS
        vector_store = get_policy_vector_store()

        # Stage 2: Generate query embedding explicitly
        logger.info("RAG STEP 4: Generating customer query embedding")

        query_embedding = _embeddings.embed_query(
            question.strip()
        )

        logger.info("RAG STEP 5: Query embedding generated successfully")

        # Stage 3: Perform local FAISS similarity search
        logger.info("RAG STEP 6: Starting FAISS similarity search")

        results = vector_store.similarity_search_with_score_by_vector(
            query_embedding,
            k=k
        )

        logger.info(
            "RAG STEP 7: FAISS returned %s results",
            len(results)
        )

        # Stage 4: Format results
        retrieved_policies = []

        for rank, (document, distance) in enumerate(
            results,
            start=1
        ):

            retrieved_policies.append({
                "rank": rank,
                "content": document.page_content,
                "source": document.metadata.get(
                    "source",
                    "Unknown"
                ),
                "document_id": str(
                    document.metadata.get(
                        "document_id",
                        "Unknown"
                    )
                ).replace("**", "").strip(),
                "distance": float(distance)
            })

        logger.info("RAG STEP 8: Policy results formatted successfully")

        return retrieved_policies

    except Exception:

        logger.exception("Policy retrieval failed")

        raise


# ==================================================
# 5. STANDALONE TEST
# ==================================================

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    test_question = "Can I return a product after five days?"

    print("\nTesting ShopEase policy retrieval...\n")

    results = search_policies(test_question, k=3)

    print(f"\nRetrieved {len(results)} policy results.")

    for result in results:
        print("\n--------------------------------")
        print("Source:", result["source"])
        print("Document ID:", result["document_id"])
        print("Distance:", result["distance"])
        print("Content:", result["content"])
