"""Real PostgreSQL login failures stay indistinguishable (SEC-004); needs the guarded database."""

from cycling_workshop.identity.models import UserRecord
from cycling_workshop.shared.ids import new_id
from test_administration_postgres import PASSWORD, HttpCommand
from test_administration_postgres import administration_postgres as administration_postgres


def test_postgres_login_failures_share_one_answer_and_success_still_works(administration_postgres):
    db = administration_postgres
    user_id = db.seed()
    username = f"synthetic-{user_id}"
    inactive_id = db.seed()
    with db.factory.begin() as session:
        inactive = session.get(UserRecord, inactive_id)
        assert inactive is not None
        inactive.is_active = False

    def attempt(**overrides: str) -> tuple[int, tuple[tuple[str, str], ...], str]:
        body = {
            "organization_id": db.organization_id,
            "username": username,
            "password": PASSWORD,
            **overrides,
        }
        response = db.request(HttpCommand("POST", "/api/v1/auth/login", {}, body))
        # Everything a caller can see, minus values that are unique to each request.
        headers = tuple(
            sorted(
                (name.lower(), value)
                for name, value in response.headers.items()
                if "request-id" not in name.lower()
                and name.lower() not in {"date", "server-timing"}
            )
        )
        return response.status_code, headers, response.text

    ok = attempt()
    assert ok[0] == 200
    assert "access_token" in ok[2]

    wrong_password = attempt(password="synthetic-wrong-password-value")
    assert wrong_password[0] == 401
    assert wrong_password[2] == '{"detail":"invalid credentials"}'
    assert attempt(username="synthetic-nobody") == wrong_password
    assert attempt(organization_id=new_id()) == wrong_password
    assert attempt(organization_id=db.foreign_organization_id) == wrong_password
    assert attempt(username=f"synthetic-{inactive_id}") == wrong_password
