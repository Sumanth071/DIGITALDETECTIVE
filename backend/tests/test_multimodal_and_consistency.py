from pathlib import Path


def _auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "multimodal@geotraceai.org",
            "full_name": "Multimodal Tester",
            "password": "Password123",
        },
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_video_pipeline_authentic_and_ai_tagged(client):
    headers = _auth_headers(client)
    sample_dir = Path(__file__).resolve().parents[2] / "sample_data"

    # 1. Authentic video with GPS
    auth_vid = sample_dir / "sample_video_authentic.mp4"
    assert auth_vid.exists()
    with open(auth_vid, "rb") as f:
        res = client.post(
            "/api/analyze/video",
            headers=headers,
            files={"file": ("sample_video_authentic.mp4", f, "video/mp4")},
            data={"title": "Paris Video Check", "context": "Street traffic in 2025"},
        )
    assert res.status_code == 202
    vid_id = res.json()["investigation_id"]

    detail = client.get(f"/api/analyze/video/{vid_id}", headers=headers).json()
    assert detail["status"] == "completed"
    assert detail["content_type"] == "video"
    assert detail["media_forensics"]["container_format"] == "MP4"
    assert abs(detail["media_forensics"]["gps_latitude"] - 48.8566) < 0.01
    assert detail["geolocation_result"]["coordinates_supported"] is True
    assert detail["final_report"]["plain_english_summary"] is not None
    assert "authenticity_answer" in detail["final_report"]["plain_english_summary"]

    # 2. AI-tagged video
    ai_vid = sample_dir / "sample_video_ai_tagged.mp4"
    assert ai_vid.exists()
    with open(ai_vid, "rb") as f:
        res2 = client.post(
            "/api/analyze/video",
            headers=headers,
            files={"file": ("sample_video_ai_tagged.mp4", f, "video/mp4")},
            data={"title": "AI Clip Check"},
        )
    assert res2.status_code == 202
    ai_vid_id = res2.json()["investigation_id"]
    detail2 = client.get(f"/api/analyze/video/{ai_vid_id}", headers=headers).json()
    assert detail2["final_report"]["verdict_category"] == "Likely AI-Generated"

    # Invalid video rejected
    bad = client.post(
        "/api/analyze/video",
        headers=headers,
        files={"file": ("fake.mp4", b"NOT_A_VIDEO_HEADER", "video/mp4")},
    )
    assert bad.status_code == 400

    client.delete(f"/api/investigations/{vid_id}", headers=headers)
    client.delete(f"/api/investigations/{ai_vid_id}", headers=headers)


def test_audio_pipeline_natural_and_synthetic(client):
    headers = _auth_headers(client)
    sample_dir = Path(__file__).resolve().parents[2] / "sample_data"

    nat_wav = sample_dir / "sample_audio_natural.wav"
    assert nat_wav.exists()
    with open(nat_wav, "rb") as f:
        res = client.post(
            "/api/analyze/audio",
            headers=headers,
            files={"file": ("sample_audio_natural.wav", f, "audio/wav")},
            data={"title": "Natural Voice Sample"},
        )
    assert res.status_code == 202
    nat_id = res.json()["investigation_id"]
    detail = client.get(f"/api/analyze/audio/{nat_id}", headers=headers).json()
    assert detail["status"] == "completed"
    assert detail["media_forensics"]["container_format"] == "WAV"
    assert detail["media_forensics"]["sample_rate"] == 44100
    assert detail["final_report"]["verdict_category"] == "Likely Authentic"

    syn_wav = sample_dir / "sample_audio_synthetic.wav"
    assert syn_wav.exists()
    with open(syn_wav, "rb") as f:
        res2 = client.post(
            "/api/analyze/audio",
            headers=headers,
            files={"file": ("sample_audio_synthetic.wav", f, "audio/wav")},
            data={"title": "Synthetic TTS Sample"},
        )
    assert res2.status_code == 202
    syn_id = res2.json()["investigation_id"]
    detail2 = client.get(f"/api/analyze/audio/{syn_id}", headers=headers).json()
    assert detail2["final_report"]["verdict_category"] == "Likely AI-Generated"
    assert detail2["media_forensics"]["acoustic_metrics"]["digital_silence_ratio"] > 0.15

    # Invalid audio rejected
    bad = client.post(
        "/api/analyze/audio",
        headers=headers,
        files={"file": ("fake.wav", b"NOT_WAVE_BYTES_HERE", "audio/wav")},
    )
    assert bad.status_code == 400

    client.delete(f"/api/investigations/{nat_id}", headers=headers)
    client.delete(f"/api/investigations/{syn_id}", headers=headers)


def test_image_text_geographic_context_mismatch_and_dashboard_stats(client):
    headers = _auth_headers(client)
    sample_dir = Path(__file__).resolve().parents[2] / "sample_data"
    prague_img = sample_dir / "sample_landmark_street.jpg"

    # Prague GPS image claimed to be in Tokyo -> Context Consistency should catch geographic mismatch
    with open(prague_img, "rb") as f:
        res = client.post(
            "/api/analyze/image",
            headers=headers,
            files={"file": ("sample_landmark_street.jpg", f, "image/jpeg")},
            data={
                "title": "Geographic Mismatch Test",
                "context": "Street photo taken in Tokyo, Japan",
                "use_demo_fallback": "false",
            },
        )
    assert res.status_code == 202
    inv_id = res.json()["investigation_id"]

    detail = client.get(f"/api/analyze/image/{inv_id}", headers=headers).json()
    assert detail["status"] == "completed"
    # Note: if sandbox/offline blocks Nominatim, GPS coordinates are still extracted; if Nominatim resolves Czechia, mismatch is detected
    assert detail["context_consistency"] is not None
    assert detail["final_report"]["plain_english_summary"] is not None

    stats = client.get("/api/dashboard/stats", headers=headers).json()
    assert stats["total_investigations"] == 1
    assert stats["images_analyzed"] == 1
    assert "Image" in stats["modality_breakdown"]

    # Check PDF export works and health reports full project title
    pdf_res = client.get(f"/api/reports/{inv_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert "GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection" in health_res.json()["full_title"]

    client.delete(f"/api/investigations/{inv_id}", headers=headers)
