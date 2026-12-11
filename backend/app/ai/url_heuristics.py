"""Static URL analysis. Nothing here makes a network request to the URL."""
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

import tldextract

from app.ai.signals import Signal

_extract = tldextract.TLDExtract(suffix_list_urls=())  # bundled snapshot, no network

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rebrand.ly", "shorturl.at",
    "tiny.cc", "ow.ly", "rb.gy", "t.ly", "buff.ly", "bl.ink", "s.id",
}
RISKY_TLDS = {
    "zip", "mov", "top", "xyz", "click", "link", "support", "work", "rest", "country", "gq", "tk",
    "ml", "ga", "cf", "icu", "cyou", "buzz", "sbs", "cfd", "monster",
}
SENSITIVE_WORDS = (
    "login", "signin", "sign-in", "verify", "verification", "secure", "account", "update", "wallet",
    "kyc", "confirm", "password", "banking", "payment", "otp", "claim", "reward", "suspend", "unlock",
)
# brand keyword -> registered domains that legitimately belong to it
BRANDS: dict[str, set[str]] = {
    "paypal": {"paypal.com", "paypal.me"},
    "amazon": {"amazon.com", "amazon.in", "amazon.co.uk", "amazon.de", "amazon.ca", "amazon.com.au", "amazonaws.com"},
    "apple": {"apple.com", "icloud.com"},
    "google": {"google.com", "google.co.in", "goo.gl", "googleapis.com", "gstatic.com"},
    "microsoft": {"microsoft.com", "live.com", "office.com", "microsoftonline.com"},
    "netflix": {"netflix.com"},
    "facebook": {"facebook.com", "fb.com"},
    "instagram": {"instagram.com"},
    "whatsapp": {"whatsapp.com", "whatsapp.net"},
    "linkedin": {"linkedin.com"},
    "paytm": {"paytm.com"},
    "phonepe": {"phonepe.com"},
    "flipkart": {"flipkart.com"},
    "irctc": {"irctc.co.in"},
    "incometax": {"incometax.gov.in", "incometaxindia.gov.in"},
    "aadhaar": {"uidai.gov.in"},
    "uidai": {"uidai.gov.in"},
    "hdfcbank": {"hdfcbank.com"},
    "icicibank": {"icicibank.com"},
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "onlinesbi.com"},
    "axisbank": {"axisbank.com"},
    "dhl": {"dhl.com"},
    "fedex": {"fedex.com"},
    "usps": {"usps.com"},
    "binance": {"binance.com"},
    "coinbase": {"coinbase.com"},
    "metamask": {"metamask.io"},
}


class InvalidUrl(ValueError):
    pass


@dataclass
class ParsedUrl:
    original: str
    normalized: str
    scheme: str
    host: str
    registered_domain: str
    subdomain: str
    suffix: str
    port: int | None
    has_userinfo: bool
    is_ip: bool
    path_query: str


def parse_url(raw: str) -> ParsedUrl:
    raw = (raw or "").strip()
    if not raw or len(raw) > 2048:
        raise InvalidUrl("URL is empty or longer than 2048 characters")
    if re.search(r"[\s\x00-\x1f]", raw):
        raise InvalidUrl("URL must not contain spaces or control characters")
    if "://" not in raw:
        if re.match(r"^[a-z][a-z0-9+.-]*:", raw, re.I) and not re.match(r"^[^/]*:\d+(/|$)", raw):
            raise InvalidUrl("Only http and https URLs are supported")
        raw = "http://" + raw
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError as exc:
        raise InvalidUrl("URL could not be parsed") from exc
    if parts.scheme.lower() not in ("http", "https"):
        raise InvalidUrl("Only http and https URLs are supported")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host or "." not in host and not _is_ip(host):
        raise InvalidUrl("URL must contain a valid domain name")
    try:
        host_ascii = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise InvalidUrl("Domain name is not valid") from exc

    is_ip = _is_ip(host_ascii)
    ext = _extract(host_ascii)
    registered = host_ascii if is_ip else (ext.registered_domain or host_ascii)
    normalized = parts._replace(netloc=_netloc(parts, host_ascii, port), fragment="").geturl()
    return ParsedUrl(
        original=raw, normalized=normalized, scheme=parts.scheme.lower(), host=host_ascii,
        registered_domain=registered, subdomain="" if is_ip else ext.subdomain, suffix=ext.suffix,
        port=port, has_userinfo=bool(parts.username or parts.password), is_ip=is_ip,
        path_query=(parts.path or "") + ("?" + parts.query if parts.query else ""),
    )


