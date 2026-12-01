"""
Stage 2 Synchronous Prediction Router (`app/routers/predict.py`).

Implements the primary endpoints called by the VERITAS Next.js frontend:
- `POST /predict/image` -> returns `ImageModelOutput` (`FastAPIImageResponse`, Contract 2.3)
- `POST /predict/video` -> returns `VideoModelOutput` (`FastAPIVideoResponse`, Contract 2.4)
- `POST /predict/audio` -> returns `AudioModelOutput` (`FastAPIAudioResponse`, Contract 2.5)
- `POST /predict`       -> auto-detects modality from uploaded file and returns the matching schema
"""
from __future__ import annotations

import secrets
from typing import Any, Dict, Literal, Optional, Union

from fastapi import APIRouter, File, Form, HTTPException, Path as PathParam, UploadFile, status

from app.database import delete_job
from app.schemas import AudioModelOutput, ImageModelOutput, VideoModelOutput
from app.services import media, pipeline, storage

router = APIRouter(tags=["Stage 2 Neural Prediction"])


async def _handle_prediction(
    file: UploadFile,
    expected_media_type: Optional[str] = None,
    job_id_form: Optional[str] = None,
    sample_fps_form: Optional[float] = None,
) -> Dict[str, Any]:
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No media file or filename provided in form data.",
        )

    detected_type = media.detect_and_validate_media_type(
        filename=file.filename,
        content_type=file.content_type,
        expected_media_type=expected_media_type,
    )

    clean_job_id = (
        storage.sanitize_filename(job_id_form.strip())
        if (job_id_form and job_id_form.strip())
        else f"job_{secrets.token_hex(4)}"
    )

    workspaces = storage.create_job_workspace(clean_job_id)
    safe_name = storage.sanitize_filename(file.filename)
    dest_path = workspaces["job_dir"] / f"input_{safe_name}"

    await storage.save_upload_file_stream(file, dest_path)

    try:
        result = pipeline.run_sync_stage2_prediction(
            job_id=clean_job_id,
            media_type=detected_type,
            original_filename=file.filename,
            input_path=dest_path,
            sample_fps=sample_fps_form,
        )
        return result
    except ValueError as exc:
        storage.delete_job_files(clean_job_id)
        delete_job(clean_job_id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/predict/{mediaType}",
    response_model=Union[ImageModelOutput, VideoModelOutput, AudioModelOutput],
    summary="Run Stage 2 deepfake detection on an image, video, or audio file",
)
async def predict_by_modality(
    mediaType: Literal["image", "video", "audio"] = PathParam(
        ..., description="Target media modality: image, video, or audio"
    ),
    file: UploadFile = File(..., description="Media file to inspect"),
    jobId: Optional[str] = Form(default=None, description="Optional client job ID (e.g. job_<sha256>)"),
    sampleFps: Optional[float] = Form(default=None, description="Optional video frame sampling rate in FPS"),
) -> Dict[str, Any]:
    """
    Synchronous Stage 2 endpoint directly consumed by VERITAS frontend (`fetchFastAPIModel`).
    Validates file type & size, runs preprocessing + model inference, records history, and returns
    Contract 2.3 (image), 2.4 (video), or 2.5 (audio) JSON with inline base64 visual overlays.
    """
    return await _handle_prediction(
        file=file,
        expected_media_type=mediaType,
        job_id_form=jobId,
        sample_fps_form=sampleFps,
    )


@router.post(
    "/predict",
    response_model=Union[ImageModelOutput, VideoModelOutput, AudioModelOutput],
    summary="Auto-detect media type and run Stage 2 deepfake detection",
)
async def predict_auto(
    file: UploadFile = File(..., description="Image, video, or audio file to inspect"),
    jobId: Optional[str] = Form(default=None, description="Optional client job ID"),
    sampleFps: Optional[float] = Form(default=None, description="Optional video frame sampling rate in FPS"),
) -> Dict[str, Any]:
    """
    Convenience endpoint that automatically detects whether the uploaded file is an image,
    video, or audio clip and returns the corresponding Stage 2 response JSON.
    """
    return await _handle_prediction(
        file=file,
        expected_media_type=None,
        job_id_form=jobId,
        sample_fps_form=sampleFps,
    )
