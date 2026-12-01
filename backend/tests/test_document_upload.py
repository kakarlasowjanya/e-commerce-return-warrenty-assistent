from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_rejects_unsupported_upload_type() -> None:
    response = client.post(
        "/documents/upload",
        data={"brand_name": "Example Brand"},
        files={"file": ("policy.docx", b"not supported", "application/octet-stream")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Only PDF and TXT files are supported."
