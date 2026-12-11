import io
import shutil

import pytest
from conftest import make_user

SCAM = "URGENT: Your KYC is pending and your account will be blocked today. Share your OTP now to verify."


def test_message_analysis_and_history(client, auth):
    r = client.post("/api/analyze/message", json={"text": SCAM}, headers=auth)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["risk_category"] in ("high", "critical")
    assert body["verdict_basis"] == "heuristic"
    assert body["signals"] and body["recommendations"] and body["disclaimer"]
    assert body["ai_explanation"] is None  # no LLM key configured: nothing is faked

    h = client.get("/api/analyze/history", headers=auth).json()
    assert h["total"] == 1 and h["items"][0]["kind"] == "message"
    assert SCAM[:20] in h["items"][0]["input_preview"]

    detail = client.get(f"/api/analyze/{body['id']}", headers=auth)
    assert detail.status_code == 200 and detail.json()["id"] == body["id"]


def test_message_with_link_adds_link_signals(client, auth):
    r = client.post("/api/analyze/message", json={"text": "Update your card: http://hdfcbank-secure-login.top/verify"},
                    headers=auth).json()
    assert r["links"] and any(s["label"].startswith("Link:") for s in r["signals"])
    assert r["threat_intel"][0]["status"] == "not_configured"


def test_url_analysis(client, auth):
    r = client.post("/api/analyze/url", json={"url": "http://secure-paypal-login.xyz/verify"}, headers=auth)
    assert r.status_code == 201
    body = r.json()
    assert body["url"]["registered_domain"] == "secure-paypal-login.xyz"
    assert body["risk_category"] in ("high", "critical")
    assert body["confidence"] < 0.9  # heuristic-only is never presented as certain

    uh = client.get("/api/analyze/url/history", headers=auth).json()
    assert uh["total"] == 1
    assert client.get("/api/analyze/history", headers=auth).json()["total"] == 0


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "ftp://x.com", "not a url"])
def test_invalid_url_422(client, auth, bad):
    assert client.post("/api/analyze/url", json={"url": bad}, headers=auth).status_code == 422


def test_history_pagination(client, auth):
    for _ in range(3):
        client.post("/api/analyze/message", json={"text": "hello there, lunch tomorrow?"}, headers=auth)
    p1 = client.get("/api/analyze/history?page=1&page_size=2", headers=auth).json()
    p2 = client.get("/api/analyze/history?page=2&page_size=2", headers=auth).json()
    assert p1["total"] == 3 and len(p1["items"]) == 2 and len(p2["items"]) == 1
    assert client.get("/api/analyze/history?page_size=1000", headers=auth).status_code == 422


def test_users_cannot_read_each_others_analyses(client, auth):
    aid = client.post("/api/analyze/message", json={"text": SCAM}, headers=auth).json()["id"]
    other = make_user(client, "other@example.com")
    assert client.get(f"/api/analyze/{aid}", headers=other).status_code == 404
    assert client.get("/api/analyze/history", headers=other).json()["total"] == 0


def test_dashboard_stats(client, auth):
    client.post("/api/analyze/message", json={"text": SCAM}, headers=auth)
    client.post("/api/analyze/url", json={"url": "https://www.paypal.com/signin"}, headers=auth)
    s = client.get("/api/dashboard/stats", headers=auth).json()
    assert s["total_analyses"] == 2
    assert sum(s["by_category"].values()) == 2
    assert s["high_risk_detections"] >= 1
    assert len(s["recent_urls"]) == 1 and len(s["recent_messages"]) == 1 and s["recommendations"]


def test_screenshot_rejects_non_images(client, auth):
    r = client.post("/api/analyze/screenshot", headers=auth,
                    files={"file": ("x.png", io.BytesIO(b"<html>not an image</html>"), "image/png")})
    assert r.status_code == 415


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
def test_screenshot_ocr_pipeline(client, auth):
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1400, 220), "white")
    ImageDraw.Draw(img).text((20, 60), "URGENT share your OTP now or account blocked", fill="black",
                             font=ImageFont.load_default(size=48))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    r = client.post("/api/analyze/screenshot", headers=auth,
                    files={"file": ("shot.png", io.BytesIO(buf.getvalue()), "image/png")})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["kind"] == "screenshot" and "otp" in body["extracted_text"].lower()
    assert body["risk_category"] in ("medium", "high", "critical")
