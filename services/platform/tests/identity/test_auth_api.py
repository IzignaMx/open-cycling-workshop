from __future__ import annotations

import pytest
from argon2 import PasswordHasher
from cycling_workshop.app import create_app
from cycling_workshop.db.base import Base
from cycling_workshop.identity.models import UserRecord
from cycling_workshop.identity.security import PasswordService
from cycling_workshop.settings import Settings
from cycling_workshop.tenancy.models import LocationRecord, OrganizationRecord
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def build_client(*, active: bool = True, username: str = "Admin") -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    password_hash = PasswordService().hash("correct horse battery staple")
    with factory() as session:
        session.add(OrganizationRecord(id="org-1", name="Taller Uno"))
        session.add(LocationRecord(id="loc-1", organization_id="org-1", name="Principal"))
        session.add(
            UserRecord(
                id="user-1",
                organization_id="org-1",
                location_id="loc-1",
                username=username.lower(),
                display_name="Administración",
                password_hash=password_hash,
                capabilities=["customers.read", "customers.write", "sync.pull", "sync.push"],
                is_active=active,
            )
        )
        session.commit()

    app = create_app(
        settings=Settings(
            environment="test",
            database_url="sqlite+pysqlite:///:memory:",
            log_level="WARNING",
            auth_secret="test-secret-that-is-long-enough-for-tests",
        ),
        session_factory=factory,
    )
    return TestClient(app)


def test_login_returns_bearer_token_and_me_reflects_persisted_scope() -> None:
    client = build_client()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "organization_id": "org-1",
            "username": "  ADMIN ",
            "password": "correct horse battery staple",
        },
    )

    assert login.status_code == 200
    payload = login.json()
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]
    me = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {payload['access_token']}"}
    )
    assert me.status_code == 200
    assert me.json() == {
        "user_id": "user-1",
        "organization_id": "org-1",
        "location_id": "loc-1",
        "display_name": "Administración",
        "capabilities": ["customers.read", "customers.write", "sync.pull", "sync.push"],
    }


def test_login_rejects_wrong_password_with_generic_credentials_error() -> None:
    client = build_client()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "organization_id": "org-1",
            "username": "admin",
            "password": "definitely wrong password",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "invalid credentials"


def test_inactive_user_cannot_login() -> None:
    client = build_client(active=False)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "organization_id": "org-1",
            "username": "admin",
            "password": "correct horse battery staple",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "invalid credentials"


