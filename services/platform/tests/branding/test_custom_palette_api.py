"""Versioned API contract; SQLite functional surrogate, not lock qualification."""

from __future__ import annotations

import pytest
from cycling_workshop.branding.models import WorkshopBrandProfileRecord
from cycling_workshop.identity.audit import IdentityAuditRecord
from sqlalchemy import select
from test_administration_api import Fixture
from test_administration_api import db as db
from test_profile_api import PATH, PAYLOAD, ready

V2 = PATH.replace("/v1/", "/v2/")
COLORS = {
    "primary": "#123abc",
    "secondary": "#C33A11",
    "highlight": "#EEDD09",
    "trim": "#ACCD11",
}


def payload(version=0, colors=COLORS):
    return {
        "schema_version": 2,
        "profile": {**PAYLOAD, "expected_version": version},
        "custom_palette": colors,
    }


def test_versioned_save_preserves_projection_and_fences_legacy_writes(db: Fixture):
    headers = ready(db)
    before = db.client.get(PATH, headers=headers).json()
    default = db.client.get(V2, headers=headers)
    assert default.status_code == 200
    assert default.json() == {"schema_version": 2, "profile": before, "custom_palette": None}
    response = db.client.put(V2, headers=headers, json=payload())
    assert response.status_code == 200, response.text
    saved = response.json()
    assert saved["schema_version"] == 2 and saved["profile"]["version"] == 1
    assert saved["custom_palette"] == {key: value.upper() for key, value in COLORS.items()}
    assert db.client.get(V2, headers=headers).json() == saved
    assert db.client.get(PATH, headers=headers).json() == saved["profile"]
    assert response.headers["cache-control"] == "no-store"
    refused = db.client.put(PATH, headers=headers, json={**PAYLOAD, "expected_version": 1})
    assert refused.status_code == 409
    assert db.client.put(V2, headers=headers, json=payload(0)).status_code == 409
    assert db.client.get(V2, headers=headers).json() == saved
    with db.factory() as session:
        record = session.get(WorkshopBrandProfileRecord, ("org-a", "loc-a"))
        assert record.custom_primary == "#123ABC"
        audits = session.scalars(select(IdentityAuditRecord)).all()
        assert len(audits) == 1
        assert "custom_palette" in audits[0].after["changed_fields"]
        assert "#123ABC" not in str(audits[0].after)
    cleared = db.client.put(V2, headers=headers, json=payload(1, None))
    assert cleared.status_code == 200
    assert cleared.json()["custom_palette"] is None
    assert (
        db.client.put(PATH, headers=headers, json={**PAYLOAD, "expected_version": 2}).status_code
        == 200
    )


@pytest.mark.parametrize(
    "bad",
    [
        {"primary": "#123456"},
        {**COLORS, "extra": "private-sentinel"},
        {**COLORS, "primary": "#123456\n"},
        {**COLORS, "trim": "url(https://private-sentinel.invalid)"},
        {**COLORS, "highlight": 123456},
        {**COLORS, "secondary": "#123"},
        [],
    ],
)
def test_v2_rejects_bad_colors_without_write_or_echo(db: Fixture, bad):
    headers = ready(db)
    response = db.client.put(V2, headers=headers, json=payload(colors=bad))
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert "private-sentinel" not in response.text
    assert db.client.get(V2, headers=headers).json()["profile"]["version"] == 0


@pytest.mark.parametrize(
    "grant,read,write",
    [
        (["*"], 403, 403),
        (["branding.read"], 200, 403),
        (["branding.write"], 403, 200),
        (["branding.read", "branding.write"], 200, 200),
    ],
)
def test_v2_preserves_explicit_separate_grants(db: Fixture, grant, read, write):
    headers = ready(db, grants=grant)
    assert db.client.get(V2, headers=headers).status_code == read
    assert db.client.put(V2, headers=headers, json=payload()).status_code == write
    foreign = V2.replace("loc-a", "loc-b")
    assert db.client.get(foreign, headers=headers).status_code == 403
    assert db.client.put(foreign, headers=headers, json=payload()).status_code == 403


def test_v2_rejects_oversize_and_requires_protocol(db: Fixture):
    headers = ready(db)
    response = db.client.put(
        V2,
        headers={**headers, "Content-Type": "application/json", "Content-Length": "1"},
        content=b" " * 393217,
    )
    assert response.status_code == 413 and response.headers["cache-control"] == "no-store"
    del headers["X-OCWP-Write-Protocol"]
    assert db.client.get(V2, headers=headers).status_code == 409
    assert db.client.put(V2, headers=headers, json=payload()).status_code == 409


def test_v2_cannot_implicitly_clear_colors(db: Fixture):
    headers = ready(db)
    saved = db.client.put(V2, headers=headers, json=payload())
    assert saved.status_code == 200
    missing = payload(1)
    del missing["custom_palette"]
    assert db.client.put(V2, headers=headers, json=missing).status_code == 422
    assert db.client.get(V2, headers=headers).json() == saved.json()
