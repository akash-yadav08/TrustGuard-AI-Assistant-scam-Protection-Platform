"""Threat-intelligence lookups.

Currently integrated: Google Safe Browsing v4 (Lookup API), enabled when
SAFE_BROWSING_API_KEY is set. Without a key the result is explicitly reported as
"not_configured" so the UI never implies a database was consulted.

The URL itself is only *sent to the provider*; TrustGuard never fetches it.
"""
import hashlib
import logging

import httpx

from app.config import get_settings
from app.utils.cache import get_cache

log = logging.getLogger(__name__)
CACHE_TTL = 3600

_THREAT_LABELS = {
    "MALWARE": "malware",
    "SOCIAL_ENGINEERING": "phishing / social engineering",
    "UNWANTED_SOFTWARE": "unwanted software",
    "POTENTIALLY_HARMFUL_APPLICATION": "potentially harmful application",
}


def check_url(url: str) -> list[dict]:
    return [_safe_browsing(url)]


def _safe_browsing(url: str) -> dict:
    provider = "Google Safe Browsing"
    key = get_settings().safe_browsing_api_key
    if not key:
        return {"provider": provider, "status": "not_configured",
                "detail": "No API key configured; this database was not checked."}

    cache = get_cache()
    ck = "ti:sb:" + hashlib.sha256(url.encode()).hexdigest()
    cached = cache.get(ck)
    if cached:
        return cached

    body = {
        "client": {"clientId": "trustguard", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": list(_THREAT_LABELS),
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        with httpx.Client(timeout=5) as client:
            resp = client.post("https://safebrowsing.googleapis.com/v4/threatMatches:find",
                               params={"key": key}, json=body)
        resp.raise_for_status()
        matches = resp.json().get("matches", [])
    except (httpx.HTTPError, ValueError) as exc:
        log.warning("Safe Browsing lookup failed: %s", type(exc).__name__)
        return {"provider": provider, "status": "error", "detail": "The lookup failed; this database was not checked."}

    if matches:
        kinds = sorted({_THREAT_LABELS.get(m.get("threatType"), "unsafe") for m in matches})
        result = {"provider": provider, "status": "match", "detail": "Flagged as " + ", ".join(kinds)}
    else:
        result = {"provider": provider, "status": "clean",
                  "detail": "Not currently listed. This does not guarantee the URL is safe."}
    cache.set(ck, result, CACHE_TTL)
    return result
