from httpx import AsyncClient


async def test_registration_login_and_me_flow(async_client: AsyncClient) -> None:
    reg_res = await async_client.post(
        "/api/auth/register",
        json={
            "username": "alice_dev",
            "email": "alice@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["email"] == "alice@example.com"
    assert "password" not in user_data and "password_hash" not in user_data

    login_res = await async_client.post(
        "/api/auth/login",
        json={
            "email": "alice@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    me_res = await async_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "alice_dev"


async def test_unauthorized_access_and_viewer_vs_editor_permissions(
    async_client: AsyncClient,
) -> None:
    # Unauthenticated request rejected
    unauth_res = await async_client.get("/api/documents")
    assert unauth_res.status_code == 401

    # Register Owner (Alice) and Collaborator (Bob)
    await async_client.post(
        "/api/auth/register",
        json={
            "username": "owner_alice",
            "email": "owner@example.com",
            "password": "OwnerPassword123!",
        },
    )
    await async_client.post(
        "/api/auth/register",
        json={
            "username": "collab_bob",
            "email": "bob@example.com",
            "password": "BobPassword123!",
        },
    )

    alice_login = await async_client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": "OwnerPassword123!"},
    )
    bob_login = await async_client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "BobPassword123!"},
    )
    alice_headers = {"Authorization": f"Bearer {alice_login.json()['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    # Alice creates a document
    doc_res = await async_client.post(
        "/api/documents",
        json={"title": "Team Design Doc"},
        headers=alice_headers,
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.json()["id"]

    # Bob cannot read before sharing -> 403
    bob_before = await async_client.get(
        f"/api/documents/{doc_id}", headers=bob_headers
    )
    assert bob_before.status_code == 403

    # Alice shares with Bob as viewer -> Bob can read with role "viewer"
    share_viewer = await async_client.post(
        f"/api/documents/{doc_id}/share",
        json={"email": "bob@example.com", "permission": "viewer"},
        headers=alice_headers,
    )
    assert share_viewer.status_code == 200
    bob_viewer_view = await async_client.get(
        f"/api/documents/{doc_id}", headers=bob_headers
    )
    assert bob_viewer_view.status_code == 200
    assert bob_viewer_view.json()["role"] == "viewer"

    # Bob (non-owner) cannot share the document -> 403
    bob_share_attempt = await async_client.post(
        f"/api/documents/{doc_id}/share",
        json={"email": "owner@example.com", "permission": "editor"},
        headers=bob_headers,
    )
    assert bob_share_attempt.status_code == 403

    # Alice promotes Bob to editor -> role updates to "editor"
    share_editor = await async_client.post(
        f"/api/documents/{doc_id}/share",
        json={"email": "bob@example.com", "permission": "editor"},
        headers=alice_headers,
    )
    assert share_editor.status_code == 200
    bob_editor_view = await async_client.get(
        f"/api/documents/{doc_id}", headers=bob_headers
    )
    assert bob_editor_view.status_code == 200
    assert bob_editor_view.json()["role"] == "editor"