def _netloc(parts, host: str, port: int | None) -> str:
    userinfo = ""
    if parts.username:
        userinfo = parts.username + (":" + parts.password if parts.password else "") + "@"
    return f"{userinfo}{host}" + (f":{port}" if port else "")


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def analyze_url_static(p: ParsedUrl) -> list[Signal]:
    s: list[Signal] = []
    if p.scheme == "http":
        s.append(Signal("no_https", "Not using HTTPS", 0.15, "The connection is unencrypted."))
    if p.is_ip:
        s.append(Signal("ip_host", "Uses a raw IP address instead of a domain", 0.4,
                        "Legitimate services almost always use domain names."))
    if p.has_userinfo:
        s.append(Signal("userinfo", "Contains '@' credentials section", 0.35,
                        "The text before '@' can disguise the real destination."))
    if any(label.startswith("xn--") for label in p.host.split(".")):
        s.append(Signal("punycode", "Internationalised (punycode) domain", 0.35,
                        "Look-alike characters can imitate well-known brands (homograph attack)."))
    if p.subdomain.count(".") >= 2:
        s.append(Signal("many_subdomains", "Unusually many subdomains", 0.2,
                        f"Subdomain chain '{p.subdomain}' may hide the real domain."))
    if len(p.normalized) > 200:
        s.append(Signal("very_long_url", "Very long URL", 0.2, "Long URLs can hide the real destination."))
    elif len(p.normalized) > 100:
        s.append(Signal("long_url", "Long URL", 0.1, "Long URLs can hide the real destination."))
    if p.suffix.split(".")[-1] in RISKY_TLDS:
        s.append(Signal("risky_tld", f"Top-level domain '.{p.suffix}' is frequently abused", 0.2,
                        "Many legitimate sites exist here too; this is a weak signal."))
    if p.registered_domain in SHORTENERS:
        s.append(Signal("shortener", "Link shortener hides the destination", 0.25,
                        "Expand the link with a trusted preview tool before opening."))
    if p.registered_domain.count("-") >= 2:
        s.append(Signal("hyphens", "Several hyphens in domain", 0.15, "Common in throw-away look-alike domains."))
    if p.port and p.port not in (80, 443):
        s.append(Signal("odd_port", f"Non-standard port {p.port}", 0.2, "Unusual for consumer websites."))
    if unquote(p.path_query).count("%") > 5 or p.path_query.count("%") > 8:
        s.append(Signal("heavy_encoding", "Heavily encoded path", 0.1, "Encoding can obscure what the URL does."))

    if not p.is_ip:
        s.extend(_brand_signals(p))
    words = [w for w in SENSITIVE_WORDS if w in (p.host + p.path_query).lower()]
    if words:
        weight = 0.25 if len(words) >= 2 else 0.15
        s.append(Signal("sensitive_words", "Credential/payment words in URL", weight,
                        f"Contains: {', '.join(words[:4])}. Normal on real sites, but common on phishing pages."))
    return s


def _brand_signals(p: ParsedUrl) -> list[Signal]:
    name_part = (p.subdomain + "." + p.registered_domain.removesuffix("." + p.suffix)).lower() if p.suffix else p.host
    tokens = [t for t in re.split(r"[.\-_]", name_part) if t]
    for brand, legit in BRANDS.items():
        hit = any(t == brand or (len(brand) >= 5 and brand in t) for t in tokens)
        if hit and p.registered_domain not in legit:
            return [Signal("brand_lookalike", f"Mentions '{brand}' but is not an official {brand} domain", 0.55,
                           f"The registered domain is '{p.registered_domain}'. Check the official site "
                           f"yourself instead of using this link.")]
    return []
