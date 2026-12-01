"""
File & Evidence Storage Service for DeepShield.

Handles chunked multipart file uploads with size enforcement, job workspace creation,
decoding base64 evidence artifacts into disk files (so large base64 strings are never
stored in the database), path-traversal-safe evidence resolution, and job cleanup.
"""
from __future__ import annotations

import base64
import copy
import mimetypes
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Tuple

from fastapi import HTTPException, UploadFile, status

from app.config import settings

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_filename(filename: str) -> str:
    """Sanitize a user-supplied filename while keeping its extension."""
    raw_name = Path(filename or "upload.bin").name
    cleaned = SAFE_FILENAME_RE.sub("_", raw_name).lstrip(".")
    return cleaned or "upload.bin"


def get_job_dir(job_id: str) -> Path:
    """Return the root workspace directory for a given jobId."""
    safe_id = SAFE_FILENAME_RE.sub("_", job_id)
    return (settings.SHARED_STORAGE_DIR / safe_id).resolve()


def create_job_workspace(job_id: str) -> Dict[str, Path]:
    """Create and return standard subdirectories for a job."""
    job_dir = get_job_dir(job_id)
    frames_dir = job_dir / "frames"
    evidence_dir = job_dir / "evidence"
    for d in (job_dir, frames_dir, evidence_dir):
        d.mkdir(parents=True, exist_ok=True)
    return {
        "job_dir": job_dir,
        "frames_dir": frames_dir,
        "evidence_dir": evidence_dir,
    }


async def save_upload_file_stream(upload_file: UploadFile, destination: Path) -> int:
    """
    Stream an uploaded file to disk in 1 MB chunks, enforcing MAX_UPLOAD_SIZE_MB.
    Returns total bytes written.
    """
    max_bytes = settings.max_upload_bytes
    total_bytes = 0
    chunk_size = 1024 * 1024  # 1 MB

    try:
        with destination.open("wb") as out_f:
            while True:
                chunk = await upload_file.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    out_f.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Uploaded file exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
                    )
                out_f.write(chunk)
    finally:
        await upload_file.close()

    if total_bytes == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    return total_bytes


def _decode_data_uri(data_uri: str) -> Tuple[bytes, str]:
    """Decode a `data:image/...;base64,...` URI into raw bytes and file extension."""
    if not data_uri:
        return b"", ".png"
    ext = ".png"
    payload = data_uri
    if data_uri.startswith("data:") and ";base64," in data_uri:
        header, payload = data_uri.split(";base64,", 1)
        mime = header.replace("data:", "").strip().lower()
        if "jpeg" in mime or "jpg" in mime:
            ext = ".jpg"
        elif "webp" in mime:
            ext = ".webp"
    raw = base64.b64decode(payload)
    return raw, ext


