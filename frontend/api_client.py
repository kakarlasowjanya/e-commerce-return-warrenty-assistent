from typing import Any

import requests


class AssistantApiError(RuntimeError):
    """Raised when the backend request fails or returns an invalid response."""


def _request(
    method: str,
    base_url: str,
    path: str,
    timeout: float,
    **kwargs: Any,
) -> Any:
    url = f"{base_url.rstrip('/')}{path}"
    try:
        response = requests.request(method, url, timeout=timeout, **kwargs)
    except requests.RequestException as exc:
        raise AssistantApiError(
            "Could not connect to the backend. Check that the FastAPI server is running."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise AssistantApiError(
            f"The backend returned an invalid response (HTTP {response.status_code})."
        ) from exc

    if not response.ok:
        detail = payload.get("detail") if isinstance(payload, dict) else None
        message = detail if isinstance(detail, str) else "The backend request failed."
        raise AssistantApiError(f"{message} (HTTP {response.status_code})")
    return payload


def get_backend_health(base_url: str, timeout: float = 3.0) -> dict[str, str]:
    payload = _request("GET", base_url, "/health", timeout)
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("status"), str)
        or not isinstance(payload.get("service"), str)
    ):
        raise AssistantApiError("The backend returned an unexpected health response.")
    return payload


def get_brands(base_url: str, timeout: float = 10.0) -> list[str]:
    payload = _request("GET", base_url, "/documents/brands", timeout)
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("brands"), list)
        or not all(isinstance(brand, str) for brand in payload["brands"])
    ):
        raise AssistantApiError("The backend returned an unexpected brand list.")
    return payload["brands"]


def upload_document(
    base_url: str,
    brand_name: str,
    filename: str,
    content: bytes,
    timeout: float = 180.0,
) -> dict[str, Any]:
    payload = _request(
        "POST",
        base_url,
        "/documents/upload",
        timeout,
        data={"brand_name": brand_name},
        files={"file": (filename, content)},
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("document_id"), str):
        raise AssistantApiError("The backend returned an unexpected upload response.")
    return payload


def ask_question(
    base_url: str,
    question: str,
    brand_name: str,
    timeout: float = 90.0,
) -> dict[str, Any]:
    payload = _request(
        "POST",
        base_url,
        "/ask",
        timeout,
        json={"question": question, "brand_name": brand_name},
    )
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("answer"), str)
        or not isinstance(payload.get("sources"), list)
    ):
        raise AssistantApiError("The backend returned an unexpected answer response.")
    return payload


def compare_policies(
    base_url: str,
    question: str,
    brand_names: list[str],
    timeout: float = 180.0,
) -> dict[str, Any]:
    payload = _request(
        "POST",
        base_url,
        "/compare",
        timeout,
        json={"question": question, "brand_names": brand_names},
    )
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("comparisons"), list)
    ):
        raise AssistantApiError(
            "The backend returned an unexpected comparison response."
        )
    return payload
