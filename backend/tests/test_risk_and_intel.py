from app.ai.signals import Signal
from app.services import risk, threat_intel


def test_no_signals_is_low_but_not_claimed_safe():
    r = risk.build_result("message", [], [])
    assert r["risk_score"] == 0 and r["risk_category"] == "low"
    assert r["confidence"] < 0.5
    assert "does not prove" in r["uncertainty_note"]


def test_heuristic_score_is_capped_and_labelled_as_heuristic():
    many = [Signal(f"s{i}", f"s{i}", 0.9) for i in range(6)]
    r = risk.build_result("message", many, [])
    assert r["risk_score"] == risk.HEURISTIC_CAP
    assert r["verdict_basis"] == "heuristic"


def test_confirmed_intel_match_is_distinguished():
    intel = [{"provider": "X", "status": "match", "detail": "phishing"}]
    r = risk.build_result("url", [], intel)
    assert r["risk_score"] >= 98 and r["risk_category"] == "critical"
    assert r["verdict_basis"] == "confirmed_threat_intel"
    assert r["signals"][0]["source"] == "threat_intel"


def test_categories():
    assert [risk.category_for(x) for x in (0, 24, 25, 49, 50, 74, 75, 100)] == [
        "low", "low", "medium", "medium", "high", "high", "critical", "critical"]


def test_safe_browsing_reports_not_configured_without_key():
    (res,) = threat_intel.check_url("https://example.com")
    assert res["status"] == "not_configured"


class _FakeResp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


def _fake_client(data):
    class C:
        def __init__(self, *a, **k): ...
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def post(self, *a, **k): return _FakeResp(data)
    return C


def test_safe_browsing_match_and_clean(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "safe_browsing_api_key", "dummy-key")
    monkeypatch.setattr(threat_intel.httpx, "Client", _fake_client({"matches": [{"threatType": "SOCIAL_ENGINEERING"}]}))
    (res,) = threat_intel.check_url("https://match.example/a")
    assert res["status"] == "match" and "phishing" in res["detail"]

    monkeypatch.setattr(threat_intel.httpx, "Client", _fake_client({}))
    (res,) = threat_intel.check_url("https://clean.example/b")
    assert res["status"] == "clean"
