def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_and_login(client):
    # Register
    reg_response = client.post(
        "/api/v1/auth/register", json={"username": "apiuser", "password": "apipassword"}
    )
    assert reg_response.status_code == 201
    assert reg_response.json()["username"] == "apiuser"

    # Login
    login_response = client.post(
        "/api/v1/auth/token", data={"username": "apiuser", "password": "apipassword"}
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()

    return login_response.json()["access_token"]


def test_create_workspace(client):
    client.post(
        "/api/v1/auth/register", json={"username": "apiuser2", "password": "apipassword2"}
    )
    login_response = client.post(
        "/api/v1/auth/token", data={"username": "apiuser2", "password": "apipassword2"}
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post("/api/v1/workspaces/", json={"name": "My Workspace"}, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "My Workspace"

    # Create Project inside workspace
    workspace_id = resp.json()["id"]
    proj_resp = client.post(
        "/api/v1/projects/",
        json={"name": "My Project", "workspace_id": workspace_id},
        headers=headers,
    )
    assert proj_resp.status_code == 201
    assert proj_resp.json()["name"] == "My Project"
