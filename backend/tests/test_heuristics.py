import pytest

from app.ai.message_heuristics import analyze_message_text
from app.ai.url_heuristics import InvalidUrl, analyze_url_static, parse_url


def ids(signals):
    return {s.id for s in signals}


def test_otp_request_is_flagged():
    assert "otp_request" in ids(analyze_message_text("Please share your OTP to avoid your account being blocked"))


def test_genuine_bank_warning_is_not_flagged():
    text = "Your OTP is 482913. Do not share your OTP with anyone. Bank staff never ask for it."
    assert "otp_request" not in ids(analyze_message_text(text))


def test_job_fee_scam():
    s = ids(analyze_message_text("Congratulations, you are selected. Pay a refundable registration fee of Rs 2000 to join."))
    assert "job_fee" in s


def test_benign_message_has_no_signals():
    assert analyze_message_text("Hey, are we still meeting for lunch tomorrow at one?") == []


def test_kyc_and_threat():
    s = ids(analyze_message_text("Dear customer your KYC is pending. Your account will be blocked today. Update now."))
    assert {"kyc_scam", "account_threat"} <= s


def test_brand_lookalike_detected():
    s = ids(analyze_url_static(parse_url("http://secure-paypal-login.xyz/verify")))
    assert "brand_lookalike" in s and "no_https" in s


def test_official_domain_not_flagged_as_lookalike():
    assert "brand_lookalike" not in ids(analyze_url_static(parse_url("https://www.paypal.com/signin")))
    assert "brand_lookalike" not in ids(analyze_url_static(parse_url("https://www.amazon.in/orders")))


def test_ip_userinfo_and_shortener():
    assert "ip_host" in ids(analyze_url_static(parse_url("http://192.168.10.5/login")))
    assert "userinfo" in ids(analyze_url_static(parse_url("https://google.com@evil.example/")))
    assert "shortener" in ids(analyze_url_static(parse_url("https://bit.ly/abc123")))


def test_punycode_detected():
    assert "punycode" in ids(analyze_url_static(parse_url("https://аpple.com")))  # Cyrillic 'а'


def test_url_without_scheme_is_accepted():
    assert parse_url("example.com/path").host == "example.com"


@pytest.mark.parametrize("bad", ["", "javascript:alert(1)", "ftp://example.com", "not a url", "http://", "data:text/html,hi"])
def test_invalid_urls_rejected(bad):
    with pytest.raises(InvalidUrl):
        parse_url(bad)
