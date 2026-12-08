
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

TEST_CODE = """
from rag.retrieval.search_policies import search_policies

print("RAG subprocess: starting retrieval", flush=True)

results = search_policies(
    "Can I return a product after five days?",
    k=3
)

print("RAG subprocess: SUCCESS", flush=True)
print("Retrieved chunks:", len(results), flush=True)

if results:
    print("First source:", results[0]["source"], flush=True)
"""


def main():
    print("======================================")
    print("RAG Subprocess Isolation Test")
    print("======================================")

    start = time.perf_counter()

    try:
        result = subprocess.run(
            [sys.executable, "-u", "-c", TEST_CODE],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=25
        )

        print("\n--- SUBPROCESS OUTPUT ---")
        print(result.stdout or "(No standard output)")

        print("\n--- SUBPROCESS ERRORS ---")
        print(result.stderr or "(No standard error)")

        print("\nExit code:", result.returncode)
        print("Elapsed seconds:", round(time.perf_counter() - start, 2))

        if result.returncode == 0:
            print("\nRESULT: SUBPROCESS RAG TEST PASSED")
        else:
            print("\nRESULT: SUBPROCESS RAG TEST FAILED")

    except subprocess.TimeoutExpired:
        print("\nRESULT: SUBPROCESS RAG TEST TIMED OUT")
        print("The child process did not finish within 25 seconds.")

    except Exception as error:
        print("\nRESULT: TEST ERROR")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    main()
