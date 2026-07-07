def test_register_user(client):
    response = client.post(
        "/api/v1/auth/register", json={"username": "testuser", "password": "securepassword"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
    assert "id" in data


def test_register_duplicate_user(client):
    client.post("/api/v1/auth/register", json={"username": "testuser", "password": "securepassword"})
    response = client.post(
        "/api/v1/auth/register", json={"username": "testuser", "password": "securepassword"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Username already registered"


def test_login_success(client):
    client.post("/api/v1/auth/register", json={"username": "loginuser", "password": "mypassword"})
    response = client.post("/api/v1/auth/token", data={"username": "loginuser", "password": "mypassword"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post("/api/v1/auth/register", json={"username": "loginuser", "password": "mypassword"})
    response = client.post(
        "/api/v1/auth/token", data={"username": "loginuser", "password": "wrongpassword"}
    )
    assert response.status_code == 401
