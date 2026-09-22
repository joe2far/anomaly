"""Feedback endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from anomaly.db import get_session
from anomaly.db.models import Feedback, Finding, Verdict

router = APIRouter()


class FeedbackRequest(BaseModel):
    verdict: Verdict
    note: str = ""


@router.post("/findings/{finding_id}/feedback")
async def post_feedback(
    finding_id: str, req: FeedbackRequest, session: Session = Depends(get_session)
) -> dict:
    f = session.get(Finding, finding_id)
    if f is None:
        raise HTTPException(404, "finding not found")
    row = Feedback(finding_id=finding_id, verdict=req.verdict, note=req.note)
    f.reviewed = True
    session.add(row)
    session.add(f)
    session.commit()
    return {"ok": True, "finding_id": finding_id, "verdict": req.verdict.value}
