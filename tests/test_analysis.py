from unittest.mock import Mock

import pytest

import orchestrator as api
import rag_pipeline as rag
from graph_engine import load_project_graph, simulate_delay


def test_schedule():
    assert set(api.GRAPH) == {f"T{i:02}" for i in range(1, 21)}
    assert api.GRAPH.number_of_edges() == 29
    assert api.analyze("T01", 5)["affected_count"] == 18
    assert api.analyze("T07", 5)["affected_count"] == 8
    assert api.analyze("T20", 5)["impacts"] == []


def test_steel_delay():
    report = api.analyze("T10", 5)
    assert report["direct"] == ["T11", "T12", "T13", "T14"]
    assert [r["task_id"] for r in report["impacts"]] == [
        "T11", "T12", "T13", "T14", "T16", "T17", "T18", "T19", "T20"]
    assert [r["new_risk_score"] for r in report["impacts"]] == [0.5]*4 + [0.25]*4 + [0.17]
    assert simulate_delay(api.GRAPH, "T10", 60)[-1]["new_risk_score"] == 1


def schedule(tmp_path, rows):
    path = tmp_path / "tasks.csv"
    path.write_text("task_id,task_name,assigned_team,depends_on\n" + rows)
    return load_project_graph(path)


def test_quoted_commas_and_forward_references(tmp_path):
    graph = schedule(tmp_path, 'C,Job,Team,"A, B"\nA,Job,Team,\nB,Job,Team,A')
    assert set(graph.predecessors("C")) == {"A", "B"}


@pytest.mark.parametrize("rows", [
    "", "A,a,x,Z", "A,a,x,B\nB,b,x,A", "A,a,x,\nA,b,x,", "A,a,x,B,C",
])
def test_invalid_graph(tmp_path, rows):
    with pytest.raises(ValueError):
        schedule(tmp_path, rows)


@pytest.mark.parametrize("task,expected", [
    ("T08", "email_012.txt"), ("T09", "email_011.txt"), ("T10", "email_013.txt"),
    ("T13", "email_014.txt"), ("T20", "email_015.txt"),
])
def test_retrieval_at_three(task, expected):
    assert expected in api.analyze(task, 5)["sources"]


def test_no_evidence():
    assert rag.lexical_search({"a": "concrete"}, "steel") == []


def test_chroma_sync():
    collection = Mock()
    collection.get.return_value = {"ids": ["a", "b", "old"], "documents": ["A", "B", "C"]}
    rag.sync_index(collection, {"a": "A", "b": "updated", "c": "new"})
    collection.delete.assert_called_once_with(ids=["old"])
    collection.upsert.assert_called_once_with(ids=["b", "c"], documents=["updated", "new"])


@pytest.mark.parametrize("data", [
    {}, [], {"task_id": "T10"}, {"task_id": "T99", "delay_days": 3},
    {"task_id": [], "delay_days": 1}, {"task_id": "T10", "delay_days": 1, "mode": "live"},
    *[{"task_id": "T10", "delay_days": d} for d in (0, -1, True, 1.2, "2", None)],
])
def test_bad_request(data):
    assert api.app.test_client().post("/webhook/delay_report", json=data).status_code == 400


def test_live_boundary(monkeypatch):
    monkeypatch.setenv("CHIEF_PROVIDER", "openai")
    monkeypatch.setenv("CHIEF_MODE", "live")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    monkeypatch.setattr(api, "hybrid_search", lambda *_: ["email_013.txt"])
    generate = Mock(return_value="Test summary")
    monkeypatch.setattr(api, "generate_warning", generate)
    assert api.run_ai_chief_of_staff("T10", 5) == "Test summary\nRetrieved files: email_013.txt"
    assert list(generate.call_args.args[0]["evidence"]) == ["email_013.txt"]
    generate.side_effect = RuntimeError("private provider message")
    response = api.app.test_client().post("/webhook/delay_report", json={"task_id":"T10","delay_days":5})
    assert response.status_code == 503
    assert b"private" not in response.data


def test_no_key(monkeypatch):
    monkeypatch.setenv("CHIEF_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        api.analyze("T10", 5, mode="live")


def test_hybrid_keeps_task_references_and_deduplicates(monkeypatch):
    docs = {"a": "Supplier T10", "b": "T100", "c": "Steel", "d": "Meeting T10"}
    monkeypatch.setattr(rag, "vector_search", lambda *_: ["c", "a", "b"])
    assert rag.hybrid_search(docs, "T10 Structural Steel") == ["a", "d", "c"]
