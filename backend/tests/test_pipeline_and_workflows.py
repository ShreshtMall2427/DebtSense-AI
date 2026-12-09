"""End-to-end integration tests: AI pipeline, approvals, tasks, versioned uploads, and exports."""

from fastapi.testclient import TestClient

from tests.conftest import login_as


def test_full_enterprise_workflow(client: TestClient):
    mgr_data = login_as(client, "manager@techdebt.example.com", "Manager@12345")
    jnr_data = login_as(client, "junior@techdebt.example.com", "Junior@12345")
    mgr_hdr = {"Authorization": f"Bearer {mgr_data['access_token']}"}
    jnr_hdr = {"Authorization": f"Bearer {jnr_data['access_token']}"}
    junior_id = jnr_data["user"]["id"]

    # 1. Manager creates project & assigns junior developer
    proj = client.post(
        "/api/v1/projects",
        headers=mgr_hdr,
        json={
            "name": "Pipeline Integration Service",
            "repository_name": "pipeline-service",
            "description": "Analyzes Python debt",
            "programming_language": "Python",
        },
    ).json()
    pid = proj["id"]

    assign_resp = client.post(
        f"/api/v1/projects/{pid}/members", headers=mgr_hdr, json={"user_id": junior_id}
    )
    assert assign_resp.status_code == 201

    # 2. Connect repository with private token (never returned in response)
    repo_resp = client.post(
        f"/api/v1/projects/{pid}/repositories",
        headers=mgr_hdr,
        json={
            "provider": "github",
            "repo_url": "https://github.com/acme/pipeline-service",
            "default_branch": "main",
            "is_private": True,
            "access_token": "ghp_super_secret_token_12345",
        },
    )
    assert repo_resp.status_code == 201
    assert "access_token" not in repo_resp.json()
    assert "encrypted_token" not in repo_resp.json()

    # 3. Trigger real 6-phase Python AI pipeline
    analysis_resp = client.post(
        f"/api/v1/projects/{pid}/analyze",
        headers=mgr_hdr,
        json={"branch": "main"},
    )
    assert analysis_resp.status_code == 201
    run_id = analysis_resp.json()["id"]
    assert analysis_resp.json()["status"] == "completed"
    assert analysis_resp.json()["total_functions"] > 0

    results = client.get(f"/api/v1/analysis/{run_id}/results", headers=jnr_hdr)
    assert results.status_code == 200
    assert len(results.json()["agent_executions"]) == 3

    # 4. Manager reviews & approves AI recommendation; Junior CANNOT approve
    recs = client.get("/api/v1/recommendations", headers=jnr_hdr).json()
    assert len(recs) > 0
    rec_id = recs[0]["id"]

    assert (
        client.post(
            f"/api/v1/recommendations/{rec_id}/approve",
            headers=jnr_hdr,
            json={"comments": "Trying to self-approve"},
        ).status_code
        == 403
    )

    approve_resp = client.post(
        f"/api/v1/recommendations/{rec_id}/approve",
        headers=mgr_hdr,
        json={"comments": "Verified complexity reduction plan."},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["approval_status"] == "approved"

    # 5. Manager assigns task; Junior updates progress (but cannot mark Completed)
    task_resp = client.post(
        "/api/v1/tasks",
        headers=mgr_hdr,
        json={
            "project_id": pid,
            "title": "Refactor high-complexity function",
            "priority": "HIGH",
            "assigned_developer_id": junior_id,
            "recommendation_id": rec_id,
        },
    )
    assert task_resp.status_code == 201
    task_id = task_resp.json()["id"]

    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}/status",
            headers=jnr_hdr,
            json={"status": "Completed"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}/status",
            headers=jnr_hdr,
            json={"status": "In Progress", "progress_notes": "Added unit tests"},
        ).status_code
        == 200
    )

    # 6. Append-only versioned uploads + malware/extension blocking
    up1 = client.post(
        f"/api/v1/projects/{pid}/submissions",
        headers=jnr_hdr,
        data={"category": "refactoring_proposal", "title": "Auth Refactor Notes", "description": "v1"},
        files={"file": ("notes.md", b"# Refactoring plan v1", "text/markdown")},
    )
    assert up1.status_code == 201
    assert up1.json()["version_number"] == 1

    up2 = client.post(
        f"/api/v1/projects/{pid}/submissions",
        headers=jnr_hdr,
        data={"category": "refactoring_proposal", "title": "Auth Refactor Notes", "description": "v2"},
        files={"file": ("notes.md", b"# Refactoring plan v2", "text/markdown")},
    )
    assert up2.status_code == 201
    assert up2.json()["version_number"] == 2

    bad_upload = client.post(
        f"/api/v1/projects/{pid}/submissions",
        headers=jnr_hdr,
        data={"category": "evidence", "title": "Bad Binary"},
        files={"file": ("payload.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    # 7. Manager exports PDF and Excel reports
    pdf_resp = client.get("/api/v1/analytics/export?format=pdf", headers=mgr_hdr)
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")

    xlsx_resp = client.get("/api/v1/analytics/export?format=xlsx", headers=mgr_hdr)
    assert xlsx_resp.status_code == 200
    assert xlsx_resp.content[:2] == b"PK"
