"""Security & RBAC test matrix proving Junior/Senior Developers have READ + UPLOAD only."""

from fastapi.testclient import TestClient

from tests.conftest import login_as


def test_login_refresh_and_logout_revocation(client: TestClient):
    tokens = login_as(client, "manager@techdebt.example.com", "Manager@12345")
    access = tokens["access_token"]
    refresh = tokens["refresh_token"]

    # Refresh rotates tokens
    ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref_resp.status_code == 200
    new_access = ref_resp.json()["access_token"]

    # Old refresh token cannot be reused
    reuse_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reuse_resp.status_code == 401

    # Logout revokes access token
    out_resp = client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {new_access}"}
    )
    assert out_resp.status_code == 200

    me_after_logout = client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {new_access}"}
    )
    assert me_after_logout.status_code == 401

    # Original access token still works until its own logout
    assert (
        client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access}"}).status_code
        == 200
    )


def test_rbac_matrix_junior_and_senior_restrictions(client: TestClient):
    mgr_tok = login_as(client, "manager@techdebt.example.com", "Manager@12345")["access_token"]
    snr_tok = login_as(client, "senior@techdebt.example.com", "Senior@12345")["access_token"]
    jnr_tok = login_as(client, "junior@techdebt.example.com", "Junior@12345")["access_token"]

    mgr_hdr = {"Authorization": f"Bearer {mgr_tok}"}
    snr_hdr = {"Authorization": f"Bearer {snr_tok}"}
    jnr_hdr = {"Authorization": f"Bearer {jnr_tok}"}

    # Manager creates a project
    proj_resp = client.post(
        "/api/v1/projects",
        headers=mgr_hdr,
        json={
            "name": "Core Payment Engine",
            "repository_name": "core-payment-engine",
            "description": "Enterprise billing core",
            "programming_language": "Python",
        },
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    # Neither Junior nor Senior can create, update, or delete projects
    for hdr in (jnr_hdr, snr_hdr):
        assert (
            client.post(
                "/api/v1/projects",
                headers=hdr,
                json={"name": "Rogue", "repository_name": "rogue"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/projects/{project_id}",
                headers=hdr,
                json={"name": "Hacked"},
            ).status_code
            == 403
        )
        assert client.delete(f"/api/v1/projects/{project_id}", headers=hdr).status_code == 403

        # Cannot access unassigned project (IDOR protection)
        assert client.get(f"/api/v1/projects/{project_id}", headers=hdr).status_code == 403

        # Cannot access manager-only analytics, exports, users, or audit logs
        assert client.get("/api/v1/analytics/organization", headers=hdr).status_code == 403
        assert client.get("/api/v1/analytics/export?format=pdf", headers=hdr).status_code == 403
        assert client.get("/api/v1/users", headers=hdr).status_code == 403
        assert client.get("/api/v1/audit-logs", headers=hdr).status_code == 403
        assert (
            client.post(
                "/api/v1/auth/invitations",
                headers=hdr,
                json={
                    "email": "attacker@techdebt.example.com",
                    "full_name": "Attacker",
                    "employee_code": "EMP-999",
                    "role_name": "manager",
                },
            ).status_code
            == 403
        )
