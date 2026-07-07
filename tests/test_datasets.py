import io

import pytest


@pytest.fixture
def auth_token(client):
    client.post("/api/v1/auth/register", json={"username": "datauser", "password": "password123"})
    response = client.post("/api/v1/auth/token", data={"username": "datauser", "password": "password123"})
    return response.json()["access_token"]


@pytest.fixture
def project_id(client, auth_token):
    headers = {"Authorization": f"Bearer {auth_token}"}
    ws_res = client.post("/api/v1/workspaces/", json={"name": "Test WS"}, headers=headers)
    ws_id = ws_res.json()["id"]
    proj_res = client.post(
        "/api/v1/projects/", json={"name": "Test Proj", "workspace_id": ws_id}, headers=headers
    )
    return proj_res.json()["id"]


def test_upload_dataset(client, auth_token, project_id):
    headers = {"Authorization": f"Bearer {auth_token}"}

    # Create a dummy CSV file in memory
    csv_content = b"col1,col2,target\n1,a,yes\n2,b,no\n3,c,yes\n3,c,yes\n"  # One duplicate row
    file = io.BytesIO(csv_content)
    file.name = "test_data.csv"

    response = client.post(
        "/api/v1/datasets/",
        headers=headers,
        data={
            "project_id": project_id,
            "dataset_name": "My First Dataset",
            "target_column": "target",
        },
        files={"file": ("test_data.csv", file, "text/csv")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My First Dataset"
    assert data["project_id"] == project_id
    assert len(data["versions"]) == 1

    version = data["versions"][0]
    assert version["original_name"] == "test_data.csv"

    profile = version["profile"]
    assert profile["general_stats"]["rows"] == 4
    assert profile["general_stats"]["columns"] == 3
    assert profile["quality_stats"]["duplicates"] == 1
    assert "yes" in profile["target_stats"]["class_balance"]


def test_get_datasets(client, auth_token, project_id):
    headers = {"Authorization": f"Bearer {auth_token}"}

    csv_content = b"x,y\n1.5,1\n2.5,0"
    file = io.BytesIO(csv_content)
    client.post(
        "/api/v1/datasets/",
        headers=headers,
        data={"project_id": project_id, "dataset_name": "Data 2"},
        files={"file": ("data.csv", file, "text/csv")},
    )

    response = client.get(f"/api/v1/datasets/project/{project_id}", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1
