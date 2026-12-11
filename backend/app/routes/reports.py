from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Report, User
from app.schemas import Page, ReportIn, ReportOut, ReportStatusIn
from app.security.deps import get_current_user, require_role
from app.services import reports as svc

router = APIRouter(prefix="/api/reports", tags=["community"])


def _out(r: Report, duplicate: bool = False) -> ReportOut:
    # reporter identity is never exposed; phones/emails are masked in listings
    return ReportOut(id=r.id, target_type=r.target_type, target=svc.mask(r.target_type, r.normalized_value),
                     description=r.description, status=r.status, report_count=r.report_count,
                     created_at=r.created_at, duplicate=duplicate)


@router.post("", response_model=ReportOut)
def create_report(body: ReportIn, response: Response, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    try:
        report, duplicate = svc.create_report(db, user, body.target_type, body.target_value, body.description)
    except svc.InvalidTarget as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    response.status_code = status.HTTP_200_OK if duplicate else status.HTTP_201_CREATED
    return _out(report, duplicate)


@router.get("", response_model=Page)
def list_reports(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                 target_type: str | None = Query(None, pattern="^(phone|url|email|social)$"),
                 report_status: str | None = Query(None, alias="status", pattern="^(pending|verified|rejected)$"),
                 db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    where = []
    if target_type:
        where.append(Report.target_type == target_type)
    if report_status and user.role in ("moderator", "admin"):
        where.append(Report.status == report_status)
    elif report_status and report_status != "rejected":
        where.append(Report.status == report_status)
    else:
        where.append(Report.status != "rejected")
    total = db.scalar(select(func.count()).select_from(Report).where(*where)) or 0
    rows = db.scalars(select(Report).where(*where).order_by(Report.created_at.desc(), Report.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=[_out(r) for r in rows], total=total, page=page, page_size=page_size)


@router.patch("/{report_id}/status", response_model=ReportOut)
def set_status(report_id: int, body: ReportStatusIn, db: Session = Depends(get_db),
               mod: User = Depends(require_role("moderator", "admin"))):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    report.status = body.status
    report.reviewed_by = mod.id
    db.commit()
    return _out(report)