def _encode_file_to_data_uri(file_path: Path) -> str:
    """Encode an evidence image file on disk into a `data:image/...;base64,...` string."""
    mime, _ = mimetypes.guess_type(str(file_path))
    if not mime:
        mime = "image/png"
    b64 = base64.b64encode(file_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def extract_and_save_evidence(
    job_id: str,
    model_outputs: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Extract base64 images from model_outputs (2.3, 2.4, 2.5), save them as binary files
    under `{STORAGE}/{jobId}/evidence/`, replace base64 fields in `model_outputs` with
    evidence URLs so the DB never stores raw base64, and return `(sanitized_outputs, evidence_list)`.
    """
    workspaces = create_job_workspace(job_id)
    evidence_dir = workspaces["evidence_dir"]
    cleaned = copy.deepcopy(model_outputs)
    evidence_items: List[Dict[str, Any]] = []

    def _save_item(b64_str: str, base_name: str, label: str, ev_type: str) -> str:
        if not b64_str or not b64_str.startswith("data:"):
            return b64_str
        raw_bytes, ext = _decode_data_uri(b64_str)
        filename = f"{base_name}{ext}"
        file_path = evidence_dir / filename
        file_path.write_bytes(raw_bytes)
        url = f"{settings.API_V1_PREFIX}/analysis/{job_id}/evidence/{filename}"
        evidence_items.append(
            {
                "name": label,
                "type": ev_type,
                "filename": filename,
                "url": url,
            }
        )
        return url

    # 2.3 Image model output
    if "image" in cleaned and isinstance(cleaned["image"], dict):
        img_out = cleaned["image"]
        if img_out.get("gradcamBase64"):
            img_out["gradcamBase64"] = _save_item(
                img_out["gradcamBase64"],
                "image_gradcam",
                "Image Grad-CAM Attention Overlay",
                "gradcam",
            )

    # 2.4 Video model output
    if "video" in cleaned and isinstance(cleaned["video"], dict):
        vid_out = cleaned["video"]
        wf = vid_out.get("worstFrameGradcam")
        if isinstance(wf, dict):
            if wf.get("originalFrameBase64"):
                wf["originalFrameBase64"] = _save_item(
                    wf["originalFrameBase64"],
                    "worst_frame_original",
                    "Peak Anomaly Original Frame",
                    "frame",
                )
            if wf.get("gradcamOverlayBase64"):
                wf["gradcamOverlayBase64"] = _save_item(
                    wf["gradcamOverlayBase64"],
                    "worst_frame_gradcam",
                    "Peak Anomaly Grad-CAM Overlay",
                    "gradcam",
                )

    # 2.5 Audio model output
    if "audio" in cleaned and isinstance(cleaned["audio"], dict):
        aud_out = cleaned["audio"]
        if aud_out.get("spectrogramBase64"):
            aud_out["spectrogramBase64"] = _save_item(
                aud_out["spectrogramBase64"],
                "audio_spectrogram",
                "Audio Acoustic Spectrogram",
                "spectrogram",
            )

    return cleaned, evidence_items


def populate_inline_images(job_id: str, result_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    When `?inline_images=true` is passed to the result endpoint, read evidence files
    from disk and re-embed `data:image/...;base64,...` strings into modelOutputs and evidence[].
    """
    hydrated = copy.deepcopy(result_payload)
    evidence_dir = get_job_dir(job_id) / "evidence"

    def _url_to_data_uri(val: Any) -> Any:
        if not isinstance(val, str) or "/evidence/" not in val:
            return val
        fname = val.rsplit("/evidence/", 1)[-1].split("?")[0]
        fpath = (evidence_dir / fname).resolve()
        if fpath.exists() and fpath.parent == evidence_dir.resolve():
            return _encode_file_to_data_uri(fpath)
        return val

    model_outputs = hydrated.get("modelOutputs", {})
    if "image" in model_outputs and isinstance(model_outputs["image"], dict):
        model_outputs["image"]["gradcamBase64"] = _url_to_data_uri(
            model_outputs["image"].get("gradcamBase64")
        )
    if "video" in model_outputs and isinstance(model_outputs["video"], dict):
        wf = model_outputs["video"].get("worstFrameGradcam")
        if isinstance(wf, dict):
            wf["originalFrameBase64"] = _url_to_data_uri(wf.get("originalFrameBase64"))
            wf["gradcamOverlayBase64"] = _url_to_data_uri(wf.get("gradcamOverlayBase64"))
    if "audio" in model_outputs and isinstance(model_outputs["audio"], dict):
        model_outputs["audio"]["spectrogramBase64"] = _url_to_data_uri(
            model_outputs["audio"].get("spectrogramBase64")
        )

    for item in hydrated.get("evidence", []):
        if isinstance(item, dict) and item.get("filename"):
            fpath = (evidence_dir / item["filename"]).resolve()
            if fpath.exists() and fpath.parent == evidence_dir.resolve():
                item["base64Data"] = _encode_file_to_data_uri(fpath)

    return hydrated


def resolve_safe_evidence_path(job_id: str, filename: str) -> Path:
    """
    Resolve an evidence file path safely, preventing directory traversal attacks
    (e.g. `../../etc/passwd` or `..\\Windows\\win.ini`).
    """
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid evidence filename.",
        )
    evidence_dir = (get_job_dir(job_id) / "evidence").resolve()
    target = (evidence_dir / filename).resolve()
    try:
        target.relative_to(evidence_dir)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal attempt blocked.",
        )
    if not target.exists() or not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence file not found.",
        )
    return target


def delete_job_files(job_id: str) -> None:
    """Remove the entire workspace directory for a job on disk."""
    job_dir = get_job_dir(job_id)
    if job_dir.exists() and job_dir.is_dir():
        shutil.rmtree(job_dir, ignore_errors=True)
