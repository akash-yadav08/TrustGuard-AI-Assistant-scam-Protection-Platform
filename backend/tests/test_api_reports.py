from conftest import make_user
from sqlalchemy import select


def test_create_and_duplicate_detection(client, auth):
    r = client.post("/api/reports", json={"target_type": "phone", "target_value": "+91 98765-43210",
                                          "description": "Fake KYC call"}, headers=auth)
    assert r.status_code == 201
    body = r.json()
    assert body["duplicate"] is False and body["report_count"] == 1
    assert "98765" not in body["target"]  # phone masked

    # same user, differently formatted: no inflation
    r = client.post("/api/reports", json={"target_type": "phone", "target_value": "+919876543210"}, headers=auth)
    assert r.status_code == 200 and r.json()["duplicate"] is True and r.json()["report_count"] == 1

    # different user corroborates
    other = make_user(client, "o@example.com")
    r = client.post("/api/reports", json={"target_type": "phone", "target_value": "+919876543210"}, headers=other)
    assert r.status_code == 200 and r.json()["report_count"] == 2


def test_url_reports_normalise(client, auth):
    a = client.post("/api/reports", json={"target_type": "url", "target_value": "https://Evil.example/login/"}, headers=auth)
    b = client.post("/api/reports", json={"target_type": "url", "target_value": "http://evil.example/login"}, headers=auth)
    assert a.status_code == 201 and b.json()["duplicate"] is True


def test_validation(client, auth):
    assert client.post("/api/reports", json={"target_type": "phone", "target_value": "12"}, headers=auth).status_code == 422
    assert client.post("/api/reports", json={"target_type": "email", "target_value": "nope"}, headers=auth).status_code == 422
    assert client.post("/api/reports", json={"target_type": "bogus", "target_value": "abc"}, headers=auth).status_code == 422


def test_list_hides_rejected_and_masks_email(client, auth):
    client.post("/api/reports", json={"target_type": "email", "target_value": "scammer@bad.example"}, headers=auth)
    data = client.get("/api/reports", headers=auth).json()
    assert data["total"] == 1 and data["items"][0]["target"] == "s***@bad.example"


def test_moderation_requires_role(client, auth):
    rid = client.post("/api/reports", json={"target_type": "social", "target_value": "@fake_hr"}, headers=auth).json()["id"]
    assert client.patch(f"/api/reports/{rid}/status", json={"status": "verified"}, headers=auth).status_code == 403

    from app.database import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == "user@example.com"))
        u.role = "moderator"
        db.commit()
    assert client.patch(f"/api/reports/{rid}/status", json={"status": "verified"}, headers=auth).json()["status"] == "verified"
    client.patch(f"/api/reports/{rid}/status", json={"status": "rejected"}, headers=auth)
    assert client.get("/api/reports", headers=auth).json()["total"] == 0  # rejected reports are hidden
