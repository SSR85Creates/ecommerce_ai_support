
from pathlib import Path
import os
import re
import sys

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS


# --------------------------------------------------
# 1. Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

POLICY_DIR = PROJECT_ROOT / "data" / "policies"
FAISS_DIR = PROJECT_ROOT / "data" / "faiss_index"

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)

EXPECTED_POLICY_COUNT = 6


# --------------------------------------------------
# 2. Read policy documents
# --------------------------------------------------

def load_policy_documents():
    policy_files = sorted(POLICY_DIR.glob("*.md"))

    if len(policy_files) != EXPECTED_POLICY_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_POLICY_COUNT} policy files, "
            f"but found {len(policy_files)} in {POLICY_DIR}"
        )

    documents = []

    for file_path in policy_files:
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            raise ValueError(
                f"Policy document is empty: {file_path.name}"
            )

        document_id_match = re.search(
            r"Document ID:\s*(.+)",
            content,
            re.IGNORECASE
        )

        document_id = (
            document_id_match.group(1).strip()
            if document_id_match
            else file_path.stem
        )

        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": file_path.name,
                    "document_id": document_id,
                    "document_type": "policy"
                }
            )
        )

        print(f"Loaded: {file_path.name}")

    return documents


# --------------------------------------------------
# 3. Split documents into chunks
# --------------------------------------------------

def split_policy_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""]
    )

    chunks = splitter.split_documents(documents)

    if not chunks:
        raise ValueError("No text chunks were generated.")

    print(f"\nTotal policy documents: {len(documents)}")
    print(f"Total text chunks: {len(chunks)}")

    return chunks


# --------------------------------------------------
# 4. Generate embeddings and create FAISS index
# --------------------------------------------------

def create_faiss_index(chunks):
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError(
            "OPENAI_API_KEY is missing. Check your .env file."
        )

    print("\nInitializing OpenAI embedding model...")

    embeddings = OpenAIEmbeddings(
        model=EMBEDDING_MODEL
    )

    print("Generating embeddings and creating FAISS index...")

    vector_store = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    return vector_store


# --------------------------------------------------
# 5. Save FAISS index
# --------------------------------------------------

def save_faiss_index(vector_store):
    FAISS_DIR.mkdir(parents=True, exist_ok=True)

    vector_store.save_local(str(FAISS_DIR))

    print("\nFAISS index saved successfully.")
    print(f"Index location: {FAISS_DIR}")

    print("\nGenerated files:")

    for file_path in sorted(FAISS_DIR.iterdir()):
        if file_path.is_file():
            print(
                f"- {file_path.name} "
                f"({file_path.stat().st_size:,} bytes)"
            )


# --------------------------------------------------
# 6. Main execution
# --------------------------------------------------

def main():
    try:
        print("=" * 55)
        print("SHOP EASE - POLICY RAG INGESTION")
        print("=" * 55)

        documents = load_policy_documents()

        chunks = split_policy_documents(documents)

        vector_store = create_faiss_index(chunks)

        save_faiss_index(vector_store)

        print("\nPolicy ingestion completed successfully.")
        print("All six policy documents are indexed.")

    except Exception as error:
        print("\nPOLICY INGESTION FAILED")
        print(f"Reason: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
