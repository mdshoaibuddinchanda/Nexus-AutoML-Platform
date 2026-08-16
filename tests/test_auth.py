def test_register_requires_long_password(client):
    response = client.post("/api/v1/auth/register", json={"username": "short-user", "password": "short"})
    assert response.status_code == 422


def test_register_duplicate_user(client):
    payload = {"username": "duplicate-user", "password": "SecurePassword!123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"] == "Username already registered"


def test_login_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={"username": "login-user", "password": "SecurePassword!123"},
    )
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "login-user", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_browser_cookie_session_and_logout(client):
    password = "SecurePassword!123"
    client.post(
        "/api/v1/auth/register",
        json={"username": "cookie-user", "password": password},
    )
    login = client.post(
        "/api/v1/auth/session",
        data={"username": "cookie-user", "password": password},
    )
    assert login.status_code == 200
    assert "nexus_access_token" in login.cookies
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_browser_session_can_be_refreshed_without_exposing_token(client):
    password = "SecurePassword!123"
    client.post("/api/v1/auth/register", json={"username": "refresh-user", "password": password})
    login = client.post("/api/v1/auth/session", data={"username": "refresh-user", "password": password})
    assert login.status_code == 200
    refreshed = client.post("/api/v1/auth/session/refresh")
    assert refreshed.status_code == 200
    assert "access_token" not in refreshed.json()
    assert client.get("/api/v1/auth/me").status_code == 200
