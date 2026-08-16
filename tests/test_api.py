def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_login_and_workspace(client):
    password = "SecurePassword!123"
    register = client.post(
        "/api/v1/auth/register",
        json={"username": "api-user", "password": password},
    )
    assert register.status_code == 201

    login = client.post(
        "/api/v1/auth/token",
        data={"username": "api-user", "password": password},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    defaults = client.get("/api/v1/workspaces", headers=headers)
    assert defaults.status_code == 200
    assert defaults.json()[0]["name"] == "My Workspace"

    models = client.get("/api/v1/models", headers=headers)
    assert models.status_code == 200
    assert len(models.json()) == 12
    assert len({model["name"] for model in models.json()}) == 12

    workspace = client.post("/api/v1/workspaces/", json={"name": "My Workspace"}, headers=headers)
    assert workspace.status_code == 201
    project = client.post(
        "/api/v1/projects/",
        json={"name": "My Project", "workspace_id": workspace.json()["id"]},
        headers=headers,
    )
    assert project.status_code == 201


def test_security_headers(client):
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
