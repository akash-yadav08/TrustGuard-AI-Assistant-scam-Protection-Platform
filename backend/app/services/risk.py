"""Risk scoring engine.

Combines Signals into an *illustrative* 0-100 score using a noisy-OR:
    score = 1 - prod(1 - weight_i)
so independent weak signals add up but never exceed 100%. Two evidence classes are kept
strictly apart:

* heuristic  - pattern rules; capped at 90 because they are predictions, not facts
* threat_intel - a confirmed match in a reputation database; scores >= 98

A score with no signals does NOT mean "safe", and the result says so.
"""
from math import prod

from app.ai.signals import Signal

HEURISTIC_CAP = 90
CONFIRMED_SCORE = 98

DISCLAIMER = (
    "This is an illustrative risk estimate, not a verdict. Always verify through official "
    "channels you look up yourself."
)


def category_for(score: int) -> str:
    if score < 25:
        return "low"
    if score < 50:
        return "medium"
    if score < 75:
        return "high"
    return "critical"


def _dedupe(signals: list[Signal]) -> list[Signal]:
    best: dict[tuple[str, str], Signal] = {}
    for s in signals:
        key = (s.id, s.label)
        if key not in best or s.weight > best[key].weight:
            best[key] = s
    return sorted(best.values(), key=lambda x: x.weight, reverse=True)


def build_result(kind: str, signals: list[Signal], intel: list[dict]) -> dict:
    signals = _dedupe(signals)
    confirmed = [i for i in intel if i["status"] == "match"]
    heuristic = [s for s in signals if s.source == "heuristic"]

    h_score = round((1 - prod(1 - s.weight for s in heuristic)) * 100) if heuristic else 0
    score = min(h_score, HEURISTIC_CAP)
    basis = "heuristic"
    if confirmed:
        score = max(score, CONFIRMED_SCORE)
        basis = "confirmed_threat_intel"
        signals.insert(0, Signal(
            "threat_intel_match", "Listed by a threat-intelligence provider", 1.0,
            "; ".join(f"{i['provider']}: {i['detail']}" for i in confirmed), source="threat_intel"))

    category = category_for(score)
    checked = [i for i in intel if i["status"] in ("clean", "match")]
    confidence, note = _confidence(basis, len(heuristic), bool(checked), kind)

    return {
        "kind": kind,
        "risk_score": score,
        "risk_category": category,
        "verdict_basis": basis,
        "confidence": confidence,
        "confidence_label": "high" if confidence >= 0.7 else "medium" if confidence >= 0.5 else "low",
        "uncertainty_note": note,
        "signals": [s.to_dict() for s in signals],
        "threat_intel": intel,
        "recommendations": recommendations(category, signals, kind),
        "disclaimer": DISCLAIMER,
    }


def _confidence(basis: str, n_signals: int, intel_checked: bool, kind: str) -> tuple[float, str]:
    if basis == "confirmed_threat_intel":
        return 0.98, "A threat-intelligence provider lists this indicator. It is a known-bad match, not a guess."
    if n_signals == 0:
        c = 0.45 + (0.1 if intel_checked else 0)
        return c, ("No warning signs were detected, but that does not prove it is safe. "
                   + ("No reputation database was able to check this link. " if kind == "url" and not intel_checked else ""))
    c = min(0.35 + 0.08 * n_signals + (0.1 if intel_checked else 0), 0.85)
    return round(c, 2), ("Based on heuristic pattern matching, which can produce false positives and false negatives. "
                         "No reputation database confirmed this.")


_BY_SIGNAL = {
    "otp_request": "Never share OTPs, PINs or CVV with anyone, including people claiming to be from your bank.",
    "credentials_request": "Do not enter passwords or card details from a link in a message. Open the official app or site yourself.",
    "job_fee": "Do not pay any fee to get a job or internship. Verify the company on its official website and LinkedIn page.",
    "job_too_good": "Check the employer independently; high pay for simple tasks is a common scam pattern.",
    "payment_request": "Do not send gift cards, crypto or UPI payments to someone you cannot verify. Declining a 'collect request' is safe.",
    "remote_access": "Do not install AnyDesk, TeamViewer or similar apps at the request of a caller or message.",
    "authority_threat": "Police and tax agencies do not demand payment over chat or calls. Hang up and contact them using official numbers.",
    "kyc_scam": "Banks do not update KYC through links in SMS or WhatsApp. Visit the branch or use the official app.",
    "brand_lookalike": "Do not use this link. Type the organisation's real address yourself or use its official app.",
    "ip_host": "Do not enter any information on a site addressed by a raw IP number.",
    "punycode": "The domain uses look-alike characters. Do not trust it for sign-in or payments.",
    "shortener": "Expand the shortened link with a trusted preview tool before opening it.",
    "secrecy": "Talk to a trusted family member or your bank before acting on a message that asks for secrecy.",
}


def recommendations(category: str, signals: list[Signal], kind: str) -> list[str]:
    recs: list[str] = []
    for s in signals:
        text = _BY_SIGNAL.get(s.id)
        if text and text not in recs:
            recs.append(text)
    if category in ("high", "critical"):
        recs.insert(0, "Do not click links, reply, or send money or codes. Block the sender.")
        recs.append("If you already shared details or paid, contact your bank immediately and report at cybercrime.gov.in "
                    "(India) or your country's cybercrime reporting service.")
    elif category == "medium":
        recs.insert(0, "Be cautious: verify the sender through an official channel before acting.")
    else:
        recs.append("No strong warning signs were found, but stay alert. If anything feels off, verify it independently.")
    if kind == "url":
        recs.append("Use bookmarks or type the address yourself when signing in to banking or shopping accounts.")
    return recs[:7]


def rule_based_explanation(result: dict) -> str:
    sigs = [s for s in result["signals"] if s["weight"] >= 0.15][:3]
    cat = result["risk_category"].capitalize()
    if result["verdict_basis"] == "confirmed_threat_intel":
        return (f"A threat-intelligence provider lists this item, so it is treated as a known threat "
                f"({cat} risk). Do not interact with it.")
    if not sigs:
        return ("No strong warning signs were detected by our checks. That is not a guarantee of safety, "
                "so verify anything involving money or personal data through an official channel.")
    names = "; ".join(s["label"].lower() for s in sigs)
    return (f"{cat} risk based on heuristic checks. Main warning signs: {names}. "
            "These are patterns commonly seen in scams, not proof that this particular item is fraudulent.")
