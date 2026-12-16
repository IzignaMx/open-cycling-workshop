#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass(frozen=True, slots=True)
class CheckpointArtifacts:
    source_zip: Path
    bundle: Path


def run_git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, text=True, capture_output=True
    ).stdout.strip()


def package_checkpoint(
    *, repo: Path, output_dir: Path, artifact_stem: str, branch: str
) -> CheckpointArtifacts:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", artifact_stem):
        raise ValueError("Checkpoint artifact stem must be a simple filename")
    repo = repo.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    source_name = f"{artifact_stem}-source.zip"
    bundle_name = f"{artifact_stem}.git.bundle"
    manifest_name = f"{artifact_stem}-manifest.json"
    branch_ref = f"refs/heads/{branch}"
    commit = run_git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    with TemporaryDirectory(prefix=".checkpoint-", dir=output_dir) as staging_dir:
        staging = Path(staging_dir)
        source_zip = staging / source_name
        bundle = staging / bundle_name
        run_git(
            repo,
            "archive",
            "--format=zip",
            f"--prefix={artifact_stem}/",
            f"--output={source_zip}",
            commit,
        )
        run_git(repo, "bundle", "create", str(bundle), "HEAD", branch_ref)
        run_git(repo, "bundle", "verify", str(bundle))
        refs = {
            ref: sha
            for sha, ref in (
                line.split(maxsplit=1)
                for line in run_git(repo, "bundle", "list-heads", str(bundle)).splitlines()
            )
        }
        if refs.get("HEAD") != commit or refs.get(branch_ref) != commit:
            raise ValueError("Checkpoint bundle HEAD and branch must match the archived commit")

        files: dict[str, dict[str, str | int]] = {}
        for artifact in (source_zip, bundle):
            with artifact.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            files[artifact.name] = {"sha256": digest, "size_bytes": artifact.stat().st_size}
        receipt = {
            "schema_version": 1,
            "kind": "source-checkpoint",
            "commit": commit,
            "branch": branch,
            "files": files,
        }
        manifest = staging / manifest_name
        manifest.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # Promote the receipt last. Consumers must check both files against it.
        for artifact in (source_zip, bundle, manifest):
            artifact.replace(output_dir / artifact.name)

    return CheckpointArtifacts(
        source_zip=output_dir / source_name,
        bundle=output_dir / bundle_name,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--artifact-stem", required=True)
    parser.add_argument("--branch", required=True)
    args = parser.parse_args()
    artifacts = package_checkpoint(
        repo=args.repo,
        output_dir=args.output_dir,
        artifact_stem=args.artifact_stem,
        branch=args.branch,
    )
    print(artifacts.source_zip)
    print(artifacts.bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
