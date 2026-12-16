import os
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

from scripts.operations.init_local_secrets import initialize_secrets


def test_creates_private_secret_bundle(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    initialize_secrets(destination, include_admin=True)
    expected = {
        "auth_secret.txt",
        "postgres_password.txt",
        "postgres_admin_password.txt",
        "database_url.txt",
        "admin_password.txt",
    }
    assert {path.name for path in destination.iterdir()} == expected
    if os.name == "posix":
        assert destination.stat().st_mode & 0o777 == 0o700
    for path in destination.iterdir():
        if os.name == "posix":
            assert path.stat().st_mode & 0o777 == 0o600
        assert len(path.read_text().strip()) >= 32
    url = make_url((destination / "database_url.txt").read_text().strip())
    assert url.password == (destination / "postgres_password.txt").read_text().strip()
    assert url.host == "postgres"
    assert url.username == url.database == "ocwp"
    assert len({(destination / name).read_text() for name in expected - {"database_url.txt"}}) == 4


def test_refuses_any_existing_directory_and_preserves_contents(tmp_path: Path) -> None:
    destination = tmp_path / "existing"
    destination.mkdir()
    original = destination / "auth_secret.txt"
    original.write_text("existing-value")
    with pytest.raises(FileExistsError):
        initialize_secrets(destination)
    assert original.read_text() == "existing-value"


def test_admin_secret_is_opt_in(tmp_path: Path) -> None:
    destination = tmp_path / "secrets"
    initialize_secrets(destination)
    assert not (destination / "admin_password.txt").exists()


def test_secret_files_are_single_line_terminated_by_lf_only(tmp_path: Path) -> None:
    # Regression: on Windows, text-mode writes turned "\n" into "\r\n". The trailing CR
    # became part of the PostgreSQL role password (psql `cat` strips only the LF) while
    # the application used the CR-free value, so `migrate` failed with
    # "password authentication failed". Read BYTES: `read_text().strip()` hides the CR.
    destination = tmp_path / "secrets"
    initialize_secrets(destination, include_admin=True)
    for path in destination.iterdir():
        raw = path.read_bytes()
        assert b"\r" not in raw, f"{path.name} contains a carriage return"
        assert raw.endswith(b"\n"), f"{path.name} must end with a single LF"
        assert raw.count(b"\n") == 1, f"{path.name} must be exactly one line"
