from app.ai.explainer import llm_explain
from app.ai.url_heuristics import InvalidUrl, analyze_url_static, parse_url
from app.services import risk, threat_intel

__all__ = ["InvalidUrl", "analyze_url"]


def analyze_url(raw: str, *, with_llm: bool = True) -> dict:
    parsed = parse_url(raw)  # raises InvalidUrl
    signals = analyze_url_static(parsed)
    intel = threat_intel.check_url(parsed.normalized)
    result = risk.build_result("url", signals, intel)
    result["url"] = {
        "normalized": parsed.normalized,
        "scheme": parsed.scheme,
        "host": parsed.host,
        "registered_domain": parsed.registered_domain,
    }
    result["explanation"] = risk.rule_based_explanation(result)
    if with_llm:
        result["ai_explanation"] = llm_explain(result["signals"], result["risk_score"], result["risk_category"])
    return result
