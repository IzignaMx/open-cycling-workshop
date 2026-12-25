"""Actual Caddy 2.11.7 private-query proof for both supported edge configs.

Requires local Docker. Uses only synthetic requests, disposable containers and an
isolated internal CA; no trust-store installation or disabled TLS verification.
Only the bounded evidence JSON is publishable. Raw logs and CA are temporary.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import selectors
import shutil
import ssl
import subprocess
import tempfile
import threading
import time
import uuid
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
IMAGE = "caddy:2.11.7-alpine"
PRIVATE = "inventory-edge-private-canary"
REQUEST_ID = "private-edge-request-id-canary"
UNRELATED = "inventory-edge-unrelated-canary"
BIND_CAPABILITY_LINE = "/usr/bin/caddy cap_net_bind_service=ep"
MAX_COMMAND_OUTPUT = 64 * 1024
SOURCE_PATHS = (
    "infra/edge/Caddyfile",
    "infra/edge/Caddyfile.lan",
    "infra/edge/routes.caddy",
    "infra/docker/web.Dockerfile",
    "infra/docker/web.Dockerfile.dockerignore",
    "scripts/ci/inventory_edge_probe.py",
)


class CommandFailure(RuntimeError):
    """Never retain subprocess output/arguments in an exception or traceback."""

    def __init__(self, reason: str, exit_code: int | None = None) -> None:
        super().__init__("edge command failed: " + reason)
        self.reason = reason
        self.exit_code = exit_code


class EdgeProbeFailure(RuntimeError):
    def __init__(self, evidence: dict[str, Any]) -> None:
        super().__init__("edge probe failed; see bounded safe evidence")
        self.evidence = evidence


def run_bounded_command(arguments: list[str], *, timeout: float) -> str:
    """Cap combined output while reading, and reap the child on every exit."""
    try:
        process = subprocess.Popen(
            arguments, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
    except OSError:
        raise CommandFailure("start") from None
    output = bytearray()
    deadline = time.monotonic() + timeout
    try:
        assert process.stdout is not None
        with process.stdout, selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise CommandFailure("timeout")
                if not selector.select(remaining):
                    raise CommandFailure("timeout")
                block = os.read(process.stdout.fileno(), 4096)
                if not block:
                    break
                if len(output) + len(block) > MAX_COMMAND_OUTPUT:
                    raise CommandFailure("output_limit")
                output.extend(block)
            try:
                code = process.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                raise CommandFailure("timeout") from None
        if code != 0:
            raise CommandFailure("exit", code)
        return output.decode("utf-8", errors="replace")
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()


def safe_error(error: Exception) -> dict[str, Any]:
    if isinstance(error, CommandFailure):
        return {"error": "command", "reason": error.reason, "exit_code": error.exit_code}
    category = (
        "assertion"
        if isinstance(error, AssertionError)
        else "tls_error"
        if isinstance(error, ssl.SSLError)
        else "http_error"
        if isinstance(error, http.client.HTTPException)
        else "connection_refused"
        if isinstance(error, ConnectionRefusedError)
        else "timeout"
        if isinstance(error, TimeoutError)
        else "os_error"
        if isinstance(error, OSError)
        else "unexpected_error"
    )
    return {"error": category}


def container_state(name: str) -> dict[str, Any]:
    # Do not request Config/Env, mounts, raw State.Error or container logs.
    template = (
        '{"status":{{json .State.Status}},"exit_code":{{.State.ExitCode}},'
        '"oom_killed":{{.State.OOMKilled}}}'
    )
    try:
        state = json.loads(docker("inspect", "--format", template, name, timeout=5))
        if (
            not isinstance(state, dict)
            or set(state) != {"status", "exit_code", "oom_killed"}
            or state["status"]
            not in {"created", "running", "paused", "restarting", "removing", "exited", "dead"}
            or type(state["exit_code"]) is not int
            or not 0 <= state["exit_code"] <= 255
            or type(state["oom_killed"]) is not bool
        ):
            return {"status": "unavailable"}
        return state
    except Exception:
        return {"status": "unavailable"}


def startup_log_hints(name: str) -> dict[str, Any]:
    """Fixed hints only, called before any private synthetic query is sent."""
    try:
        logs = docker("logs", name, timeout=5).lower()
    except Exception as error:
        return {"status": "unavailable", **safe_error(error)}
    categories = []
    if any(
        value in logs
        for value in ("adapting config", "parsing caddyfile", "unrecognized directive")
    ):
        categories.append("config_error")
    if "permission denied" in logs:
        categories.append("permission_denied")
    if "address already in use" in logs:
        categories.append("address_in_use")
    if "listen tcp" in logs or "listen udp" in logs:
        categories.append("bind_listen_error")
    if "dial tcp" in logs and "connection refused" in logs:
        categories.append("upstream_connection_refused")
    return {"status": "captured", "categories": categories}


def check_logs(
    logs: str,
    private: list[str],
    unrelated: str | list[str],
    expected_paths: list[str],
    *,
    quote_paths: list[str] | None = None,
) -> dict[str, Any]:
    assert all(canary not in logs for canary in private), "private query was logged"
    assert REQUEST_ID not in logs, "private request ID was logged"
    quote_paths = quote_paths or []
    errors = []
    for line in logs.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if (
            isinstance(row, dict)
            and isinstance(row.get("request"), dict)
            and row.get("level") == "error"
            and row.get("logger") == "http.log.error"
        ):
            errors.append(row)
    for path in [*expected_paths, *quote_paths]:
        matching = [row for row in errors if row["request"].get("uri") == path]
        assert matching, "missing actual private error log"
        assert all(
            row["request"].get("method") == "GET" and row.get("status") in (502, 503)
            for row in matching
        )
    unrelated_markers = [unrelated] if isinstance(unrelated, str) else unrelated
    assert unrelated_markers
    assert all(
        any(marker in row["request"].get("uri", "") for row in errors)
        for marker in unrelated_markers
    ), "unrelated query was suppressed"
    return {
        "inventory_errors": len(expected_paths),
        "quote_errors": len(quote_paths),
        "private_request_ids_absent": True,
        "unrelated_query_preserved": True,
        "unrelated_queries_verified": len(unrelated_markers),
        "private_queries_absent": True,
    }


class SyntheticUpstream(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = json.dumps(
            {"target": self.path, "request_id": self.headers.get("X-Request-ID")}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *args: object) -> None:
        pass


def docker(*args: str, timeout: int = 120) -> str:
    return run_bounded_command(["docker", *args], timeout=timeout)


def request(
    target: str, *, tls: ssl.SSLContext | None, headers: dict[str, str] | None = None
) -> tuple[int, dict[str, str], bytes]:
    connection: http.client.HTTPConnection
    if tls is None:
        connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=5)
    else:
        connection = http.client.HTTPSConnection("localhost", 8443, context=tls, timeout=5)
    try:
        connection.request("GET", target, headers=headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read(8192)
    finally:
        connection.close()


def container_arguments(name: str, data: Path, config: str) -> list[str]:
    # Host UID override exists only to own the disposable bind-dir/isolated CA.
    # main rejects root; it never relaxes the production cap/privilege restrictions.
    return [
        "run",
        "--detach",
        "--name",
        name,
        "--network",
        "host",
        "--add-host",
        "api:127.0.0.1",
        "--user",
        f"{os.getuid()}:{os.getgid()}",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--tmpfs",
        "/config:rw,nosuid,nodev,mode=1777",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,mode=1777",
        "--env",
        "OCWP_LAN_HOST=localhost",
        "--env",
        "XDG_DATA_HOME=/data",
        "--volume",
        f"{ROOT / 'infra/edge' / config}:/etc/caddy/Caddyfile:ro",
        "--volume",
        f"{ROOT / 'infra/edge/routes.caddy'}:/etc/caddy/routes.caddy:ro",
        "--volume",
        f"{data}:/data",
    ]


def launch_control(image: str, role: str, data: Path) -> dict[str, Any]:
    """Only binary metadata/version, before any private request; never raw logs."""
    name = f"ocwp-inventory-edge-{role}-" + uuid.uuid4().hex
    failure = None
    result = None
    stage = "start"
    observation: dict[str, Any] = {}
    cleanup: dict[str, Any] = {}
    try:
        docker(
            *container_arguments(name, data, "Caddyfile"),
            image,
            "sh",
            "-c",
            "sha256sum /usr/bin/caddy && getcap /usr/bin/caddy && /usr/bin/caddy version",
            timeout=30,
        )
        stage = "wait"
        code_text = docker("wait", name, timeout=10).strip()
        assert re.fullmatch(r"[0-9]{1,3}", code_text) and int(code_text) <= 255
        code = int(code_text)
        observation["exit_code"] = code
        stage = "binary_metadata"
        lines = docker("logs", name, timeout=5).splitlines()
        # stdout and stderr are copied separately, so getcap's line (stdout) may be stored before
        # or after the shell's refusal (stderr): identify lines by content, not by position.
        capability = "none"
        if BIND_CAPABILITY_LINE in lines:
            lines.remove(BIND_CAPABILITY_LINE)
            capability = "cap_net_bind_service=ep"
        hash_lines = [line for line in lines if re.fullmatch(r"[a-f0-9]{64}  /usr/bin/caddy", line)]
        assert hash_lines and lines.count(hash_lines[0]) == 1
        binary_sha256 = lines.pop(lines.index(hash_lines[0])).split()[0]
        observation["binary_sha256"] = binary_sha256
        stage = "capability_metadata"
        assert len(lines) == 1 and not lines[0].startswith("/usr/bin/caddy ")
        observation["file_capability"] = capability
        denied = "operation not permitted" in lines[0].lower()
        version = "v2.11.7" if lines[0].startswith("v2.11.7 ") else None
        observation.update(operation_not_permitted=denied, version=version)
        stage = "expected_outcome"
        assert (
            role == "raw"
            and code != 0
            and denied
            and version is None
            and capability == "cap_net_bind_service=ep"
        ) or (
            role == "production" and code == 0 and version and not denied and capability == "none"
        )
        result = {
            "image_id": image,
            "binary_sha256": binary_sha256,
            "file_capability": capability,
            "exit_code": code,
            "operation_not_permitted": denied,
            "version": version,
        }
    except Exception as error:
        failure = {
            "phase": "launch_controls",
            "control": role,
            "stage": stage,
            "observation": observation,
            **safe_error(error),
            "container": container_state(name),
        }
    finally:
        try:
            docker("rm", "--force", name, timeout=30)
            cleanup["container"] = True
        except Exception as error:
            cleanup.update(container=False, container_error=safe_error(error))
    if failure is None and not cleanup["container"]:
        failure = {"phase": "launch_controls", "control": role, "error": "cleanup_failed"}
    if failure is not None:
        failure["cleanup"] = cleanup
        raise EdgeProbeFailure(failure) from None
    assert result is not None
    return {**result, "cleanup": cleanup}


def prepare_images(tag: str, base: Path, evidence: dict[str, Any]) -> str:
    phase = "image_preflight"
    try:
        docker("info", "--format", "{{.ServerVersion}}")
        docker("pull", IMAGE)
        phase = "production_image_build"
        docker(
            "build",
            "--quiet",
            "--file",
            str(ROOT / "infra/docker/web.Dockerfile"),
            "--tag",
            tag,
            str(ROOT),
            timeout=600,
        )
        phase = "image_identity"
        images = {}
        for role, reference in (("raw", IMAGE), ("production", tag)):
            identity = docker(
                "image", "inspect", "--format", "{{.Id}}", reference, timeout=5
            ).strip()
            assert re.fullmatch(r"sha256:[a-f0-9]{64}", identity)
            images[role] = identity
        evidence["image_ids"] = images
        phase = "launch_controls"
        data = base / "launch-controls"
        data.mkdir(mode=0o700)
        controls: dict[str, Any] = {}
        evidence["launch_controls"] = controls
        for role in ("raw", "production"):
            controls[role] = launch_control(images[role], role, data)
        assert controls["raw"]["binary_sha256"] == controls["production"]["binary_sha256"]
        controls["equal_binary_sha256"] = True
        return images["production"]
    except EdgeProbeFailure:
        raise
    except Exception as error:
        raise EdgeProbeFailure({"phase": phase, **safe_error(error)}) from None


def private_paths(*, tls: bool) -> tuple[list[str], list[str]]:
    """Fixed bounded synthetic matrix; no selectors or size sweep."""
    origin = "https://localhost:8443" if tls else "http://127.0.0.1:8080"
    inventory = [
        "/api/v1/inventory",
        "/api/v1/inventory/",
        "/api/v1/inventory/products/p/movements",
        "/%61pi/v1/inventory/products",
        "/api/v1/inventory%2Fproducts",
    ]
    inventory.append(origin + inventory[2])
    quotes = [
        "/api/v1/quotes",
        "/api/v1/quotes/",
        "/api/v1/quotes/revision/authorize",
        "/%61pi/v1/%71uotes/revision",
        "/api/v1/quotes%2Frevision",
        "/api/v1/service-orders/order-1/quotes",
        "/api/v1/service-orders/order-1/quotes/",
        "/api/v1/service-orders/order-1/quotes/missing",
        "/api/v1/service-orders/order-1%2Fquotes",
        "/api/v1/%73ervice-orders/order-1/%71uotes",
    ]
    quotes += [origin + quotes[2], origin + quotes[5]]
    return inventory, quotes


def probe(config: str, base: Path, *, image: str = IMAGE) -> dict[str, Any]:
    name = "ocwp-inventory-edge-" + uuid.uuid4().hex
    data = base / config
    root_ca = data / "caddy/pki/authorities/local/root.crt"
    upstream: ThreadingHTTPServer | None = None
    thread: threading.Thread | None = None
    thread_started = False
    started = time.monotonic()
    phase = "setup"
    last_health: dict[str, Any] = {"error": "not_attempted"}
    failure: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    cleanup: dict[str, Any] = {}
    try:
        data.mkdir(mode=0o700)
        upstream = ThreadingHTTPServer(("127.0.0.1", 8000), SyntheticUpstream)
        upstream.daemon_threads = True
        thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        thread.start()
        thread_started = True
        phase = "start"
        docker(
            *container_arguments(name, data, config),
            image,
            "caddy",
            "run",
            "--config",
            "/etc/caddy/Caddyfile",
            "--adapter",
            "caddyfile",
        )
        tls = None
        ready = False
        phase = "readiness"
        while time.monotonic() - started < 30:
            try:
                if config.endswith(".lan"):
                    if not root_ca.is_file():
                        time.sleep(0.1)
                        continue
                    tls = ssl.create_default_context(cafile=str(root_ca))
                status = request("/health", tls=tls)[0]
                last_health = {"status": status}
                if status == 200:
                    ready = True
                    break
            except (OSError, ssl.SSLError, http.client.HTTPException) as error:
                last_health = safe_error(error)
            time.sleep(0.1)
        assert ready, "Caddy did not become ready under its actual supported config"
        phase = "version"
        version = docker("exec", name, "caddy", "version").strip()
        assert version.startswith("v2.11.7 "), "unexpected Caddy version"
        inventory_paths, quote_paths = private_paths(tls=tls is not None)
        paths = inventory_paths + quote_paths
        canaries = [f"{PRIVATE}-{i}" for i in range(len(paths))]
        phase = "forwarding"
        for path, canary in zip(paths, canaries, strict=True):
            target = path + "?before=" + canary + "&limit=50"
            status, headers, body = request(target, tls=tls, headers={"X-Request-ID": REQUEST_ID})
            assert status == 200 and headers.get("Cache-Control") == "no-store"
            # Reverse proxy converts absolute-form to origin-form, preserving the
            # actual private query. Logging must not change the forwarded request.
            expected_target = target[target.index("/api/") :] if "://" in target else target
            forwarded = json.loads(body)
            assert forwarded["target"] == expected_target
            assert forwarded["request_id"] == REQUEST_ID, "log filter changed forwarded header"
        upstream.shutdown()
        upstream.server_close()
        thread.join(timeout=5)
        upstream = None
        phase = "error_responses"
        for path, canary in zip(paths, canaries, strict=True):
            status, headers, _ = request(
                path + "?before=" + canary, tls=tls, headers={"X-Request-ID": REQUEST_ID}
            )
            assert status in (502, 503) and headers.get("Cache-Control") == "no-store"
        unrelated_paths = [
            "/api/v1/inventory-other",
            "/api/v1/quotes-other",
            "/api/v1/service-orders/order-1/quotes-other",
            "/api/v1/service-orders/order-1%2Fextra/quotes",
        ]
        unrelated_markers = [f"{UNRELATED}-{i}" for i in range(len(unrelated_paths))]
        for path, marker in zip(unrelated_paths, unrelated_markers, strict=True):
            status, _, _ = request(path + "?marker=" + marker, tls=tls)
            assert status in (502, 503)
        phase = "log_privacy"
        logs = docker("logs", name)
        proof = check_logs(
            logs, canaries, unrelated_markers, inventory_paths, quote_paths=quote_paths
        )
        result = {
            "configuration": config,
            "version": version,
            "normal_forwarding_unchanged": True,
            "request_id_forwarding_unchanged": True,
            "proxy_error_correlation_id_qualified": False,
            "isolated_ca_verified": tls is not None,
            "elapsed_seconds": round(time.monotonic() - started, 3),
            **proof,
        }
    except Exception as error:
        failure = {
            "configuration": config,
            "phase": phase,
            **safe_error(error),
            "last_health": last_health,
            "container": container_state(name),
        }
        if phase in {"start", "readiness", "version"}:
            failure["startup_log_hints"] = startup_log_hints(name)
    finally:
        upstream_errors = {}
        if upstream is not None:
            # shutdown waits for serve_forever; it deadlocks before a thread starts.
            actions = [("close", upstream.server_close)]
            if thread_started:
                actions.insert(0, ("shutdown", upstream.shutdown))
            if thread_started and thread is not None:
                actions.append(("join", lambda: thread.join(timeout=5)))
            for stage, action in actions:
                try:
                    action()
                except Exception as error:
                    upstream_errors[stage] = safe_error(error)
        cleanup["upstream"] = not upstream_errors
        if upstream_errors:
            cleanup["upstream_errors"] = upstream_errors
        try:
            docker("rm", "--force", name, timeout=30)
            cleanup["container"] = True
        except Exception as error:
            cleanup.update(container=False, container_error=safe_error(error))
    if failure is None and not (cleanup["upstream"] and cleanup["container"]):
        failure = {"configuration": config, "phase": "cleanup", "error": "cleanup_failed"}
    if failure is not None:
        failure["cleanup"] = cleanup
        raise EdgeProbeFailure(failure) from None
    assert result is not None
    return result


def main() -> None:
    destination = ROOT / "artifacts/inventory-read/edge-runtime-evidence.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    evidence: dict[str, Any] = {
        "status": "incomplete",
        "run_id": uuid.uuid4().hex,
        "started_at": datetime.now(UTC).isoformat(),
        "image": IMAGE,
        "source_sha256": {},
        "cases": [],
    }
    # Invalidate prior success even if a required source cannot be read.
    destination.write_text(json.dumps(evidence, indent=2) + "\n")
    for name in SOURCE_PATHS:
        evidence["source_sha256"][name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    destination.write_text(json.dumps(evidence, indent=2) + "\n")
    if shutil.which("docker") is None:
        raise SystemExit(
            "BLOCKED: actual inventory edge proof requires Docker; no runtime result claimed"
        )
    if os.getuid() == 0:
        raise SystemExit("BLOCKED: actual edge proof requires a nonroot host UID")
    tag = "ocwp-inventory-edge-proof:" + evidence["run_id"]
    failure: dict[str, Any] | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="ocwp-inventory-edge-") as temporary:
            try:
                image = prepare_images(tag, Path(temporary), evidence)
                for config in ("Caddyfile", "Caddyfile.lan"):
                    evidence["cases"].append(probe(config, Path(temporary), image=image))
                    destination.write_text(json.dumps(evidence, indent=2) + "\n")
            except EdgeProbeFailure as error:
                # Preserve the original before TemporaryDirectory.__exit__ can fail.
                failure = error.evidence
            except Exception as error:
                failure = {"phase": "probe_or_evidence", **safe_error(error)}
    except Exception as error:
        if failure is None:
            failure = {"phase": "temporary_directory", **safe_error(error)}
        failure.setdefault("cleanup", {}).update(
            temporary_directory=False, temporary_directory_error=safe_error(error)
        )
    finally:
        try:
            # Remove only this run's unique tag; never prune shared Docker cache.
            docker("image", "rm", tag, timeout=30)
            image_cleanup: dict[str, Any] = {"image": True}
        except Exception as error:
            image_cleanup = {"image": False, "image_error": safe_error(error)}
            if failure is None:
                failure = {"phase": "image_cleanup", "error": "cleanup_failed"}
        evidence["cleanup"] = {
            **image_cleanup,
            "temporary_directory": failure is None
            or failure.get("cleanup", {}).get("temporary_directory", True),
        }
    if failure is not None:
        failure.setdefault("cleanup", {}).update(image_cleanup)
        failure.setdefault("cleanup", {}).setdefault("temporary_directory", True)
        evidence.update(status="failed", failure=failure)
        destination.write_text(json.dumps(evidence, indent=2) + "\n")
        raise SystemExit("Actual Caddy proof failed; see bounded safe failure evidence") from None
    evidence["status"] = "complete"
    destination.write_text(json.dumps(evidence, indent=2) + "\n")
    print("Both Caddy configurations preserved forwarding and removed private error-log queries.")


if __name__ == "__main__":
    main()
