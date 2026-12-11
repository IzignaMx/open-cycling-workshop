"""Read-only quickstart isolation preflight; never starts or deletes Docker resources."""

from __future__ import annotations

import copy
import errno
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import uuid
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import pytest

from scripts.operations import quickstart_preflight as preflight

ROOT = Path(__file__).resolve().parents[2]
PREFLIGHT = ROOT / "scripts/operations/quickstart_preflight.py"


def synthetic_config(project: str, env: dict[str, str], *, all_profiles: bool) -> dict:
    """Independent, deliberately small resolved-Compose fixture; never invoke Docker."""
    tag = project.removeprefix("ocwp-qs-")
    images = {
        "postgres": "postgres:18.4-trixie",
        **{
            name: f"ocwp-platform:quickstart-{tag}"
            for name in ("api", "bootstrap", "branding-assets-init", "migrate", "worker")
        },
        "edge": f"ocwp-web:quickstart-{tag}",
        **{
            name: f"ocwp-operations:quickstart-{tag}"
            for name in ("operations", "operations-restore")
        },
    }
    services = {name: {"image": image} for name, image in images.items()}
    services["branding-assets-init"]["network_mode"] = "none"

    def volume(source: str, target: str, read_only: bool = False) -> dict:
        return {"type": "volume", "source": source, "target": target, "read_only": read_only}

    def bind(source: str, target: str, read_only: bool, options: dict) -> dict:
        return {
            "type": "bind",
            "source": source,
            "target": target,
            "read_only": read_only,
            "bind": options,
        }

    asset = "/var/lib/ocwp/branding-assets"
    services["postgres"]["volumes"] = [
        volume("postgres_data", "/var/lib/postgresql"),
        bind(
            str((preflight.COMPOSE_FILE.parent / "postgres-init").resolve()),
            "/docker-entrypoint-initdb.d",
            True,
            {},
        ),
    ]
    services["api"]["volumes"] = [volume("branding_assets", asset)]
    services["branding-assets-init"]["volumes"] = [volume("branding_assets", asset)]
    services["edge"]["volumes"] = [volume("caddy_data", "/data"), volume("caddy_config", "/config")]
    services["edge"]["ports"] = [
        {
            "host_ip": "127.0.0.1",
            "published": env["OCWP_HTTP_PORT"],
            "target": 8080,
            "protocol": "tcp",
        }
    ]
    for name, target, readonly in (
        ("operations", asset, True),
        ("operations-restore", "/restore-branding-assets", False),
    ):
        services[name]["volumes"] = [
            volume("branding_assets", target, readonly),
            bind(env["OCWP_BACKUP_DIR"], "/backups", not readonly, {"create_host_path": False}),
        ]
    if not all_profiles:
        for name in ("bootstrap", "operations", "operations-restore"):
            del services[name]
    names = (
        "database_url",
        "auth_secret",
        "postgres_password",
        "postgres_admin_password",
        "admin_password",
    )
    return {
        "name": project,
        "services": services,
        "secrets": {
            name: {"file": str(Path(env["OCWP_SECRETS_DIR"]) / f"{name}.txt")} for name in names
        },
        "volumes": {
            name: {"name": f"{project}_{name}"}
            for name in ("postgres_data", "branding_assets", "caddy_data", "caddy_config")
        },
        "networks": {"default": {"name": f"{project}_default"}},
    }


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def make_directory_symlink(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError as exc:
        if sys.platform == "win32" and (
            exc.errno in (errno.EACCES, errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP)
            or getattr(exc, "winerror", None) == 1314
        ):
            pytest.skip(f"directory symlinks unavailable: {exc}")
        raise


@pytest.mark.parametrize("error_number", [errno.EPERM, errno.EOPNOTSUPP, errno.EIO])
def test_linux_symlink_creation_errors_are_not_skipped(tmp_path: Path, error_number: int) -> None:
    link, target = tmp_path / "link", tmp_path / "target"
    error = OSError(error_number, "synthetic failure")
    with (
        mock.patch.object(sys, "platform", "linux"),
        mock.patch.object(Path, "symlink_to", side_effect=error),
        pytest.raises(BaseException) as caught,
    ):
        make_directory_symlink(link, target)
    assert caught.value is error


@pytest.mark.parametrize("privilege_error", ["errno", "winerror"])
def test_windows_symlink_privilege_error_is_skipped(tmp_path: Path, privilege_error: str) -> None:
    link, target = tmp_path / "link", tmp_path / "target"
    error = OSError(
        errno.EPERM if privilege_error == "errno" else errno.EIO,
        "synthetic privilege failure",
    )
    if privilege_error == "winerror":
        error.winerror = 1314
    with (
        mock.patch.object(sys, "platform", "win32"),
        mock.patch.object(Path, "symlink_to", side_effect=error),
        pytest.raises(pytest.skip.Exception, match="directory symlinks unavailable"),
    ):
        make_directory_symlink(link, target)


def test_windows_unexpected_symlink_error_is_not_skipped(tmp_path: Path) -> None:
    link, target = tmp_path / "link", tmp_path / "target"
    error = OSError(errno.EIO, "synthetic IO failure")
    with (
        mock.patch.object(sys, "platform", "win32"),
        mock.patch.object(Path, "symlink_to", side_effect=error),
        pytest.raises(OSError) as caught,
    ):
        make_directory_symlink(link, target)
    assert caught.value is error


@pytest.mark.parametrize("path_field", ["secrets_dir", "backup_dir"])
@pytest.mark.parametrize("parent_kind", ["broken", "missing", "file"])
def test_invalid_path_parent_refused_before_docker(
    tmp_path: Path, path_field: str, parent_kind: str
) -> None:
    parent = tmp_path / "parent"
    if parent_kind == "broken":
        make_directory_symlink(parent, tmp_path / "absent")
        assert parent.is_symlink() and not parent.exists()
    elif parent_kind == "file":
        parent.touch()
        assert parent.is_file()
    else:
        assert not parent.exists()

    args = Namespace(
        project="ocwp-qs-" + "a" * 32,
        port=18888,
        secrets_dir=str(tmp_path / "secrets"),
        backup_dir=str(tmp_path / "backups"),
    )
    setattr(args, path_field, str(parent / "target"))
    message = (
        "Secret and backup path parents must be directories"
        if parent_kind == "file"
        else "Secret and backup path parents must exist and resolve"
    )
    with (
        mock.patch.object(
            preflight, "docker", side_effect=AssertionError("Docker reached")
        ) as docker,
        mock.patch.object(preflight.socket, "socket") as socket_factory,
        pytest.raises(preflight.Refusal) as refusal,
    ):
        preflight.inspect(args)
    assert str(refusal.value) == message
    socket_factory.assert_not_called()
    docker.assert_not_called()


@pytest.mark.parametrize("path_field", ["secrets_dir", "backup_dir"])
@pytest.mark.parametrize("parent_kind", ["directory", "symlink"])
def test_valid_path_parent_accepted_with_mocked_docker(
    tmp_path: Path, path_field: str, parent_kind: str
) -> None:
    directory = tmp_path / "directory"
    directory.mkdir()
    parent = directory
    if parent_kind == "symlink":
        parent = tmp_path / "link"
        make_directory_symlink(parent, directory)
        assert parent.is_symlink() and parent.is_dir()

    project = "ocwp-qs-" + "a" * 32
    args = Namespace(
        project=project,
        port=18888,
        secrets_dir=str(tmp_path / "secrets"),
        backup_dir=str(tmp_path / "backups"),
    )
    setattr(args, path_field, str(parent / "target"))
    assert not Path(getattr(args, path_field)).exists()
    ordinary = {"services": {"api": {}}}
    profiled = {"services": {"api": {}, "bootstrap": {}}}
    with (
        mock.patch.object(preflight.socket, "socket"),
        mock.patch.object(preflight, "resolve_config", side_effect=[ordinary, profiled]) as resolve,
        mock.patch.object(preflight, "validate_config") as validate,
        mock.patch.object(preflight, "docker", return_value="") as docker,
    ):
        report = preflight.inspect(args)
    assert report == {
        "project": project,
        "ordinary_services": ["api"],
        "scoped_resources_absent": True,
        "read_only_preflight": True,
    }
    assert resolve.call_count == 2
    assert [call.kwargs["all_profiles"] for call in resolve.call_args_list] == [False, True]
    for call in resolve.call_args_list:
        env = call.args[1]
        assert env["OCWP_SECRETS_DIR"] == str(Path(args.secrets_dir).resolve())
        assert env["OCWP_BACKUP_DIR"] == str(Path(args.backup_dir).resolve())
    validate.assert_called_once_with(
        ordinary,
        profiled,
        project,
        args.port,
        "a" * 32,
        Path(args.secrets_dir).parent.resolve() / Path(args.secrets_dir).name,
        Path(args.backup_dir).parent.resolve() / Path(args.backup_dir).name,
    )
    assert docker.call_count == 7
    assert not Path(args.secrets_dir).exists()
    assert not Path(args.backup_dir).exists()


class QuickstartPreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(
            mock.patch.object(preflight, "resolve_config", side_effect=synthetic_config)
        )
        self.enterContext(mock.patch.object(preflight, "docker", return_value=""))

    def test_refuses_broken_ancestor_before_docker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            broken = root / "broken"
            make_directory_symlink(broken, root / "missing")
            self.assertTrue(broken.is_symlink())
            self.assertFalse(broken.exists())
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(broken / "secrets"),
                backup_dir=str(root / "backups"),
            )
            with mock.patch.object(preflight, "docker", return_value="{}") as docker:
                with self.assertRaisesRegex(preflight.Refusal, "path"):
                    preflight.inspect(args)
                docker.assert_not_called()

    def test_refuses_port_already_bound_with_reuse(self) -> None:
        with socket.socket() as listener, tempfile.TemporaryDirectory() as temporary:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("0.0.0.0", 0))
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=listener.getsockname()[1],
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with mock.patch.object(preflight, "docker") as docker:
                with self.assertRaisesRegex(preflight.Refusal, "port"):
                    preflight.inspect(args)
                docker.assert_not_called()

    def test_refuses_ambiguous_windows_path_components_before_docker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            for suffix in ("fresh.", "fresh ", "CON.txt", "nested/NUL/child"):
                with self.subTest(suffix=suffix):
                    args = Namespace(
                        project=f"ocwp-qs-{uuid.uuid4().hex}",
                        port=free_port(),
                        secrets_dir=str(Path(temporary) / suffix),
                        backup_dir=str(Path(temporary) / "backups"),
                    )
                    with (
                        mock.patch.object(
                            preflight, "docker", side_effect=AssertionError("Docker reached")
                        ),
                        self.assertRaises(preflight.Refusal),
                    ):
                        preflight.inspect(args)

    def test_existing_secret_path_is_refused_before_docker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=temporary,
                backup_dir=str(Path(temporary) / "backups"),
            )
            with mock.patch.object(preflight, "docker") as docker:
                with self.assertRaises(preflight.Refusal):
                    preflight.inspect(args)
                docker.assert_not_called()

    def test_refuses_udp_and_missing_port_in_both_resolved_configs(self) -> None:
        original = preflight.resolve_config
        for profiled in (False, True):
            for defect in ("udp", "missing"):
                with self.subTest(profiled=profiled, defect=defect):

                    def altered(
                        *args: object,
                        selected_profile: bool = profiled,
                        selected_defect: str = defect,
                        **kwargs: object,
                    ) -> dict:
                        config = original(*args, **kwargs)
                        if kwargs.get("all_profiles") == selected_profile:
                            ports = config["services"]["edge"]["ports"]
                            if selected_defect == "udp":
                                ports[0]["protocol"] = "udp"
                            else:
                                config["services"]["edge"]["ports"] = []
                        return config

                    with tempfile.TemporaryDirectory() as temporary:
                        args = Namespace(
                            project=f"ocwp-qs-{uuid.uuid4().hex}",
                            port=free_port(),
                            secrets_dir=str(Path(temporary) / "secrets"),
                            backup_dir=str(Path(temporary) / "backups"),
                        )
                        with (
                            mock.patch.object(preflight, "resolve_config", side_effect=altered),
                            self.assertRaisesRegex(preflight.Refusal, "port"),
                        ):
                            preflight.inspect(args)

    def test_refuses_changed_service_image(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["services"]["api"]["image"] = "foreign:latest"
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "[Ii]mage"),
            ):
                preflight.inspect(args)

    def test_refuses_unexpected_bind_mount(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["services"]["api"]["volumes"].append(
                {"type": "bind", "source": "C:/elsewhere", "target": "/unexpected"}
            )
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "[Mm]ount"),
            ):
                preflight.inspect(args)

    def test_refuses_explicit_container_name(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["services"]["api"]["container_name"] = "some-existing-container"
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "container"),
            ):
                preflight.inspect(args)

    def test_refuses_legacy_underscore_container_name(self) -> None:
        real_docker = preflight.docker
        project = f"ocwp-qs-{uuid.uuid4().hex}"

        def collision(*args: str, env: dict[str, str]) -> str:
            if args[:2] == ("container", "ls") and "--filter" not in args:
                return f"{project}_api_1\n"
            return real_docker(*args, env=env)

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=project,
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "docker", side_effect=collision),
                self.assertRaisesRegex(preflight.Refusal, "container"),
            ):
                preflight.inspect(args)

    def test_refuses_volume_driver_mount_options(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["volumes"]["postgres_data"]["driver_opts"] = {
                "type": "none",
                "o": "bind",
                "device": "C:/elsewhere",
            }
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "volume"),
            ):
                preflight.inspect(args)

    def test_refuses_container_network_reuse(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["services"]["api"]["network_mode"] = "container:existing"
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "network"),
            ):
                preflight.inspect(args)

    def test_collision_matrix_refuses_names_tags_and_labels(self) -> None:
        real_docker = preflight.docker
        project = f"ocwp-qs-{uuid.uuid4().hex}"
        tag = project.removeprefix("ocwp-qs-")
        cases = [
            ("container", False, f"{project}-api-1"),
            ("container", True, "foreign-container-id"),
            ("network", False, f"{project}_app_net"),
            ("network", True, "foreign-network-id"),
            ("volume", False, f"{project}_postgres_data"),
            ("volume", True, "foreign-volume"),
            *(
                ("image", False, f"ocwp-{name}:quickstart-{tag}")
                for name in ("platform", "web", "operations")
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=project,
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            for resource, labeled, value in cases:
                with self.subTest(resource=resource, labeled=labeled, value=value):
                    calls = []

                    def collision(
                        *command: str,
                        env: dict[str, str],
                        resource: str = resource,
                        labeled: bool = labeled,
                        value: str = value,
                        calls: list = calls,
                    ) -> str:
                        calls.append(command)
                        if command[0] == "compose":
                            return real_docker(*command, env=env)
                        if command[0] == resource and ("--filter" in command) == labeled:
                            return value + "\n"
                        return ""

                    with (
                        mock.patch.object(preflight, "docker", side_effect=collision),
                        self.assertRaisesRegex(preflight.Refusal, resource),
                    ):
                        preflight.inspect(args)
                    self.assertTrue(all(c[0] == "compose" or c[1] == "ls" for c in calls))

    def test_refuses_volumes_from_existing_container(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["services"]["api"]["volumes_from"] = ["container:existing"]
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "[Mm]ount"),
            ):
                preflight.inspect(args)

    def test_refuses_backup_mount_that_can_create_host_path(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            if "operations" in config["services"]:
                for mount in config["services"]["operations"]["volumes"]:
                    if mount["target"] == "/backups":
                        mount["bind"] = {}
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaisesRegex(preflight.Refusal, "[Mm]ount"),
            ):
                preflight.inspect(args)

    def test_each_profiled_service_image_and_mount_is_checked(self) -> None:
        tag = uuid.uuid4().hex
        project = f"ocwp-qs-{tag}"
        with tempfile.TemporaryDirectory() as temporary:
            secret = (Path(temporary) / "secrets").resolve()
            backup = (Path(temporary) / "backups").resolve()
            env = {k: v for k, v in os.environ.items() if not k.startswith(("COMPOSE_", "OCWP_"))}
            env.update(
                {
                    "COMPOSE_DISABLE_ENV_FILE": "1",
                    "OCWP_IMAGE_TAG": f"quickstart-{tag}",
                    "OCWP_HTTP_PORT": "18888",
                    "OCWP_SECRETS_DIR": str(secret),
                    "OCWP_BACKUP_DIR": str(backup),
                }
            )
            ordinary = preflight.resolve_config(project, env, all_profiles=False)
            profiled = preflight.resolve_config(project, env, all_profiles=True)

            def validate(config: dict) -> None:
                preflight.validate_config(ordinary, config, project, 18888, tag, secret, backup)

            validate(profiled)
            for name, service in profiled["services"].items():
                with self.subTest(service=name, mutation="image"):
                    config = copy.deepcopy(profiled)
                    config["services"][name]["image"] = "foreign:latest"
                    with self.assertRaises(preflight.Refusal):
                        validate(config)
                for index, mount in enumerate(service.get("volumes", [])):
                    for field, value in (
                        ("source", "other"),
                        ("target", "/other"),
                        ("read_only", not mount.get("read_only", False)),
                    ):
                        with self.subTest(service=name, mount=index, field=field):
                            config = copy.deepcopy(profiled)
                            config["services"][name]["volumes"][index][field] = value
                            with self.assertRaises(preflight.Refusal):
                                validate(config)
                    with self.subTest(service=name, mount=index, field="missing"):
                        config = copy.deepcopy(profiled)
                        config["services"][name]["volumes"].pop(index)
                        with self.assertRaises(preflight.Refusal):
                            validate(config)

    def test_existing_volume_is_refused_without_changing_it(self) -> None:
        real_docker = preflight.docker
        project = f"ocwp-qs-{uuid.uuid4().hex}"

        def collision(*args: str, env: dict[str, str]) -> str:
            if args[:2] == ("volume", "ls") and "--filter" not in args:
                return f"{project}_postgres_data\n"
            return real_docker(*args, env=env)

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=project,
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "docker", side_effect=collision),
                self.assertRaisesRegex(preflight.Refusal, "volume"),
            ):
                preflight.inspect(args)

    def test_refuses_resolved_secret_from_another_directory(self) -> None:
        original = preflight.resolve_config

        def altered(*args: object, **kwargs: object) -> dict:
            config = original(*args, **kwargs)
            config["secrets"]["database_url"]["file"] = "C:/elsewhere/database_url.txt"
            return config

        with tempfile.TemporaryDirectory() as temporary:
            args = Namespace(
                project=f"ocwp-qs-{uuid.uuid4().hex}",
                port=free_port(),
                secrets_dir=str(Path(temporary) / "secrets"),
                backup_dir=str(Path(temporary) / "backups"),
            )
            with (
                mock.patch.object(preflight, "resolve_config", side_effect=altered),
                self.assertRaises(preflight.Refusal),
            ):
                preflight.inspect(args)

    def test_fresh_project_overrides_hardcoded_name_and_inherited_profiles(self) -> None:
        self.assertTrue(PREFLIGHT.is_file(), "read-only preflight is required")
        tag = uuid.uuid4().hex
        with tempfile.TemporaryDirectory() as temporary:
            env = os.environ.copy()
            env["COMPOSE_PROJECT_NAME"] = "ocwp-quickstart"
            env["COMPOSE_PROFILES"] = "bootstrap"
            stdout, stderr = io.StringIO(), io.StringIO()
            argv = [
                str(PREFLIGHT),
                "--project",
                f"ocwp-qs-{tag}",
                "--port",
                str(free_port()),
                "--secrets-dir",
                str(Path(temporary) / "secrets"),
                "--backup-dir",
                str(Path(temporary) / "backups"),
            ]
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(sys, "argv", argv),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                result = preflight.main()
        self.assertEqual(result, 0, stderr.getvalue())
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["project"], f"ocwp-qs-{tag}")
        self.assertNotIn("bootstrap", report["ordinary_services"])
        self.assertTrue(report["scoped_resources_absent"])
        self.assertNotIn("all_resources_absent", report)
        for call in preflight.resolve_config.call_args_list:
            resolved_env = call.args[1]
            self.assertNotIn("COMPOSE_PROJECT_NAME", resolved_env)
            self.assertNotIn("COMPOSE_PROFILES", resolved_env)
            self.assertEqual(resolved_env["COMPOSE_DISABLE_ENV_FILE"], "1")


