"""Validate a task DAG and rank exposure by shortest downstream distance."""
import csv
import re

import networkx as nx


def load_project_graph(csv_path):
    graph = nx.DiGraph()
    edges = []
    with open(csv_path, encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if None in row or any(not (row.get(k) or "").strip()
                                  for k in ("task_id", "task_name", "assigned_team")):
                raise ValueError("Malformed task row")
            task = row["task_id"].strip()
            if task in graph:
                raise ValueError(f"Duplicate task: {task}")
            graph.add_node(task, name=row["task_name"].strip(), team=row["assigned_team"].strip())
            for parent in re.split(r"[,\s]+", (row["depends_on"] or "").strip()):
                if parent:
                    edges.append((parent, task))

    if not graph:
        raise ValueError("Empty schedule")
    unknown = {parent for parent, _ in edges} - set(graph)
    if unknown:
        raise ValueError(f"Unknown dependencies: {sorted(unknown)}")
    graph.add_edges_from(edges)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Cyclic dependencies")
    return graph


class InvalidReport(ValueError):
    """A safe validation message for the client."""


def simulate_delay(graph, delayed_task, days):
    if not isinstance(delayed_task, str) or delayed_task not in graph:
        raise InvalidReport("Unknown task_id")
    if type(days) is not int or days < 1:
        raise InvalidReport("delay_days must be a positive integer")

    distances = nx.single_source_shortest_path_length(graph, delayed_task)
    return [
        {
            "task_id": task,
            "task_name": graph.nodes[task]["name"],
            "new_risk_score": round(min(days, 10 * hops) / (10 * hops), 2),
            "team_affected": graph.nodes[task]["team"],
            "hops_away": hops,
        }
        for hops, task in sorted((d, t) for t, d in distances.items() if d)
    ]
