"""Authentication responses carry no Server-Timing header; the rest of the API keeps it.

The header reports the server-side duration at 0.01 ms resolution. On authentication routes it
would remove network jitter for a caller who tries to tell the causes of a failed login apart by
time (SEC-004).
"""

from __future__ import annotations

from test_auth_api import build_client

LOGIN = "/api/v1/auth/login"
GOOD = {"organization_id": "org-1", "username": "admin", "password": "correct horse battery staple"}


def _login_token(client) -> dict[str, str]:  # type: ignore[no-untyped-def]
    response = client.post(LOGIN, json=GOOD)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_authentication_responses_carry_no_server_timing() -> None:
    client = build_client()
    headers = _login_token(client)
    # Each response is paired with the status it must have: a request that silently turned into
    # another outcome (a correct password, a route that moved) would otherwise still pass.
    responses = {
        "login ok": (client.post(LOGIN, json=GOOD), 200),
        "login wrong password": (
            client.post(LOGIN, json={**GOOD, "password": "definitely wrong one"}),
            401,
        ),
        "login unknown username": (client.post(LOGIN, json={**GOOD, "username": "nobody"}), 401),
        "login unknown organization": (
            client.post(LOGIN, json={**GOOD, "organization_id": "nope"}),
            401,
        ),
        "login invalid body": (client.post(LOGIN, json={"organization_id": "org-1"}), 422),
        "me": (client.get("/api/v1/auth/me", headers=headers), 200),
        "change password rejected": (
            client.post(
                "/api/v1/auth/change-password",
                headers=headers,
                json={
                    "current_password": "not the password",
                    "new_password": "another long password",
                },
            ),
            401,
        ),
        "unknown auth route": (client.get("/api/v1/auth/unknown"), 404),
        "logout all": (client.post("/api/v1/auth/logout-all", headers=headers), 204),
    }

    for name, (response, status) in responses.items():
        assert response.status_code == status, name
        assert "server-timing" not in response.headers, name
        assert response.headers["x-request-id"].startswith("req-"), name


def test_other_routes_keep_server_timing() -> None:
    client = build_client()

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.headers["server-timing"].startswith("app;dur=")


def test_a_path_that_only_resembles_the_authentication_prefix_keeps_server_timing() -> None:
    client = build_client()

    # The omission follows the path prefix `/api/v1/auth/`, not the characters it starts with.
    response = client.get("/api/v1/authority")

    assert response.status_code == 404
    assert response.headers["server-timing"].startswith("app;dur=")
