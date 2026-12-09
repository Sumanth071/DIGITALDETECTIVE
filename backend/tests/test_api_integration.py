from io import BytesIO
from pathlib import Path
from PIL import Image


def _auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "tester@example.org",
            "full_name": "Integration Tester",
            "password": "Password123",
        },
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_full_image_pipeline_and_pdf_export(client):
    headers = _auth_headers(client)

    buf = BytesIO()
    Image.new("RGB", (180, 120), color=(30, 90, 160)).save(buf, format="JPEG")
    buf.seek(0)

    res = client.post(
        "/api/analyze/image",
        headers=headers,
        files={"file": ("evidence.jpg", buf, "image/jpeg")},
        data={
            "title": "Sample Harbor Photo",
            "context": "Flood event in 2026 breaking news",
            "use_demo_fallback": "true",
        },
    )
    assert res.status_code == 202
    inv_id = res.json()["investigation_id"]

    # TestClient runs FastAPI BackgroundTasks synchronously before returning
    detail_res = client.get(f"/api/analyze/image/{inv_id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["status"] == "completed"
    assert detail["final_report"] is not None
    assert detail["final_report"]["verdict_category"] == "Contextually Misleading"
    assert detail["is_demo_data"] is True

    # Unified report endpoint
    report_res = client.get(f"/api/reports/{inv_id}", headers=headers)
    assert report_res.status_code == 200
    assert report_res.json()["investigation_id"] == inv_id

    # PDF export endpoint
    pdf_res = client.get(f"/api/reports/{inv_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # Dashboard stats reflects the completed investigation
    stats_res = client.get("/api/dashboard/stats", headers=headers)
    assert stats_res.status_code == 200
    assert stats_res.json()["total_investigations"] == 1
    assert stats_res.json()["images_analyzed"] == 1


def test_invalid_file_upload_rejected(client):
    headers = _auth_headers(client)
    res = client.post(
        "/api/analyze/image",
        headers=headers,
        files={"file": ("script.exe", b"MZ-fake-executable", "application/octet-stream")},
    )
    assert res.status_code == 400


def test_full_text_pipeline_and_delete(client):
    headers = _auth_headers(client)
    res = client.post(
        "/api/analyze/text",
        headers=headers,
        json={
            "title": "Claim Verification Test",
            "text": "City transit authorities expanded electric bus capacity by 14% in 2025 according to municipal records. Air quality sensors across central districts recorded lower particulate emissions.",
            "use_demo_fallback": True,
        },
    )
    assert res.status_code == 202
    inv_id = res.json()["investigation_id"]

    text_res = client.get(f"/api/analyze/text/{inv_id}", headers=headers)
    assert text_res.status_code == 200
    data = text_res.json()
    assert data["status"] == "completed"
    assert len(data["extracted_claims"]) >= 1
    assert data["final_report"] is not None

    del_res = client.delete(f"/api/investigations/{inv_id}", headers=headers)
    assert del_res.status_code == 204
    assert client.get(f"/api/investigations/{inv_id}", headers=headers).status_code == 404


def test_sample_landmark_exif_gps_and_protected_media(client):
    sample_path = Path(__file__).resolve().parents[2] / "sample_data" / "sample_landmark_street.jpg"
    assert sample_path.exists()
    headers = _auth_headers(client)

    with open(sample_path, "rb") as f:
        res = client.post(
            "/api/analyze/image",
            headers=headers,
            files={"file": ("sample_landmark_street.jpg", f, "image/jpeg")},
            data={"title": "Prague Street Check", "use_demo_fallback": "true"},
        )
    assert res.status_code == 202
    inv_id = res.json()["investigation_id"]

    detail = client.get(f"/api/analyze/image/{inv_id}", headers=headers).json()
    assert detail["image_metadata"]["exif_present"] is True
    assert detail["image_metadata"]["camera_make"] == "Canon"
    assert abs(detail["image_metadata"]["gps_latitude"] - 50.086111) < 0.01
    assert abs(detail["image_metadata"]["gps_longitude"] - 14.417778) < 0.01

    media_id = detail["uploaded_media"]["id"]
    # Media endpoint must require auth
    assert client.get(f"/api/media/{media_id}").status_code == 401
    assert client.get(f"/api/media/{media_id}", headers=headers).status_code == 200

    # Clean up uploaded test file
    assert client.delete(f"/api/investigations/{inv_id}", headers=headers).status_code == 204


def test_sample_ai_city_strict_real_only_mode(client):
    sample_path = Path(__file__).resolve().parents[2] / "sample_data" / "sample_ai_city.png"
    assert sample_path.exists()
    headers = _auth_headers(client)

    with open(sample_path, "rb") as f:
        res = client.post(
            "/api/analyze/image",
            headers=headers,
            files={"file": ("sample_ai_city.png", f, "image/png")},
            data={"title": "Strict Mode AI Metadata Check", "use_demo_fallback": "false"},
        )
    assert res.status_code == 202
    inv_id = res.json()["investigation_id"]

    detail = client.get(f"/api/analyze/image/{inv_id}", headers=headers).json()
    assert detail["status"] == "completed"
    # Reverse search must strictly report unavailable without fabricating matches
    assert detail["reverse_search_results"][0]["status"] == "unavailable"
    assert detail["reverse_search_results"][0]["is_demo"] is False
    # Real local PNG metadata chunk detects Stable Diffusion XL
    assert detail["final_report"]["verdict_category"] == "Likely AI-Generated"
    assert client.delete(f"/api/investigations/{inv_id}", headers=headers).status_code == 204