def test_docker_timeout_refuses_without_exposing_output() -> None:
    with (
        mock.patch.object(
            preflight.subprocess,
            "run",
            side_effect=subprocess.TimeoutExpired(
                "docker", 10, output="secret-marker", stderr="secret-marker"
            ),
        ) as run,
        pytest.raises(preflight.Refusal, match="Docker inspection timed out") as refusal,
    ):
        preflight.docker("compose", "config", env={})
    assert "secret-marker" not in str(refusal.value)
    assert 0 < run.call_args.kwargs["timeout"] <= 30


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        ("timeout", "Docker inspection timed out"),
        ("nonzero", "Docker inspection failed; check Docker and Compose availability"),
    ],
)
def test_cli_docker_failure_does_not_leak_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], failure: str, message: str
) -> None:
    sentinel = "synthetic-sensitive-output-marker"
    args = [
        "preflight",
        "--project",
        "ocwp-qs-" + "a" * 32,
        "--port",
        str(free_port()),
        "--secrets-dir",
        str(tmp_path / "secrets"),
        "--backup-dir",
        str(tmp_path / "backups"),
    ]
    timeout = subprocess.TimeoutExpired("docker", 15, output=sentinel, stderr=sentinel)
    completed = subprocess.CompletedProcess(["docker"], 1, stdout=sentinel, stderr=sentinel)
    with (
        mock.patch.object(sys, "argv", args),
        mock.patch.object(
            preflight.subprocess,
            "run",
            side_effect=timeout if failure == "timeout" else None,
            return_value=completed,
        ) as run,
    ):
        assert preflight.main() == 1
    run.assert_called_once()
    assert run.call_args.args[0][:2] == ["docker", "compose"]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"Preflight refused: {message}\n"
    assert sentinel not in captured.out + captured.err


