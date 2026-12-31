"""Rank a designated reference for each query on the bundled development corpus."""
import argparse
from statistics import mean

from orchestrator import GRAPH
from rag_pipeline import documents, hybrid_search, lexical_search, vector_search

CASES = {"T08": "email_012.txt", "T09": "email_011.txt", "T10": "email_013.txt",
         "T13": "email_014.txt", "T20": "email_015.txt"}

# Search probes without task numbers exercise the retrieval layer independently.
PROBES = [
    ("Who attended the mobilisation kickoff?", "meeting_001.txt"),
    ("Design and permitting meeting about structural framing drawings", "meeting_002.txt"),
    ("Earthworks meeting cut and fill progress", "meeting_003.txt"),
    ("Steel erection meeting roof decking on hold", "meeting_004.txt"),
    ("Site meeting on rough-in progress and exterior cladding", "meeting_005.txt"),
    ("First risk entry for the delayed borehole report", "risk_log_006.txt"),
    ("April update closing the geotech report risk", "risk_log_007.txt"),
    ("Risk update closing the environmental approval after the noise report", "risk_log_008.txt"),
    ("Which risk update recorded the cost of removing contaminated soil?", "risk_log_009.txt"),
    ("Final risk review before handover", "risk_log_010.txt"),
    ("Supplier confirmation for the concrete mix design", "email_011.txt"),
    ("Concrete curing delay notification", "email_012.txt"),
    ("Supplier acknowledgment of the late steel delivery", "email_013.txt"),
    ("Supplier email about cable delivery", "email_014.txt"),
    ("Supplier preparing for snagging and handover", "email_015.txt"),
]


def evaluate(search, cases):
    docs = documents()
    ranks = []
    for query, target in cases:
        if target not in docs:
            raise ValueError(f"Missing target: {target}")
        files = search(docs, query)[:3]
        rank = files.index(target) + 1 if target in files else 0
        ranks.append(rank)
        print(query, rank or "miss", target, files)
    print(f"Hit@1: {ranks.count(1)}/{len(ranks)}  Hit@3: {sum(map(bool, ranks))}/{len(ranks)}  "
          f"MRR@3: {mean(1/r if r else 0 for r in ranks):.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--vector", action="store_true")
    options.add_argument("--hybrid", action="store_true")
    args = parser.parse_args()
    search = hybrid_search if args.hybrid else vector_search if args.vector else lexical_search
    print("Schedule queries")
    evaluate(search, [(f"{t} {GRAPH.nodes[t]['name']}", src) for t, src in CASES.items()])
    print("Document probes")
    evaluate(search, PROBES)
