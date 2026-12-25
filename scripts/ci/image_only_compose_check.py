# SPDX-License-Identifier: AGPL-3.0-only
"""Validate the bundle's Compose model without building or starting containers."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "infra" / "compose"
BASE = "docker-compose.local.yml"
OVERLAY = "docker-compose.image-only.yml"
SERVICES = {
    "postgres": "POSTGRES",
    "migrate": "PLATFORM",
    "branding-assets-init": "PLATFORM",
    "api": "PLATFORM",
    "worker": "PLATFORM",
    "bootstrap": "PLATFORM",
    "edge": "WEB",
    "operations": "OPERATIONS",
    "operations-restore": "OPERATIONS",
}
IMAGES = {name: f"ocw-candidate/{name.lower()}:fixture" for name in sorted(set(SERVICES.values()))}


def validate(compose: list[str]) -> None:
    with TemporaryDirectory(prefix="ocw-image-only-") as temp:
        directory = Path(temp)
        for name in (BASE, OVERLAY):
            shutil.copyfile(SOURCE / name, directory / name)
        shutil.copytree(SOURCE / "postgres-init", directory / "postgres-init")
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(("OCWP_", "COMPOSE_"))
        }
        env.update({f"OCWP_BUNDLE_{name}_IMAGE": tag for name, tag in IMAGES.items()})
        flags = [*compose, "-p", "ocw-image-only-check", "--profile", "*", "-f", BASE]
        config = ["config", "--format", "json"]

        def run(args: list[str], values: dict[str, str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                args, cwd=directory, env=values, capture_output=True, text=True, timeout=30
            )

        original = run(flags + config, env)
        candidate = run(flags + ["-f", OVERLAY] + config, env)
        for result in (original, candidate):
            if result.returncode:
                raise ValueError(result.stderr.strip())
        baseline, rendered = json.loads(original.stdout), json.loads(candidate.stdout)
        if set(rendered["services"]) != set(SERVICES):
            raise ValueError("Image-only overlay does not cover the expected services")
        for service, role in SERVICES.items():
            entry = rendered["services"][service]
            if (
                "build" in entry
                or entry.get("pull_policy") != "never"
                or entry.get("image") != IMAGES[role]
            ):
                raise ValueError(f"{service}: expected the loaded image and no build or pull fallback")
            previous = baseline["services"][service]
            previous.pop("build", None)
            previous.update(image=IMAGES[role], pull_policy="never")
        if baseline != rendered:
            raise ValueError("Image-only overlay changed unrelated Compose configuration")

        for role in IMAGES:
            name = f"OCWP_BUNDLE_{role}_IMAGE"
            missing = dict(env)
            missing.pop(name)
            negative = run(flags + ["-f", OVERLAY] + config, missing)
            if not negative.returncode or name not in negative.stderr:
                raise ValueError(f"Compose did not reject the missing {name} reference")

    print(
        "Verified: 9 services, no build/pull fallback, 4 required image references, "
        "runtime settings unchanged."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compose-bin", help="Optional standalone Compose binary (config only)")
    args = parser.parse_args()
    validate([args.compose_bin] if args.compose_bin else ["docker", "compose"])


if __name__ == "__main__":
    main()
