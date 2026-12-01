"""
Deepfake Analysis, History & Forensic PDF Report Router (`app/routers/analysis.py`).

Provides job upload, status polling, full result retrieval, PDF report generation,
evidence artifact serving, paginated history, and job deletion without requiring JWT auth.
"""
from __future__ import annotations

import secrets
from typing import Any, Dict

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse

from app.config import settings
from app.database import (
    create_or_replace_job,
    delete_job,
    get_job,
    list_jobs,
    set_job_report_path,
)
from app.schemas import (
    AnalysisResultResponse,
    HistoryListResponse,
    JobStatusResponse,
    UploadAcceptedResponse,
)
from app.services import media, pipeline, report, storage

router = APIRouter(prefix="/analysis", tags=["Analysis, History & Reports"])


def _get_job_or_404(job_id: str) -> Dict[str, Any]:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis job '{job_id}' not found.",
        )
    return job


@router.post(
    "/upload",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=UploadAcceptedResponse,
    summary="Upload image, video, or audio for background forensic analysis",
)
async def upload_media(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Image, video, or audio file to analyze"),
) -> Dict[str, Any]:
    """
    Validate file extension, stream upload to disk with max-size protection, create
    an `analysis_jobs` record, and schedule background processing.
    """
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file or filename provided.",
        )

    media_type = media.detect_and_validate_media_type(
        filename=file.filename,
        content_type=file.content_type,
    )
    job_id = f"job_{secrets.token_hex(5)}"
    workspaces = storage.create_job_workspace(job_id)
    safe_name = storage.sanitize_filename(file.filename)
    dest_path = workspaces["job_dir"] / f"input_{safe_name}"

    await storage.save_upload_file_stream(file, dest_path)

    job = create_or_replace_job(
        job_id=job_id,
        media_type=media_type,
        original_filename=file.filename,
        file_path=dest_path.as_posix(),
        job_dir=workspaces["job_dir"].as_posix(),
        simulated=(settings.DETECTOR_BACKEND != "torch"),
        status="queued",
        stage="queued",
        progress=0,
    )

    background_tasks.add_task(pipeline.execute_analysis_pipeline, job_id)

    return {
        "jobId": job_id,
        "status": job.get("status", "queued"),
        "mediaType": media_type,
        "statusUrl": f"{settings.API_V1_PREFIX}/analysis/{job_id}/status",
        "resultUrl": f"{settings.API_V1_PREFIX}/analysis/{job_id}/result",
    }


@router.get(
    "/history",
    response_model=HistoryListResponse,
    summary="List analysis jobs (paginated)",
)
def get_analysis_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Dict[str, Any]:
    """Return paginated analysis job history across `/predict/*` and `/analysis/upload`."""
    total, jobs = list_jobs(limit=limit, offset=offset)
    items = [
        {
            "jobId": j["job_id"],
            "status": j["status"],
            "stage": j["stage"],
            "progress": j["progress"],
            "mediaType": j["media_type"],
            "filename": j["original_filename"],
            "verdict": j.get("verdict"),
            "riskScore": j.get("risk_score"),
            "riskLevel": j.get("risk_level"),
            "confidence": j.get("confidence"),
            "simulated": bool(j.get("simulated", True)),
            "createdAt": j["created_at"],
            "completedAt": j.get("completed_at"),
            "resultUrl": f"{settings.API_V1_PREFIX}/analysis/{j['job_id']}/result",
            "reportUrl": f"{settings.API_V1_PREFIX}/analysis/{j['job_id']}/report",
        }
        for j in jobs
    ]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items,
    }


@router.get(
    "/{jobId}/status",
    response_model=JobStatusResponse,
    summary="Poll job status, stage, and progress percentage",
)
def get_job_status(jobId: str) -> Dict[str, Any]:
    """Return current processing status and stage (0-100%) for an analysis job."""
    job = _get_job_or_404(jobId)
    return {
        "jobId": job["job_id"],
        "status": job["status"],
        "stage": job["stage"],
        "progress": job["progress"],
        "mediaType": job["media_type"],
        "filename": job["original_filename"],
        "createdAt": job["created_at"],
        "updatedAt": job["updated_at"],
        "completedAt": job.get("completed_at"),
        "error": job.get("error_message"),
    }


@router.get(
    "/{jobId}/result",
    response_model=AnalysisResultResponse,
    summary="Get complete multimodal analysis result (409 if not finished)",
)
def get_job_result(
    jobId: str,
    inline_images: bool = Query(
        default=False,
        description="If true, embeds base64 data URIs directly into modelOutputs and evidence[]",
    ),
) -> Dict[str, Any]:
    """
    Retrieve the full analysis result JSON once `status == 'completed'`.
    Returns 409 Conflict if the job is still queued/processing or failed.
    """
    job = _get_job_or_404(jobId)
    if job["status"] != "completed" or not job.get("result_json"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": f"Analysis job '{jobId}' is not finished yet (status={job['status']}, stage={job['stage']}).",
                "status": job["status"],
                "stage": job["stage"],
                "progress": job["progress"],
                "error": job.get("error_message"),
            },
        )

    result_payload = dict(job["result_json"])
    if inline_images:
        result_payload = storage.populate_inline_images(job["job_id"], result_payload)
    return result_payload


@router.get(
    "/{jobId}/report",
    summary="Download PDF forensic analysis report",
)
def download_job_report(jobId: str) -> FileResponse:
    """
    Generate on-demand (and cache) the downloadable PDF forensic report for `jobId`.
    """
    job = _get_job_or_404(jobId)
    if job["status"] != "completed" or not job.get("result_json"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot generate report: job '{jobId}' is in '{job['status']}' state.",
        )

    pdf_path = report.generate_pdf_report(job["job_id"], job["result_json"])
    if job.get("report_path") != pdf_path.as_posix():
        set_job_report_path(job["job_id"], pdf_path.as_posix())

    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"DeepShield_Report_{job['job_id']}.pdf",
    )


@router.get(
    "/{jobId}/evidence/{filename}",
    summary="Serve visual/acoustic evidence artifact file (Grad-CAM, frame, spectrogram)",
)
def get_job_evidence_file(jobId: str, filename: str) -> FileResponse:
    """
    Serve an extracted evidence image file for `jobId`. Protected against path traversal.
    """
    job = _get_job_or_404(jobId)
    file_path = storage.resolve_safe_evidence_path(job["job_id"], filename)
    return FileResponse(path=str(file_path))


@router.delete(
    "/{jobId}",
    summary="Delete an analysis job and all associated files on disk",
)
def delete_analysis_job(jobId: str) -> Dict[str, Any]:
    """Delete both the database job record and its workspace directory under `shared_storage/`."""
    job = _get_job_or_404(jobId)
    storage.delete_job_files(job["job_id"])
    delete_job(job["job_id"])
    return {
        "status": "deleted",
        "jobId": jobId,
        "message": f"Job '{jobId}' and all associated files were deleted.",
    }
