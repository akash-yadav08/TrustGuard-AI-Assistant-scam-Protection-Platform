import re

from app.ai.explainer import llm_explain
from app.ai.message_heuristics import analyze_message_text
from app.ai.signals import Signal
from app.ai.url_heuristics import InvalidUrl, analyze_url_static, parse_url
from app.services import risk, threat_intel

_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"'`]+", re.I)
MAX_URLS = 5
LINK_FACTOR = 0.8


def extract_urls(text: str) -> list[str]:
    seen: list[str] = []
    for m in _URL_RE.finditer(text):
        url = m.group(0).rstrip(".,;:!?)]}")
        if url not in seen:
            seen.append(url)
    return seen[:MAX_URLS]


def analyze_message(text: str, *, extra_urls: list[str] | None = None, kind: str = "message") -> dict:
    """Analyse free text. Links found in the text (and any QR-code URLs) are analysed
    statically and checked against threat intelligence; they never get visited."""
    signals: list[Signal] = analyze_message_text(text)
    intel: list[dict] = []
    link_reports: list[dict] = []

    urls = extract_urls(text)
    for u in extra_urls or []:
        if u not in urls:
            urls.append(u)

    for raw in urls[: MAX_URLS + 3]:
        try:
            parsed = parse_url(raw)
        except InvalidUrl:
            continue
        url_signals = analyze_url_static(parsed)
        url_intel = threat_intel.check_url(parsed.normalized)
        signals.extend(s.scaled(LINK_FACTOR, "Link: ") for s in url_signals)
        intel.extend(url_intel)
        link_reports.append({
            "url": parsed.normalized,
            "registered_domain": parsed.registered_domain,
            "signal_count": len(url_signals),
            "threat_intel": url_intel,
        })

    result = risk.build_result(kind, signals, intel)
    result["links"] = link_reports
    result["explanation"] = risk.rule_based_explanation(result)
    result["ai_explanation"] = llm_explain(result["signals"], result["risk_score"], result["risk_category"], text)
    return result
