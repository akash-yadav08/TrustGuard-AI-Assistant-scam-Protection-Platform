from conftest import PASSWORD, make_user


def test_register_login_me(client):
    headers = make_user(client, "a@example.com")
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200 and r.json()["email"] == "a@example.com"
    assert "hashed_password" not in r.json()


def test_duplicate_email_conflict(client):
    make_user(client, "a@example.com")
    r = client.post("/api/auth/register", json={"email": "A@example.com", "password": PASSWORD})
    assert r.status_code == 409


def test_weak_password_rejected(client):
    r = client.post("/api/auth/register", json={"email": "b@example.com", "password": "alllowercase1"})
    assert r.status_code == 422


def test_wrong_password_and_unknown_user_same_error(client):
    make_user(client, "a@example.com")
    r1 = client.post("/api/auth/login", json={"email": "a@example.com", "password": "Wrong-password1"})
    r2 = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong-password1"})
    assert r1.status_code == r2.status_code == 401 and r1.json() == r2.json()


def test_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_refresh_rotation_and_logout(client):
    make_user(client, "a@example.com")
    tokens = client.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD}).json()
    r = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    # old refresh token is single-use
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    new = r.json()
    assert client.post("/api/auth/logout", json={"refresh_token": new["refresh_token"]}).status_code == 204
    assert client.post("/api/auth/refresh", json={"refresh_token": new["refresh_token"]}).status_code == 401


def test_access_token_cannot_be_used_as_refresh(client):
    make_user(client, "a@example.com")
    tokens = client.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD}).json()
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401


def test_password_reset_flow(client, monkeypatch):
    from app.services import notification
    sent = {}
    monkeypatch.setattr(notification, "send_password_reset", lambda email, token: sent.update(email=email, token=token))
    make_user(client, "a@example.com")

    # unknown email returns the same response and sends nothing
    r = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert r.status_code == 202 and not sent

    assert client.post("/api/auth/forgot-password", json={"email": "a@example.com"}).status_code == 202
    new_pw = "BrandNewPassw0rd"
    assert client.post("/api/auth/reset-password", json={"token": sent["token"], "new_password": new_pw}).status_code == 204
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": new_pw}).status_code == 200
    # token is single-use
    assert client.post("/api/auth/reset-password", json={"token": sent["token"], "new_password": "AnotherPassw0rd"}).status_code == 400
