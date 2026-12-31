"""Exercise real SDK serialization over mock HTTP. Never use external credentials."""
import json

import anthropic
import httpx
import openai
import pytest

import brief
import orchestrator
from evaluate import PROBES
from mcp_chief import tool_result
from rag_pipeline import documents

EVIDENCE = {"meeting.txt": "Roof decking is on hold until steel arrives."}
ROW = {"note": "Check with the roofing crew.", "source": "meeting.txt",
       "quote": "Roof decking is on hold"}


@pytest.mark.parametrize("name", ["anthropic", "openai"])
def test_sdk(monkeypatch, name):
    monkeypatch.setenv("CHIEF_PROVIDER", name)
    monkeypatch.setenv(name.upper() + "_API_KEY", "test-only")
    monkeypatch.setenv(name.upper() + "_MODEL", "test-model")
    calls = []

    def receive(request):
        calls.append(request)
        body = json.loads(request.content)
        assert body["model"] == "test-model"
        assert json.loads(body["messages"][-1]["content"])["evidence"] == EVIDENCE
        answer = json.dumps([ROW])
        if name == "anthropic":
            assert request.url.path.endswith("/messages")
            assert body["max_tokens"] == 768 and body["system"] == brief.SYSTEM
            return httpx.Response(200, json={
                "id": "msg_1", "type": "message", "role": "assistant", "model": "test-model",
                "content": [{"type": "text", "text": answer}], "stop_reason": "end_turn",
                "usage": {"input_tokens": 120, "output_tokens": 65}})
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(200, json={
            "id": "chatcmpl_1", "model": "test-model", "created": 1, "object": "chat.completion",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": answer}}]})

    module, attr = (anthropic, "Anthropic") if name == "anthropic" else (openai, "OpenAI")
    sdk = getattr(module, attr)
    client = httpx.Client(transport=httpx.MockTransport(receive), trust_env=False)
    monkeypatch.setattr(module, attr, lambda **kw: sdk(http_client=client, **kw))
    result = brief.generate_warning({"evidence": EVIDENCE})
    assert len(calls) == 1
    assert ROW["quote"] in result and ROW["source"] in result


@pytest.mark.parametrize("bad", [
    "not JSON", "{}", json.dumps([ROW] * 4),
    json.dumps([dict(ROW, quote="an invented quotation")]),
    json.dumps([dict(ROW, source="other.txt")]),
    json.dumps([dict(ROW, affected_count=25)]),
])
def test_invalid_evidence(bad):
    with pytest.raises(ValueError):
        brief.render(bad, EVIDENCE)


def test_no_selection():
    assert "No supporting" in brief.render("[]", EVIDENCE)


def test_no_implicit_fallback(monkeypatch):
    monkeypatch.setenv("CHIEF_PROVIDER", "anthropic")
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        orchestrator.analyze("T10", 5, "live")
    monkeypatch.setenv("CHIEF_PROVIDER", "other")
    with pytest.raises(ValueError, match="CHIEF_PROVIDER"):
        brief.provider()
    assert orchestrator.analyze("T10", 5)["affected_count"] == 9


def test_legacy_and_mismatch():
    assert tool_result({"warning": "ok"}, "T10", 5).structuredContent["schedule"] is None
    with pytest.raises(ValueError):
        tool_result(orchestrator.analyze("T20", 5), "T10", 5)


def test_probes_cover_all_files():
    assert len(PROBES) == len(documents()) == len(set(q for q, _ in PROBES))
    assert {target for _, target in PROBES} == set(documents())


def test_claude_webhook_rejects_bad_citation(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    monkeypatch.setenv("CHIEF_MODE", "live")
    monkeypatch.setenv("CHIEF_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-only")
    monkeypatch.setattr(orchestrator, "hybrid_search", lambda *_: ["meeting_004.txt"])
    sdk = MagicMock()
    monkeypatch.setattr(anthropic, "Anthropic", sdk)
    block = SimpleNamespace(type="text", text=json.dumps([ROW]))
    call = sdk.return_value.__enter__.return_value.messages.create
    call.return_value = SimpleNamespace(stop_reason="end_turn", content=[block])
    client = orchestrator.app.test_client()
    payload = {"task_id": "T10", "delay_days": 5}
    failed = client.post("/webhook/delay_report", json=payload)
    assert failed.status_code == 503
    assert b"meeting.txt" not in failed.data
    block.text = json.dumps([dict(ROW, source="meeting_004.txt", quote="On hold pending T10")])
    response = client.post("/webhook/delay_report", json=payload)
    assert response.status_code == 200
    assert response.json["affected_count"] == 9
    assert "On hold pending T10" in response.json["warning"]
    call.return_value.stop_reason = "max_tokens"
    assert client.post("/webhook/delay_report", json=payload).status_code == 503


@pytest.mark.parametrize("opening", ["```json", "```", "```JSON"])
def test_fenced_response(opening):
    raw = opening + "\n" + json.dumps([ROW]) + "\n```"
    assert brief.render(raw, EVIDENCE) == brief.render(json.dumps([ROW]), EVIDENCE)
    with pytest.raises(ValueError):
        brief.render(raw, {"meeting.txt": "Unrelated source text."})
    with pytest.raises(ValueError):
        brief.render(raw + "\nExtra commentary", EVIDENCE)
