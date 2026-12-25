"""Inspect a *new* synthetic quickstart target without creating Docker resources.

This is a preflight, not an installer or a safe-restart/recovery procedure.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_FILE = ROOT / "infra/compose/docker-compose.local.yml"
PROJECT = re.compile(r"ocwp-qs-([0-9a-f]{32})\Z")
DOCKER_TIMEOUT_SECONDS = 15


class Refusal(Exception):
    """Unsafe, unavailable or ambiguous preflight target."""


def docker(*args: str, env: dict[str, str]) -> str:
    try:
        result = subprocess.run(
            ["docker", *args],
            env=env,
            text=True,
            capture_output=True,
            check=False,
            timeout=DOCKER_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise Refusal("Docker inspection timed out") from exc
    except OSError as exc:
        raise Refusal("Docker CLI could not be executed") from exc
    if result.returncode:
        # Compose diagnostics can contain environment data: never echo them.
        raise Refusal("Docker inspection failed; check Docker and Compose availability")
    return result.stdout


def resolve_config(project: str, env: dict[str, str], *, all_profiles: bool) -> dict:
    profile = ["--profile", "*"] if all_profiles else []
    raw = docker(
        "compose",
        "--project-name",
        project,
        "--file",
        str(COMPOSE_FILE),
        *profile,
        "config",
        "--format",
        "json",
        env=env,
    )
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise Refusal("Compose returned an invalid configuration") from exc


def validate_config(
    ordinary: dict,
    profiled: dict,
    project: str,
    port: int,
    tag: str,
    secrets_dir: Path,
    backup_dir: Path,
) -> None:
    if ordinary.get("name") != project or profiled.get("name") != project:
        raise Refusal("Compose project identity does not match")
    if "bootstrap" in ordinary.get("services", {}) or "bootstrap" not in profiled.get(
        "services", {}
    ):
        raise Refusal("Unexpected bootstrap profile activation")
    secret_names = {
        "database_url",
        "auth_secret",
        "postgres_password",
        "postgres_admin_password",
        "admin_password",
    }
    if set(profiled.get("secrets", {})) != secret_names:
        raise Refusal("Unexpected secret declarations")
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
    if set(profiled.get("services", {})) != set(images) or set(ordinary.get("services", {})) != (
        set(images) - {"bootstrap", "operations", "operations-restore"}
    ):
        raise Refusal("Unexpected Compose services")
    mounts = {
        "postgres": {
            ("volume", "postgres_data", "/var/lib/postgresql", False),
            (
                "bind",
                str((COMPOSE_FILE.parent / "postgres-init").resolve()),
                "/docker-entrypoint-initdb.d",
                True,
            ),
        },
        "api": {("volume", "branding_assets", "/var/lib/ocwp/branding-assets", False)},
        "branding-assets-init": {
            ("volume", "branding_assets", "/var/lib/ocwp/branding-assets", False)
        },
        "edge": {
            ("volume", "caddy_data", "/data", False),
            ("volume", "caddy_config", "/config", False),
        },
        "operations": {
            ("volume", "branding_assets", "/var/lib/ocwp/branding-assets", True),
            ("bind", str(backup_dir), "/backups", False),
        },
        "operations-restore": {
            ("volume", "branding_assets", "/restore-branding-assets", False),
            ("bind", str(backup_dir), "/backups", True),
        },
    }
    for config in (ordinary, profiled):
        for name, entry in config.get("secrets", {}).items():
            if (
                name not in secret_names
                or Path(entry.get("file", "")).resolve() != secrets_dir / f"{name}.txt"
            ):
                raise Refusal("Secret path does not match the new installation")
        for section in ("volumes", "networks"):
            for key, item in config.get(section, {}).items():
                if item.get("external") or item.get("name") != f"{project}_{key}":
                    raise Refusal(f"Unscoped {section} found")
                if section == "volumes" and (
                    item.get("driver_opts") or item.get("driver") not in (None, "local")
                ):
                    raise Refusal("Unexpected volume driver or options")
        for name, service in config.get("services", {}).items():
            if service.get("container_name"):
                raise Refusal("Explicit container names are not allowed")
            if service.get("network_mode") != ("none" if name == "branding-assets-init" else None):
                raise Refusal("Unexpected network mode")
            if service.get("image") != images[name]:
                raise Refusal("Image does not match the expected service")
            if service.get("volumes_from"):
                raise Refusal("Unexpected inherited mounts")
            actual_mounts = set()
            for mount in service.get("volumes", []):
                mount_type, source = mount.get("type"), mount.get("source", "")
                if mount_type == "bind":
                    source = str(Path(source).resolve())
                actual_mounts.add(
                    (mount_type, source, mount.get("target"), mount.get("read_only", False))
                )
                if mount_type == "volume" and mount.get("volume", {}):
                    raise Refusal("Unexpected mount options")
                if mount_type == "bind":
                    expected_options = (
                        {"create_host_path": False} if mount.get("target") == "/backups" else {}
                    )
                    if mount.get("bind", {}) != expected_options:
                        raise Refusal("Unexpected mount options")
            if actual_mounts != mounts.get(name, set()) or len(actual_mounts) != len(
                service.get("volumes", [])
            ):
                raise Refusal("Unexpected service mount")
            for binding in service.get("ports", []):
                if (
                    name != "edge"
                    or binding.get("host_ip") != "127.0.0.1"
                    or str(binding.get("published")) != str(port)
                    or binding.get("target") != 8080
                    or binding.get("protocol") != "tcp"
                ):
                    raise Refusal("Unexpected published port")
        ports = config["services"]["edge"].get("ports", [])
        if len(ports) != 1:
            raise Refusal("Expected exactly one loopback port")


def inspect(args: argparse.Namespace) -> dict:
    match = PROJECT.fullmatch(args.project)
    if not match:
        raise Refusal("Project must be ocwp-qs- followed by 32 lowercase hex digits")
    if not 1024 <= args.port <= 65535:
        raise Refusal("Port must be in the range 1024-65535")
    if os.name == "nt" and any(os.path.isreserved(p) for p in (args.secrets_dir, args.backup_dir)):
        raise Refusal("Secret and backup paths must not use reserved or ambiguous Windows names")
    paths = [Path(args.secrets_dir), Path(args.backup_dir)]
    if any(not p.is_absolute() or os.path.lexists(p) for p in paths):
        raise Refusal("Secret and backup paths must be absolute and not exist")
    try:
        # The target is new, but its parent must be a resolvable directory.
        # Non-strict resolution would silently accept a broken ancestor symlink.
        resolved = [p.parent.resolve(strict=True) / p.name for p in paths]
        if any(not p.parent.is_dir() for p in resolved):
            raise Refusal("Secret and backup path parents must be directories")
    except (OSError, RuntimeError) as exc:
        raise Refusal("Secret and backup path parents must exist and resolve") from exc
    if resolved[0] == resolved[1] or any(a in b.parents for a, b in (resolved, resolved[::-1])):
        raise Refusal("Secret and backup paths must not overlap")
    if any(p == ROOT or ROOT in p.parents for p in resolved):
        raise Refusal("Secret and backup paths must be outside the source tree")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            if os.name == "nt":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("0.0.0.0" if os.name == "nt" else "127.0.0.1", args.port))
        except OSError as exc:
            raise Refusal("Loopback port is unavailable") from exc

    env = {k: v for k, v in os.environ.items() if not k.startswith(("COMPOSE_", "OCWP_"))}
    env.update(
        {
            "COMPOSE_DISABLE_ENV_FILE": "1",
            "OCWP_IMAGE_TAG": f"quickstart-{match.group(1)}",
            "OCWP_HTTP_PORT": str(args.port),
            "OCWP_SECRETS_DIR": str(resolved[0]),
            "OCWP_BACKUP_DIR": str(resolved[1]),
        }
    )
    ordinary = resolve_config(args.project, env, all_profiles=False)
    profiled = resolve_config(args.project, env, all_profiles=True)
    validate_config(ordinary, profiled, args.project, args.port, match.group(1), *resolved)

    for resource in ("container", "network", "volume"):
        all_flag = ["--all"] if resource == "container" else []
        names = docker(
            resource,
            "ls",
            *all_flag,
            "--format",
            "{{.Names}}" if resource == "container" else "{{.Name}}",
            env=env,
        ).splitlines()
        prefixes = (
            (f"{args.project}-", f"{args.project}_")
            if resource == "container"
            else (f"{args.project}_",)
        )
        if any(name == args.project or name.startswith(prefixes) for name in names):
            raise Refusal(f"Existing {resource} name collides with the project")
        labeled = docker(
            resource,
            "ls",
            *all_flag,
            "--filter",
            f"label=com.docker.compose.project={args.project}",
            "--format",
            "{{.ID}}" if resource != "volume" else "{{.Name}}",
            env=env,
        )
        if labeled.strip():
            raise Refusal(f"Existing {resource} belongs to the project")
    names = docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}", env=env).splitlines()
    for image in ("ocwp-platform", "ocwp-web", "ocwp-operations"):
        if f"{image}:quickstart-{match.group(1)}" in names:
            raise Refusal("Existing image tag collides with the project")
    return {
        "project": args.project,
        "ordinary_services": sorted(ordinary["services"]),
        "scoped_resources_absent": True,
        "read_only_preflight": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--secrets-dir", required=True)
    parser.add_argument("--backup-dir", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args)))
    except Refusal as exc:
        print(f"Preflight refused: {exc}", file=sys.stderr)
        return 1
    except Exception:
        # Unexpected malformed input or OS failures may contain sensitive data.
        print("Preflight refused: unexpected inspection failure", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
