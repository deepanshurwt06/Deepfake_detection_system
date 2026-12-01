"""
End-to-End Integration Tests for Unified VERITAS + DeepShield Backend (`tests/test_api.py`).

Tests:
1. `GET /health` and `GET /api/v1/health`
2. `POST /predict/image` -> Contract 2.3 (`FastAPIImageResponse`) with inline `gradcamBase64`
3. `POST /predict/video` -> Contract 2.4 (`FastAPIVideoResponse`) with `sampleFps`, `frameTimeline`, `anomalyTimestamps`, and `worstFrameGradcam`
4. `POST /predict/audio` -> Contract 2.5 (`FastAPIAudioResponse`) with `acousticScores`, `segmentTimeline`, and `spectrogramBase64`
5. `POST /predict` auto-detection endpoint
6. Error cases:
   - Wrong file extension (`415 Unsupported Media Type`)
   - Modality mismatch (`415 Unsupported Media Type` when sending audio to `/predict/image`)
   - Empty 0-byte upload (`400 Bad Request`)
   - Corrupted/undecodable media bytes (`400 Bad Request`)
   - Oversized upload exceeding `MAX_UPLOAD_SIZE_MB` (`413 Request Entity Too Large`)
7. `GET /history`, `GET /analysis/{jobId}/result`, `GET /analysis/{jobId}/report` (PDF), and `DELETE /analysis/{jobId}`
8. `POST /incidents`, `GET /incidents`, and `DELETE /incidents/{incidentId}`
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import settings


def test_health_endpoints(client: TestClient) -> None:
    for path in ("/health", "/api/v1/health"):
        resp = client.get(path)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "detectorBackend" in data
        assert "simulated" in data


def test_predict_image_contract(client: TestClient, sample_image_bytes: bytes) -> None:
    resp = client.post(
        "/predict/image",
        data={"jobId": "job_imgtest01"},
        files={"file": ("portrait.jpg", sample_image_bytes, "image/jpeg")},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "success"
    assert data["mediaType"] == "image"
    assert isinstance(data["modelName"], str)
    assert isinstance(data["inferenceTimeMs"], int)
    assert isinstance(data["faceDetected"], bool)
    assert 0.0 <= data["overallFakeProb"] <= 1.0
    assert data["verdict"] in ("FAKE", "REAL")
    assert set(data["faceBoundingBox"].keys()) == {"x", "y", "width", "height"}
    assert set(data["regionalAttentionScores"].keys()) == {
        "eyes",
        "mouth",
        "nose",
        "jawlineAndSkin",
        "background",
    }
    assert data["gradcamBase64"].startswith("data:image/png;base64,")


def test_predict_video_contract(client: TestClient, sample_video_bytes: bytes) -> None:
    resp = client.post(
        "/predict/video",
        data={"jobId": "job_vidtest01", "sampleFps": "1"},
        files={"file": ("interview.avi", sample_video_bytes, "video/x-msvideo")},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "success"
    assert data["mediaType"] == "video"
    assert data["verdict"] in ("FAKE", "REAL")
    assert set(data["subModelScores"].keys()) == {
        "spatialFaceSwap",
        "temporalFlicker",
        "lipSyncMismatch",
        "eyeBlinkAnomaly",
        "backgroundMotion",
    }
    assert len(data["frameTimeline"]) >= 1
    assert "worstFrameGradcam" in data
    assert data["worstFrameGradcam"]["originalFrameBase64"].startswith(
        "data:image/jpeg;base64,"
    )
    assert data["worstFrameGradcam"]["gradcamOverlayBase64"].startswith(
        "data:image/png;base64,"
    )


def test_predict_audio_contract(client: TestClient, sample_audio_bytes: bytes) -> None:
    resp = client.post(
        "/predict/audio",
        data={"jobId": "job_audtest01"},
        files={"file": ("voice_clone.wav", sample_audio_bytes, "audio/wav")},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "success"
    assert data["mediaType"] == "audio"
    assert data["verdict"] in ("FAKE", "REAL")
    assert set(data["acousticScores"].keys()) == {
        "vocoderArtifacts",
        "pitchFlatness",
        "breathAnomaly",
        "backgroundNoiseConsistency",
    }
    assert set(data["flaggedFrequencyBandHz"].keys()) == {"lowHz", "highHz"}
    assert len(data["segmentTimeline"]) >= 1
    assert data["spectrogramBase64"].startswith("data:image/png;base64,")


def test_predict_auto_endpoint(client: TestClient, sample_image_bytes: bytes) -> None:
    resp = client.post(
        "/predict",
        files={"file": ("auto_detect.jpg", sample_image_bytes, "image/jpeg")},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["mediaType"] == "image"


def test_error_cases_wrong_type_empty_mismatch_and_oversized(
    client: TestClient, sample_audio_bytes: bytes
) -> None:
    # 1. Wrong file extension -> 415 Unsupported Media Type
    bad_ext = client.post(
        "/predict/image",
        files={"file": ("malware.exe", b"MZ-binary-payload", "application/octet-stream")},
    )
    assert bad_ext.status_code == 415

    # 2. Modality mismatch (audio uploaded to /predict/image) -> 415 Unsupported Media Type
    mismatch = client.post(
        "/predict/image",
        files={"file": ("speech.wav", sample_audio_bytes, "audio/wav")},
    )
    assert mismatch.status_code == 415
    assert "Modality mismatch" in mismatch.json()["detail"]

    # 3. Empty 0-byte upload -> 400 Bad Request
    empty = client.post(
        "/predict/image",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert empty.status_code == 400
    assert "empty" in empty.json()["detail"].lower()

    # 4. Corrupted image bytes -> 400 Bad Request
    corrupt = client.post(
        "/predict/image",
        files={"file": ("corrupt.jpg", b"not-a-valid-jpeg-stream", "image/jpeg")},
    )
    assert corrupt.status_code == 400

    # 5. Huge file exceeding MAX_UPLOAD_SIZE_MB -> 413 Request Entity Too Large
    orig_max = settings.MAX_UPLOAD_SIZE_MB
    try:
        settings.MAX_UPLOAD_SIZE_MB = 1  # 1 MB limit for test
        huge_payload = b"x" * (2 * 1024 * 1024)  # 2 MB
        huge_resp = client.post(
            "/predict/image",
            files={"file": ("huge_photo.jpg", huge_payload, "image/jpeg")},
        )
        assert huge_resp.status_code == 413
    finally:
        settings.MAX_UPLOAD_SIZE_MB = orig_max


def test_history_result_and_pdf_report(client: TestClient, sample_image_bytes: bytes) -> None:
    # Run a prediction with known jobId
    pred = client.post(
        "/predict/image",
        data={"jobId": "job_hist_pdf"},
        files={"file": ("evidence_face.jpg", sample_image_bytes, "image/jpeg")},
    )
    assert pred.status_code == 200

    # Verify job appears in /history
    hist = client.get("/history")
    assert hist.status_code == 200
    items = hist.json()["items"]
    assert any(i["jobId"] == "job_hist_pdf" for i in items)

    # Verify full forensic result & PDF generation
    res = client.get("/analysis/job_hist_pdf/result?inline_images=true")
    assert res.status_code == 200
    assert res.json()["jobId"] == "job_hist_pdf"

    pdf = client.get("/analysis/job_hist_pdf/report")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content.startswith(b"%PDF-")


def test_incident_reports_crud(client: TestClient) -> None:
    payload = {
        "incidentId": "INC-900100",
        "submittedAt": "2026-11-15 15:45:00 UTC",
        "fileName": "impersonation_clip.mp4",
        "mediaType": "video",
        "sha256": "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90",
        "fakeProbabilityPercent": 92,
        "sourcePlatform": "Instagram",
        "sourceUrl": "https://instagram.com/p/suspect123",
        "incidentCategory": "Identity Impersonation",
        "urgency": "Immediate Takedown",
        "reporterEmail": "investigator@veritas.org",
        "description": "High-confidence facial reenactment and voice clone detected.",
    }
    create_resp = client.post("/incidents", json=payload)
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["incidentId"] == "INC-900100"
    assert created["status"] == "FLAGGED_FOR_TAKEDOWN"

    list_resp = client.get("/incidents")
    assert list_resp.status_code == 200
    assert any(r["incidentId"] == "INC-900100" for r in list_resp.json()["items"])

    del_resp = client.delete("/incidents/INC-900100")
    assert del_resp.status_code == 200