def test_logout_all_invalidates_the_current_session_version() -> None:
    client = build_client()
    login = client.post(
        "/api/v1/auth/login",
        json={
            "organization_id": "org-1",
            "username": "admin",
            "password": "correct horse battery staple",
        },
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    revoked = client.post("/api/v1/auth/logout-all", headers=headers)

    assert revoked.status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_persisted_capability_revocation_takes_effect_before_token_expiry() -> None:
    client = build_client()
    login = client.post(
        "/api/v1/auth/login",
        json={
            "organization_id": "org-1",
            "username": "admin",
            "password": "correct horse battery staple",
        },
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    factory = client.app.state.session_factory
    with factory() as session:
        account = session.get(UserRecord, "user-1")
        assert account is not None
        account.capabilities = ["customers.read"]
        session.commit()

    response = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "customer_id": "018f0000-0000-7000-8000-000000000999",
            "display_name": "No autorizado",
            "location_id": "loc-1",
        },
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "capability denied"


LOGIN_PATH = "/api/v1/auth/login"
CORRECT_PASSWORD = "correct horse battery staple"


def _login(
    client: TestClient,
    *,
    organization_id: str = "org-1",
    username: str = "admin",
    password: str = CORRECT_PASSWORD,
):
    return client.post(
        LOGIN_PATH,
        json={"organization_id": organization_id, "username": username, "password": password},
    )


def _observable(response) -> tuple[int, dict[str, str], str]:
    """Everything a caller can see, minus values that are unique to each request."""
    headers = {
        name.lower(): value
        for name, value in response.headers.items()
        if "request-id" not in name.lower() and name.lower() not in {"date", "server-timing"}
    }
    return response.status_code, headers, response.text


def test_login_failures_are_indistinguishable_for_every_cause() -> None:
    # Phase 3 threat model section 7 and SEC-004: login must not reveal which of
    # the organization, the account or the password was wrong.
    active = build_client()
    inactive = build_client(active=False)
    observed = {
        "wrong password": _observable(_login(active, password="definitely wrong password")),
        "unknown username": _observable(_login(active, username="nobody")),
        "unknown organization": _observable(_login(active, organization_id="org-missing")),
        "inactive account": _observable(_login(inactive)),
    }

    assert observed["wrong password"][0] == 401
    assert observed["wrong password"][2] == '{"detail":"invalid credentials"}'
    assert len({repr(value) for value in observed.values()}) == 1, observed


def test_login_spends_one_password_verification_on_every_path(monkeypatch) -> None:
    # Skipping the Argon2id work for a missing or inactive account would let a
    # caller tell accounts apart by response time, so every path pays it once.
    # Count the service call and the Argon2 verification underneath it, so that a
    # path that hashes twice is seen as well as one that hashes not at all.
    calls: list[str] = []
    hashed: list[str] = []
    real_verify = PasswordService.verify
    real_hasher_verify = PasswordHasher.verify

    def counting_verify(self: PasswordService, encoded: str, password: str) -> bool:
        calls.append(encoded)
        return real_verify(self, encoded, password)

    def counting_hasher_verify(self: PasswordHasher, encoded: str, password: str) -> bool:
        hashed.append(encoded)
        return real_hasher_verify(self, encoded, password)

    monkeypatch.setattr(PasswordService, "verify", counting_verify)
    monkeypatch.setattr(PasswordHasher, "verify", counting_hasher_verify)
    active = build_client()
    inactive = build_client(active=False)
    cases = {
        "success": (active, {}, 200),
        "wrong password": (active, {"password": "definitely wrong password"}, 401),
        "unknown username": (active, {"username": "nobody"}, 401),
        "unknown organization": (active, {"organization_id": "org-missing"}, 401),
        "inactive account": (inactive, {}, 401),
    }
    for name, (client, overrides, expected) in cases.items():
        calls.clear()
        hashed.clear()
        response = _login(client, **overrides)
        assert response.status_code == expected, name
        assert len(calls) == 1, name
        assert len(hashed) == 1, name


def test_login_for_a_missing_account_verifies_against_a_hash_with_real_account_cost(
    monkeypatch,
) -> None:
    seen: list[str] = []
    real_verify = PasswordService.verify

    def recording_verify(self: PasswordService, encoded: str, password: str) -> bool:
        seen.append(encoded)
        return real_verify(self, encoded, password)

    monkeypatch.setattr(PasswordService, "verify", recording_verify)
    real_hash = PasswordService().hash("another sufficiently long password")

    for overrides in ({"username": "nobody"}, {"organization_id": "org-missing"}):
        seen.clear()
        assert _login(build_client(), **overrides).status_code == 401
        assert len(seen) == 1
        # Same algorithm, version and memory/time/parallelism as an enrolled account.
        assert seen[0].split("$")[1:4] == real_hash.split("$")[1:4]
        assert seen[0] != real_hash


def test_decoy_hash_is_stable_within_the_process_and_is_an_argon2id_hash() -> None:
    first = PasswordService().decoy_hash()

    assert first == PasswordService().decoy_hash()
    assert first.startswith("$argon2id$")


def test_decoy_hash_does_not_depend_on_the_password_service_hash_method(monkeypatch) -> None:
    # A test that stubs PasswordService.hash must not be able to poison the decoy
    # that the whole process caches.
    from cycling_workshop.identity import security

    security._decoy_password_hash.cache_clear()
    monkeypatch.setattr(PasswordService, "hash", lambda self, password: "stubbed-not-a-hash")
    try:
        assert PasswordService().decoy_hash().startswith("$argon2id$")
    finally:
        security._decoy_password_hash.cache_clear()


def test_login_with_an_unencodable_password_fails_like_any_other_wrong_password() -> None:
    # A lone surrogate is valid JSON but cannot be encoded for hashing. It must be
    # a plain 401 for every cause, not a 500 that also writes an error log line.
    raw = '{"organization_id":"%s","username":"%s","password":"\\ud800 long enough password"}'
    active = build_client()
    inactive = build_client(active=False)
    observed = {}
    for name, (client, organization_id, username) in {
        "existing account": (active, "org-1", "admin"),
        "unknown username": (active, "org-1", "nobody"),
        "unknown organization": (active, "org-missing", "admin"),
        "inactive account": (inactive, "org-1", "admin"),
    }.items():
        response = client.post(
            LOGIN_PATH,
            content=raw % (organization_id, username),
            headers={"content-type": "application/json"},
        )
        observed[name] = _observable(response)

    assert observed["existing account"][0] == 401
    assert observed["existing account"][2] == '{"detail":"invalid credentials"}'
    assert len({repr(value) for value in observed.values()}) == 1, observed


UNUSABLE_STORED_HASHES = [
    "not-an-argon2-hash",
    "caf\u00e9-not-an-ascii-hash",
    "$argon2id$garbage",
    "",
]


def _store_password_hash(client: TestClient, value: str) -> None:
    with client.app.state.session_factory.begin() as session:
        account = session.get(UserRecord, "user-1")
        assert account is not None
        account.password_hash = value


@pytest.mark.parametrize("stored", UNUSABLE_STORED_HASHES)
def test_login_against_a_stored_value_that_cannot_be_verified_still_costs_a_verification(
    monkeypatch, stored
) -> None:
    client = build_client()
    _store_password_hash(client, stored)
    real_verify = PasswordHasher.verify
    verified: list[str] = []

    def recording_verify(self: PasswordHasher, encoded: str, password: str) -> bool:
        verified.append(encoded)
        return real_verify(self, encoded, password)

    monkeypatch.setattr(PasswordHasher, "verify", recording_verify)

    assert _login(client).status_code == 401
    # The unusable stored value is refused without hashing anything, then the decoy
    # is verified in its place so the answer is not faster than a real mismatch.
    assert verified[0] == stored
    assert len(verified) == 2
    assert verified[1].startswith("$argon2id$")


def test_login_with_an_unencodable_password_against_an_unusable_stored_hash_is_a_plain_401() -> (
    None
):
    # The decoy verification of the previous case must survive a password that
    # cannot be encoded; otherwise the two corrupt inputs together become a 500.
    client = build_client()
    _store_password_hash(client, "not-an-argon2-hash")
    content = (
        '{"organization_id":"org-1","username":"admin","password":"\\ud800 long enough password"}'
    )

    response = client.post(
        LOGIN_PATH, content=content, headers={"content-type": "application/json"}
    )

    assert response.status_code == 401
    assert response.text == '{"detail":"invalid credentials"}'


def test_login_with_an_unencodable_password_hashes_nothing_for_every_cause(monkeypatch) -> None:
    # An unencodable password must fail before any hashing in the account step and in
    # the decoy step alike, so every cause makes the same two refused calls and none
    # pays for a verification. A decoy step that verified another password would
    # charge a full verification here and make this path slower than the rest.
    raw = '{"organization_id":"%s","username":"%s","password":"\\ud800 long enough password"}'
    real_verify = PasswordHasher.verify
    outcomes: list[str] = []

    def recording_verify(self: PasswordHasher, encoded: str, password: str) -> bool:
        try:
            result = real_verify(self, encoded, password)
        except Exception as error:
            outcomes.append(type(error).__name__)
            raise
        outcomes.append("verified")
        return result

    monkeypatch.setattr(PasswordHasher, "verify", recording_verify)
    active = build_client()
    inactive = build_client(active=False)
    causes = {
        "existing account": (active, "org-1", "admin"),
        "unknown username": (active, "org-1", "nobody"),
        "unknown organization": (active, "org-missing", "admin"),
        "inactive account": (inactive, "org-1", "admin"),
    }
    for name, (client, organization_id, username) in causes.items():
        outcomes.clear()
        response = client.post(
            LOGIN_PATH,
            content=raw % (organization_id, username),
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 401, name
        assert outcomes == ["UnicodeEncodeError", "UnicodeEncodeError"], name


def test_login_fails_closed_before_any_password_work_when_compatibility_is_refused(
    monkeypatch,
) -> None:
    from cycling_workshop.api.errors import ApiError
    from cycling_workshop.identity import router

    def refuse(_organization):
        raise ApiError(503, "compatibility_state_invalid", "compatibility state unavailable")

    monkeypatch.setattr(router, "validate_compatibility", refuse)
    verified: list[str] = []
    real_verify = PasswordService.verify

    def recording_verify(self: PasswordService, encoded: str, password: str) -> bool:
        verified.append(encoded)
        return real_verify(self, encoded, password)

    monkeypatch.setattr(PasswordService, "verify", recording_verify)

    response = _login(build_client())

    assert response.status_code == 503
    assert "access_token" not in response.text
    assert verified == []
