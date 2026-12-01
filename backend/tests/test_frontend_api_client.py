import requests
import pytest

from frontend import api_client


class FakeResponse:
    def __init__(self, status_code: int, payload: object) -> None:
        self.status_code = status_code
        self.ok = 200 <= status_code < 400
        self.payload = payload

    def json(self) -> object:
        return self.payload


def test_health_client_calls_backend_health_route(monkeypatch) -> None:
    calls: list[tuple[str, str]] = []

    def fake_request(method: str, url: str, timeout: float, **kwargs):
        calls.append((method, url))
        return FakeResponse(
            200, {"status": "ok", "service": "policy-assistant-api"}
        )

    monkeypatch.setattr(api_client.requests, "request", fake_request)

    result = api_client.get_backend_health("http://localhost:8000/")

    assert result["status"] == "ok"
    assert calls == [("GET", "http://localhost:8000/health")]


def test_upload_client_sends_brand_and_file(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_request(method: str, url: str, timeout: float, **kwargs):
        captured.update(method=method, url=url, kwargs=kwargs)
        return FakeResponse(
            201,
            {
                "document_id": "doc-1",
                "brand_name": "Example Brand",
                "source_document": "policy.txt",
                "chunks_indexed": 1,
                "page_numbers": [],
            },
        )

    monkeypatch.setattr(api_client.requests, "request", fake_request)

    result = api_client.upload_document(
        "http://localhost:8000",
        "Example Brand",
        "policy.txt",
        b"Return period is 14 days.",
    )

    assert result["document_id"] == "doc-1"
    assert captured["method"] == "POST"
    assert captured["url"] == "http://localhost:8000/documents/upload"
    assert captured["kwargs"]["data"] == {"brand_name": "Example Brand"}
    assert captured["kwargs"]["files"] == {
        "file": ("policy.txt", b"Return period is 14 days.")
    }


def test_backend_error_detail_is_displayable(monkeypatch) -> None:
    monkeypatch.setattr(
        api_client.requests,
        "request",
        lambda *args, **kwargs: FakeResponse(
            503, {"detail": "Groq API key is missing."}
        ),
    )

    with pytest.raises(api_client.AssistantApiError, match="Groq API key is missing"):
        api_client.ask_question(
            "http://localhost:8000", "Question", "Example Brand"
        )


def test_connection_error_becomes_readable_api_error(monkeypatch) -> None:
    def fail_request(*args, **kwargs):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(api_client.requests, "request", fail_request)

    with pytest.raises(api_client.AssistantApiError, match="FastAPI server is running"):
        api_client.get_backend_health("http://localhost:8000")