def test_cli_malformed_configuration_fails_closed_without_raw_error(
    tmp_path: Path, capsys: object
) -> None:
    args = [
        "preflight",
        "--project",
        "ocwp-qs-" + "a" * 32,
        "--port",
        str(free_port()),
        "--secrets-dir",
        str(tmp_path / "secrets"),
        "--backup-dir",
        str(tmp_path / "backups"),
    ]
    with (
        mock.patch.object(sys, "argv", args),
        mock.patch.object(preflight, "resolve_config", return_value=["secret-marker"]),
    ):
        assert preflight.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Preflight refused: unexpected inspection failure\n"


def test_cli_without_docker_refuses_without_traceback(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PATH"] = str(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            str(PREFLIGHT),
            "--project",
            "ocwp-qs-" + "a" * 32,
            "--port",
            str(free_port()),
            "--secrets-dir",
            str(tmp_path / "secrets"),
            "--backup-dir",
            str(tmp_path / "backups"),
        ],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=20,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert "Docker CLI could not be executed" in result.stderr
    assert "Traceback" not in result.stderr


def _real_compose_config_without_daemon_resource_listing(tmp_path: Path) -> None:
    if shutil.which("docker") is None:
        pytest.skip("Docker CLI unavailable; real Compose config was not tested")
    project = f"ocwp-qs-{uuid.uuid4().hex}"
    tag = project.removeprefix("ocwp-qs-")
    secret, backup = (tmp_path / "secrets").resolve(), (tmp_path / "backups").resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("COMPOSE_", "OCWP_"))}
    env.update(
        COMPOSE_DISABLE_ENV_FILE="1",
        OCWP_IMAGE_TAG=f"quickstart-{tag}",
        OCWP_HTTP_PORT="18888",
        OCWP_SECRETS_DIR=str(secret),
        OCWP_BACKUP_DIR=str(backup),
    )
    ordinary = preflight.resolve_config(project, env, all_profiles=False)
    profiled = preflight.resolve_config(project, env, all_profiles=True)
    preflight.validate_config(ordinary, profiled, project, 18888, tag, secret, backup)
    real_docker = preflight.docker

    def compose_only(*command: str, env: dict[str, str]) -> str:
        if command[0] == "compose":
            return real_docker(*command, env=env)
        assert command[0] in {"container", "network", "volume", "image"}
        assert command[1] == "ls"
        return ""  # Synthetic listings; never inspect a real daemon.

    args = Namespace(
        project=project, port=free_port(), secrets_dir=str(secret), backup_dir=str(backup)
    )
    with (
        mock.patch.dict(
            os.environ, {"COMPOSE_PROJECT_NAME": "foreign", "COMPOSE_PROFILES": "bootstrap"}
        ),
        mock.patch.object(preflight, "docker", side_effect=compose_only),
    ):
        report = preflight.inspect(args)
    assert report["project"] == project
    assert "bootstrap" not in report["ordinary_services"]
    assert report["scoped_resources_absent"]  # Only the mocked listings were inspected.
    for name, service in profiled["services"].items():
        mutated = copy.deepcopy(profiled)
        mutated["services"][name]["image"] = "foreign:latest"
        with pytest.raises(preflight.Refusal, match="Image"):
            preflight.validate_config(ordinary, mutated, project, 18888, tag, secret, backup)
        for index, mount in enumerate(service.get("volumes", [])):
            for field, value in (
                ("source", "other"),
                ("target", "/other"),
                ("read_only", not mount.get("read_only", False)),
            ):
                mutated = copy.deepcopy(profiled)
                mutated["services"][name]["volumes"][index][field] = value
                with pytest.raises(preflight.Refusal):
                    preflight.validate_config(
                        ordinary, mutated, project, 18888, tag, secret, backup
                    )
            mutated = copy.deepcopy(profiled)
            mutated["services"][name]["volumes"].pop(index)
            with pytest.raises(preflight.Refusal):
                preflight.validate_config(ordinary, mutated, project, 18888, tag, secret, backup)


# CI's full-Python receipt admits only its exact skip ledger. Platform-specific
# and opt-in checks are not collected there rather than adding unexpected skips.
if os.name != "nt" and not sys.platform.startswith("linux"):
    del QuickstartPreflightTests.test_refuses_port_already_bound_with_reuse

if os.name != "nt":
    del QuickstartPreflightTests.test_refuses_ambiguous_windows_path_components_before_docker

if os.environ.get("OCWP_TEST_REAL_COMPOSE") == "1":
    test_real_compose_config_without_daemon_resource_listing = (
        _real_compose_config_without_daemon_resource_listing
    )


if __name__ == "__main__":
    unittest.main()
