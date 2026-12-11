from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Analysis, User
from app.schemas import AnalysisOut, AnalysisSummary, MessageIn, Page, UrlIn
from app.security.deps import get_current_user
from app.services import ocr, storage
from app.services.message_analysis import analyze_message
from app.services.url_analysis import InvalidUrl, analyze_url

router = APIRouter(prefix="/api/analyze", tags=["analysis"])


def _save(db: Session, user: User, kind: str, preview: str, result: dict) -> AnalysisOut:
    row = Analysis(user_id=user.id, kind=kind, input_preview=preview[:200], risk_score=result["risk_score"],
                   risk_category=result["risk_category"], result=result)
    db.add(row)
    db.commit()
    return _to_out(row)


def _to_out(row: Analysis) -> AnalysisOut:
    return AnalysisOut(id=row.id, created_at=row.created_at, **row.result)


@router.post("/message", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
def analyze_message_route(body: MessageIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    result = analyze_message(body.text)
    return _save(db, user, "message", " ".join(body.text.split()), result)


@router.post("/url", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
def analyze_url_route(body: UrlIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        result = analyze_url(body.url)
    except InvalidUrl as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    return _save(db, user, "url", result["url"]["normalized"], result)


@router.post("/screenshot", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
def analyze_screenshot_route(file: UploadFile = File(...), db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    try:
        img, ext = ocr.load_image(data)
        text = ocr.extract_text(img)
        qr_urls = ocr.decode_qr_urls(img)
    except ocr.ImageRejected as exc:
        code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE if "larger" in str(exc) else status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        raise HTTPException(code, str(exc)) from None
    except ocr.OcrUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from None

    if len(text) < 10 and not qr_urls:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "No readable text or QR code was found. Try a sharper, larger screenshot.")

    result = analyze_message(text, extra_urls=qr_urls, kind="screenshot")
    result["extracted_text"] = text[:3000]
    result["qr_urls"] = qr_urls
    key = storage.store_upload(user.id, data, ext)
    if key:
        result["stored_object"] = key
    preview = " ".join(text.split()) or f"QR code: {qr_urls[0]}"
    return _save(db, user, "screenshot", preview, result)


def _history(db: Session, user: User, kinds: tuple[str, ...], page: int, page_size: int) -> Page:
    where = (Analysis.user_id == user.id, Analysis.kind.in_(kinds))
    total = db.scalar(select(func.count()).select_from(Analysis).where(*where)) or 0
    rows = db.scalars(select(Analysis).where(*where).order_by(Analysis.created_at.desc(), Analysis.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=[AnalysisSummary.model_validate(r) for r in rows], total=total, page=page, page_size=page_size)


@router.get("/history", response_model=Page)
def message_history(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _history(db, user, ("message", "screenshot"), page, page_size)


@router.get("/url/history", response_model=Page)
def url_history(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _history(db, user, ("url",), page, page_size)


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(analysis_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(Analysis, analysis_id)
    if not row or row.user_id != user.id:  # same 404 for "not yours" to avoid leaking ids
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return _to_out(row)
