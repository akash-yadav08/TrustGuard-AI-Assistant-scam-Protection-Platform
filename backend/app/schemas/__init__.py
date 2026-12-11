"""Pydantic request/response schemas."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

RiskCategory = Literal["low", "medium", "high", "critical"]


# ---------- auth ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(default="", max_length=120)

    @field_validator("password")
    @classmethod
    def _strength(cls, v: str) -> str:
        if v.lower() == v or v.upper() == v or not any(c.isdigit() for c in v):
            raise ValueError("Password needs upper and lower case letters and a number")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    new_password: str = Field(min_length=10, max_length=128)

    _strength = field_validator("new_password")(RegisterIn._strength.__func__)  # type: ignore[attr-defined]


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: str
    created_at: datetime


# ---------- analysis ----------
class MessageIn(BaseModel):
    text: str = Field(min_length=5, max_length=10_000)


class UrlIn(BaseModel):
    url: str = Field(min_length=3, max_length=2048)


class SignalOut(BaseModel):
    id: str
    label: str
    weight: float
    detail: str
    source: Literal["heuristic", "threat_intel"]


class AnalysisOut(BaseModel):
    id: int
    kind: str
    risk_score: int
    risk_category: RiskCategory
    verdict_basis: Literal["heuristic", "confirmed_threat_intel"]
    confidence: float
    confidence_label: str
    uncertainty_note: str
    signals: list[SignalOut]
    threat_intel: list[dict[str, Any]]
    explanation: str
    ai_explanation: str | None = None
    recommendations: list[str]
    disclaimer: str
    created_at: datetime
    # kind-specific extras
    url: dict[str, Any] | None = None
    links: list[dict[str, Any]] | None = None
    extracted_text: str | None = None
    qr_urls: list[str] | None = None


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: str
    input_preview: str
    risk_score: int
    risk_category: RiskCategory
    created_at: datetime


class Page(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int


# ---------- dashboard ----------
class DashboardStats(BaseModel):
    total_analyses: int
    high_risk_detections: int
    by_category: dict[str, int]
    by_kind: dict[str, int]
    recent: list[AnalysisSummary]
    recent_urls: list[AnalysisSummary]
    recent_messages: list[AnalysisSummary]
    recommendations: list[str]


# ---------- community reports ----------
class ReportIn(BaseModel):
    target_type: Literal["phone", "url", "email", "social"]
    target_value: str = Field(min_length=3, max_length=512)
    description: str = Field(default="", max_length=1000)


class ReportOut(BaseModel):
    id: int
    target_type: str
    target: str  # masked for phones/emails
    description: str
    status: str
    report_count: int
    created_at: datetime
    duplicate: bool = False


class ReportStatusIn(BaseModel):
    status: Literal["pending", "verified", "rejected"]
