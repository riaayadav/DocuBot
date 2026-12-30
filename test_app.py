import json
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
import main
from benchmark import sample, CASES
from rag import Library, UNKNOWN, extract, chunks


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(main, "client", None)
    monkeypatch.setattr(main, "libraries", {})
    return TestClient(main.app)


def test_flow(api):
    pdf = api.get("/api/sample").content
    response = api.post("/api/documents", files=[("files", ("guide.pdf", pdf)), ("files", ("other.pdf", pdf))])
    key = response.json()["id"]
    payload = {"id": key, "question": CASES[1][0]}
    answer = api.post("/api/ask", json=payload).json()
    assert "$750" in answer["answer"]
    assert answer["chunks"][answer["citations"][0]-1]["page"] == 2
    assert answer["estimated_usd"] == 0 and answer["latency_ms"] >= 0
    payload["question"] = "What color is Neptune?"
    assert api.post("/api/ask", json=payload).json()["answer"] == UNKNOWN
    api.delete("/api/documents", headers={"X-Collection":key})
    assert api.post("/api/ask", json=payload).status_code == 404


def test_invalid(api):
    assert api.post("/api/documents", files={"files":("bad.pdf", b"wrong")}).status_code == 400


def test_overlap():
    parts = chunks(extract("guide.pdf", sample(True)), 300)
    assert parts[0].page == parts[1].page == 1
    assert parts[0].text.split()[-6:-2] and " ".join(parts[0].text.split()[-6:-2]) in parts[1].text


@pytest.mark.parametrize("question,answer,page", CASES)
def test_benchmark(question, answer, page):
    result = Library(extract("guide.pdf", sample(True))).answer(question)
    assert answer in result["answer"]
    assert result["chunks"][result["citations"][0]-1]["page"] == page


def test_model():
    client = MagicMock()
    emb = client.embeddings.create.return_value
    emb.data = [MagicMock(embedding=[1.,0.])]
    emb.usage.total_tokens = 10
    lib = Library(extract("guide.pdf", sample())[:1], client=client)
    msg = client.chat.completions.create.return_value.choices[0].message
    for quote, expected in [("24 vacation days","24 days"), ("invented", UNKNOWN)]:
        msg.content = json.dumps(dict(answer="24 days",sources=[dict(id=1,quote=quote)]))
        assert lib.answer("Vacation days?")["answer"] == expected
    emb.data = [MagicMock(embedding=[0.,1.])]
    assert lib.answer("Unrelated?")["answer"] == UNKNOWN
    assert client.chat.completions.create.call_count == 2

