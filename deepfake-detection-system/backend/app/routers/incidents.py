"""
Deepfake Incident Report & Takedown Registry Router (`app/routers/incidents.py`).

Persists cryptographic incident reports submitted from the VERITAS `/report` page:
- `GET    /incidents`             -> list submitted incident reports
- `POST   /incidents`             -> register a new incident report with SHA-256 hash
- `DELETE /incidents/{incidentId}` -> remove an incident report
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Query, status

from app.database import (
    delete_incident_report,
    list_incident_reports,
    save_incident_report,
)
from app.schemas import (
    IncidentReportCreateRequest,
    IncidentReportListResponse,
    IncidentReportSchema,
)

router = APIRouter(prefix="/incidents", tags=["Incident Reports"])


@router.get(
    "",
    response_model=IncidentReportListResponse,
    summary="List registered deepfake incident reports",
)
def get_incidents(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> Dict[str, Any]:
    items = list_incident_reports(limit=limit, offset=offset)
    return {
        "total": len(items),
        "items": items,
    }


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=IncidentReportSchema,
    summary="Register a new deepfake incident takedown report",
)
def create_incident(payload: IncidentReportCreateRequest) -> Dict[str, Any]:
    incident_id = (
        payload.incidentId.strip()
        if (payload.incidentId and payload.incidentId.strip())
        else f"INC-{secrets.randbelow(900000) + 100000}"
    )
    submitted_at = (
        payload.submittedAt.strip()
        if (payload.submittedAt and payload.submittedAt.strip())
        else datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )
    computed_status = payload.status or (
        "FLAGGED_FOR_TAKEDOWN"
        if payload.urgency == "Immediate Takedown"
        else "UNDER_REVIEW"
    )
    saved = save_incident_report(
        {
            "incidentId": incident_id,
            "submittedAt": submitted_at,
            "fileName": payload.fileName.strip(),
            "mediaType": payload.mediaType,
            "sha256": payload.sha256.strip(),
            "fakeProbabilityPercent": payload.fakeProbabilityPercent,
            "sourcePlatform": payload.sourcePlatform,
            "sourceUrl": payload.sourceUrl.strip(),
            "incidentCategory": payload.incidentCategory,
            "urgency": payload.urgency,
            "reporterEmail": payload.reporterEmail.strip(),
            "description": payload.description.strip(),
            "status": computed_status,
        }
    )
    return saved


@router.delete(
    "/{incidentId}",
    summary="Delete an incident report by ID",
)
def remove_incident(incidentId: str) -> Dict[str, Any]:
    deleted = delete_incident_report(incidentId)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident report '{incidentId}' not found.",
        )
    return {
        "status": "deleted",
        "incidentId": incidentId,
    }
