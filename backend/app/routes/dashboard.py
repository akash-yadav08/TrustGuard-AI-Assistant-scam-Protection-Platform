from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.schemas import AnalysisSummary, DashboardStats
from app.security.deps import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

GENERAL_TIPS = [
    "Never share OTPs, PINs or passwords, even with someone claiming to be your bank.",
    "Open banking and shopping sites by typing the address or using the official app, not links in messages.",
    "Be wary of anything urgent that asks for money, codes or secrecy.",
    "Turn on two-factor authentication for your email and payment accounts.",
]


def _recent(db: Session, user: User, kinds: tuple[str, ...] | None, n: int = 5) -> list[AnalysisSummary]:
    q = select(Analysis).where(Analysis.user_id == user.id)
    if kinds:
        q = q.where(Analysis.kind.in_(kinds))
    rows = db.scalars(q.order_by(Analysis.created_at.desc(), Analysis.id.desc()).limit(n)).all()
    return [AnalysisSummary.model_validate(r) for r in rows]


@router.get("/stats", response_model=DashboardStats)
def stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cats = dict.fromkeys(("low", "medium", "high", "critical"), 0)
    for cat, n in db.execute(select(Analysis.risk_category, func.count()).where(Analysis.user_id == user.id)
                             .group_by(Analysis.risk_category)):
        cats[cat] = n
    kinds = dict.fromkeys(("message", "url", "screenshot"), 0)
    for kind, n in db.execute(select(Analysis.kind, func.count()).where(Analysis.user_id == user.id)
                              .group_by(Analysis.kind)):
        kinds[kind] = n

    high = cats["high"] + cats["critical"]
    tips = list(GENERAL_TIPS)
    if high:
        tips.insert(0, f"You have {high} high-risk detection(s). If you interacted with any of them, "
                       "contact your bank and change affected passwords.")
    return DashboardStats(
        total_analyses=sum(cats.values()), high_risk_detections=high, by_category=cats, by_kind=kinds,
        recent=_recent(db, user, None), recent_urls=_recent(db, user, ("url",)),
        recent_messages=_recent(db, user, ("message", "screenshot")), recommendations=tips)
