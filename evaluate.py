"""Measure whether a known relevant supplier email appears in the top three."""
import argparse

from orchestrator import GRAPH
from rag_pipeline import documents, hybrid_search, lexical_search, vector_search

CASES = {"T08": "email_012.txt", "T09": "email_011.txt", "T10": "email_013.txt",
         "T13": "email_014.txt", "T20": "email_015.txt"}


def evaluate(search):
    docs = documents()
    hits = 0
    for task, target in CASES.items():
        files = search(docs, f"{task} {GRAPH.nodes[task]['name']}")
        hits += target in files
        print(task, "hit" if target in files else "miss", target, files)
    print(f"Hit@3: {hits}/{len(CASES)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--vector", action="store_true")
    options.add_argument("--hybrid", action="store_true")
    args = parser.parse_args()
    evaluate(hybrid_search if args.hybrid else vector_search if args.vector else lexical_search)
