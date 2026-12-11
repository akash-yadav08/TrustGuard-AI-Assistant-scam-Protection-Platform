"""Community reporting: validation, normalisation, de-duplication, privacy masking."""
import re

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.url_heuristics import InvalidUrl, parse_url
from app.models import Report, ReportVote, User

TARGET_TYPES = ("phone", "url", "email", "social")
_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]+$")


class InvalidTarget(ValueError):
    pass


def normalize(target_type: str, value: str) -> str:
    v = value.strip()
    if target_type == "phone":
        digits = re.sub(r"[^\d+]", "", v)
        if not 7 <= len(digits.lstrip("+")) <= 15:
            raise InvalidTarget("Phone number must have 7-15 digits")
        return ("+" if digits.startswith("+") else "") + digits.lstrip("+")
    if target_type == "url":
        try:
            p = parse_url(v)
        except InvalidUrl as exc:
            raise InvalidTarget(str(exc)) from exc
        return p.host + (p.path_query.rstrip("/") if p.path_query not in ("", "/") else "")
    if target_type == "email":
        if not _EMAIL.match(v):
            raise InvalidTarget("Email address is not valid")
        return v.lower()
    if target_type == "social":
        handle = v.lstrip("@").lower()
        if not 2 <= len(handle) <= 200:
            raise InvalidTarget("Account handle or profile URL looks invalid")
        return handle
    raise InvalidTarget("Unknown target type")


def mask(target_type: str, value: str) -> str:
    """Phone numbers and emails are partially hidden in public listings."""
    if target_type == "phone":
        return value[:3] + "*" * max(len(value) - 5, 2) + value[-2:]
    if target_type == "email":
        local, _, domain = value.partition("@")
        return local[:1] + "***@" + domain
    return value


def create_report(db: Session, user: User, target_type: str, value: str, description: str) -> tuple[Report, bool]:
    """Returns (report, duplicate). A duplicate adds this user's vote to the existing report."""
    norm = normalize(target_type, value)
    existing = db.scalar(select(Report).where(Report.target_type == target_type, Report.normalized_value == norm))
    if existing:
        _add_vote(db, existing, user)
        return existing, True
    report = Report(target_type=target_type, target_value=value.strip()[:512], normalized_value=norm,
                    description=description.strip(), created_by=user.id)
    db.add(report)
    try:
        db.flush()
    except IntegrityError:  # lost a race with a concurrent identical report
        db.rollback()
        existing = db.scalar(select(Report).where(Report.target_type == target_type,
                                                  Report.normalized_value == norm))
        _add_vote(db, existing, user)
        return existing, True
    db.add(ReportVote(user_id=user.id, report_id=report.id))
    db.commit()
    return report, False


def _add_vote(db: Session, report: Report, user: User) -> None:
    already = db.scalar(select(ReportVote).where(ReportVote.user_id == user.id, ReportVote.report_id == report.id))
    if already:
        return
    db.add(ReportVote(user_id=user.id, report_id=report.id))
    report.report_count = (db.scalar(select(func.count()).select_from(ReportVote)
                                     .where(ReportVote.report_id == report.id)) or 0) + 1
    db.commit()
