import io


def _project(client, headers):
    workspace = client.post("/api/v1/workspaces/", json={"name": "Test WS"}, headers=headers)
    assert workspace.status_code == 201
    project = client.post(
        "/api/v1/projects/",
        json={"name": "Test Project", "workspace_id": workspace.json()["id"]},
        headers=headers,
    )
    assert project.status_code == 201
    return project.json()["id"]


def test_upload_dataset_and_profile(client, auth_headers):
    project_id = _project(client, auth_headers)
    csv_content = b"feature,target\n1,yes\n2,no\n3,yes\n3,yes\n"
    response = client.post(
        "/api/v1/datasets/",
        headers=auth_headers,
        data={"project_id": project_id, "dataset_name": "My Dataset", "target_column": "target"},
        files={"file": ("data.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["versions"][0]["profile"]["general_stats"]["rows"] == 4
    assert data["versions"][0]["profile"]["quality_stats"]["duplicates"] == 1


def test_dataset_is_tenant_scoped(client, auth_headers):
    project_id = _project(client, auth_headers)
    other_register = client.post(
        "/api/v1/auth/register",
        json={"username": "other-user", "password": "SecurePassword!123"},
    )
    assert other_register.status_code == 201
    other_login = client.post(
        "/api/v1/auth/token",
        data={"username": "other-user", "password": "SecurePassword!123"},
    )
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    assert client.get(f"/api/v1/datasets/project/{project_id}", headers=other_headers).status_code == 404


def test_upload_rejects_non_csv(client, auth_headers):
    project_id = _project(client, auth_headers)
    response = client.post(
        "/api/v1/datasets/",
        headers=auth_headers,
        data={"project_id": project_id, "dataset_name": "Bad Dataset"},
        files={"file": ("data.txt", io.BytesIO(b"not csv"), "text/plain")},
    )
    assert response.status_code == 415


def test_experiment_completes_and_persists_artifacts(client, auth_headers):
    project_id = _project(client, auth_headers)
    rows = "feature,target\n" + "".join(f"{index},{'yes' if index % 2 else 'no'}\n" for index in range(30))
    upload = client.post(
        "/api/v1/datasets",
        headers=auth_headers,
        data={
            "project_id": project_id,
            "dataset_name": "Trainable Dataset",
            "target_column": "target",
        },
        files={"file": ("trainable.csv", io.BytesIO(rows.encode()), "text/csv")},
    )
    assert upload.status_code == 201, upload.text
    version_id = upload.json()["versions"][0]["id"]
    run = client.post(
        "/api/v1/experiments/run",
        headers=auth_headers,
        json={
            "name": "Smoke experiment",
            "project_id": project_id,
            "dataset_version_id": version_id,
            "target_column": "target",
            "algorithms": ["LogisticRegression", "XGBoost"],
        },
    )
    assert run.status_code == 202, run.text
    experiment = run.json()
    assert experiment["state"] == "COMPLETED"
    artifacts = client.get(f"/api/v1/artifacts/experiment/{experiment['id']}", headers=auth_headers)
    assert artifacts.status_code == 200
    artifact_rows = artifacts.json()
    assert {artifact["type"] for artifact in artifact_rows} == {"model", "metrics"}
    metrics_artifact = next(artifact for artifact in artifact_rows if artifact["type"] == "metrics")
    metrics = client.get(f"/api/v1/artifacts/{metrics_artifact['id']}/download", headers=auth_headers)
    assert metrics.status_code == 200
    assert metrics.json()["target_classes"] == ["no", "yes"]
