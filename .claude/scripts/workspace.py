#!/usr/bin/env python3
"""Manage Claude Code worktree assignments for eShop workflow work items."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
WORK_ITEMS_DIR = ROOT / ".claude" / "work-items"
SCHEMA_VERSION = 1
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
AGENT_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


class WorkspaceError(Exception):
    """An invalid workspace operation or Git state."""


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def git(path: Path, *args: str, binary: bool = False) -> str | bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            check=False,
            capture_output=True,
            text=not binary,
        )
    except FileNotFoundError as exc:
        raise WorkspaceError("Git executable was not found on PATH.") from exc
    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace") if binary else result.stderr
        raise WorkspaceError(stderr.strip() or f"git {' '.join(args)} failed.")
    return result.stdout


def work_item_dir(work_id: str) -> Path:
    if not ID_PATTERN.fullmatch(work_id):
        raise WorkspaceError("Work-item ID must be lowercase kebab-case (1-63 characters).")
    directory = WORK_ITEMS_DIR / work_id
    state_path = directory / "workflow.json"
    if not directory.is_dir() or not state_path.is_file():
        raise WorkspaceError(f"Workflow work item '{work_id}' does not exist; initialize it first.")
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkspaceError(f"Cannot read {state_path}: {exc}") from exc
    if state.get("id") != work_id:
        raise WorkspaceError(f"workflow.json ID does not match directory '{work_id}'.")
    return directory


def manifest_path(work_id: str) -> Path:
    return work_item_dir(work_id) / "workspaces.json"


def read_manifest(work_id: str) -> tuple[Path, dict[str, Any]]:
    path = manifest_path(work_id)
    if not path.is_file():
        raise WorkspaceError(
            f"Workspace registry does not exist. Run workspace.py init --id {work_id} first."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkspaceError(f"Cannot read {path}: {exc}") from exc
    if data.get("schemaVersion") != SCHEMA_VERSION or data.get("workItemId") != work_id:
        raise WorkspaceError("Workspace registry schema or work-item ID is invalid.")
    return path, data


def write_manifest(path: Path, data: dict[str, Any]) -> None:
    data["updatedAt"] = timestamp()
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def repo_details(path: Path) -> dict[str, str]:
    if not path.exists() or not path.is_dir():
        raise WorkspaceError(f"Workspace path does not exist or is not a directory: {path}")
    root = Path(str(git(path, "rev-parse", "--show-toplevel")).strip()).resolve()
    branch = str(git(root, "branch", "--show-current")).strip()
    if not branch:
        raise WorkspaceError(f"Workspace is detached; check out a named branch first: {root}")
    head = str(git(root, "rev-parse", "HEAD")).strip()
    common_raw = Path(str(git(root, "rev-parse", "--git-common-dir")).strip())
    common = common_raw.resolve() if common_raw.is_absolute() else (root / common_raw).resolve()
    return {
        "path": str(root),
        "branch": branch,
        "head": head,
        "gitCommonDir": str(common),
    }


def registered_worktree_paths(path: Path) -> set[str]:
    raw = str(git(path, "worktree", "list", "--porcelain"))
    paths = set()
    for line in raw.splitlines():
        if line.startswith("worktree "):
            paths.add(str(Path(line[len("worktree "):]).resolve()))
    return paths


def item_relative_path(work_id: str) -> str:
    return (Path(".claude") / "work-items" / work_id).as_posix()


def primary_external_changes(primary_path: Path, work_id: str) -> list[str]:
    output = str(git(primary_path, "status", "--short", "--untracked-files=all"))
    own_prefix = item_relative_path(work_id).rstrip("/") + "/"
    changes = []
    for line in output.splitlines():
        changed_path = line[3:] if len(line) > 3 else ""
        if changed_path.startswith(own_prefix):
            continue
        changes.append(line)
    return changes


def initialize(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    details = repo_details(Path(args.path).expanduser().resolve())
    primary = Path(details["path"])
    if str(primary) not in registered_worktree_paths(primary):
        raise WorkspaceError(f"Primary path is not a registered Git worktree: {primary}")
    dirty = primary_external_changes(primary, args.id)
    if dirty:
        raise WorkspaceError(
            "Primary workspace has changes outside this work item. Do not fork isolated workers "
            "from an uncommitted code baseline; use serial implementation or start from a clean "
            "worktree.\n" + "\n".join(dirty)
        )
    path_out = directory / "workspaces.json"
    if path_out.exists():
        raise WorkspaceError(f"Workspace registry already exists: {path_out}")
    data = {
        "schemaVersion": SCHEMA_VERSION,
        "workItemId": args.id,
        "createdAt": timestamp(),
        "updatedAt": timestamp(),
        "primary": {
            "path": details["path"],
            "branch": details["branch"],
            "baseCommit": details["head"],
            "gitCommonDir": details["gitCommonDir"],
        },
        "workers": [],
    }
    write_manifest(path_out, data)
    print(f"Initialized workspace registry: {path_out}")
    print(f"Primary: {details['path']} ({details['branch']} @ {details['head'][:12]})")


def register(args: argparse.Namespace) -> None:
    path_out, data = read_manifest(args.id)
    if not AGENT_ID_PATTERN.fullmatch(args.agent_id):
        raise WorkspaceError(
            "Agent ID must be 1-64 lowercase letters, digits, dot, underscore or hyphen."
        )
    if not args.agent.strip() or not args.task.strip():
        raise WorkspaceError("Agent name and bounded task must not be empty.")
    if any(worker["agentId"] == args.agent_id for worker in data["workers"]):
        raise WorkspaceError(f"Agent ID is already registered: {args.agent_id}")

    worker = repo_details(Path(args.path).expanduser().resolve())
    primary = data["primary"]
    primary_path = Path(primary["path"])
    primary_head = str(git(primary_path, "rev-parse", "HEAD")).strip()
    if primary_head != primary["baseCommit"]:
        raise WorkspaceError(
            "Primary HEAD changed since workspace initialization; initialize a new worktree "
            "registry before assigning workers."
        )
    dirty = primary_external_changes(primary_path, args.id)
    if dirty:
        raise WorkspaceError(
            "Primary workspace has code changes not included in the worker base; use serial "
            "implementation or commit/reinitialize the baseline.\n" + "\n".join(dirty)
        )
    if worker["path"] == primary["path"]:
        raise WorkspaceError("An isolated worker must use a different worktree from the primary workspace.")
    if worker["gitCommonDir"] != primary["gitCommonDir"]:
        raise WorkspaceError("Worker worktree does not belong to the same Git repository as the primary workspace.")
    if worker["path"] not in registered_worktree_paths(primary_path):
        raise WorkspaceError("Worker path is not registered in git worktree list; use a native Git worktree.")
    if worker["head"] != primary["baseCommit"]:
        raise WorkspaceError(
            "Worker does not start from the recorded primary base commit. Check worktree.baseRef=head "
            "and recreate the worker from the current workflow workspace."
        )
    if any(item["path"] == worker["path"] or item["branch"] == worker["branch"] for item in data["workers"]):
        raise WorkspaceError("Worker path or branch is already registered for this work item.")

    record = {
        "agentId": args.agent_id,
        "agent": args.agent.strip(),
        "task": args.task.strip(),
        "path": worker["path"],
        "branch": worker["branch"],
        "baseCommit": worker["head"],
        "status": "ACTIVE",
        "registeredAt": timestamp(),
    }
    data["workers"].append(record)
    write_manifest(path_out, data)
    print(f"Registered {args.agent_id}: {worker['path']} ({worker['branch']})")


def find_worker(data: dict[str, Any], agent_id: str) -> dict[str, Any]:
    for worker in data["workers"]:
        if worker["agentId"] == agent_id:
            return worker
    raise WorkspaceError(f"No workspace registered for agent '{agent_id}'.")


def mark_ready(args: argparse.Namespace) -> None:
    path_out, data = read_manifest(args.id)
    worker = find_worker(data, args.agent_id)
    if worker["status"] != "ACTIVE":
        raise WorkspaceError(f"Worker must be ACTIVE to mark ready; current status is {worker['status']}.")
    if not args.summary.strip():
        raise WorkspaceError("A concise implementation summary is required.")
    worker_path = Path(worker["path"])
    details = repo_details(worker_path)
    if details["head"] != worker["baseCommit"]:
        raise WorkspaceError("Worker created commits; isolated implementation workers must leave changes uncommitted.")
    status = str(git(worker_path, "status", "--short", "--untracked-files=all"))
    tracked = str(git(worker_path, "diff", "--name-only", "--no-renames", worker["baseCommit"], "--"))
    untracked = str(git(worker_path, "ls-files", "--others", "--exclude-standard"))
    changed = sorted(
        {line for line in tracked.splitlines() if line}
        | {line for line in untracked.splitlines() if line}
    )
    if not changed:
        raise WorkspaceError("Worker has no tracked or untracked changes; do not register an empty implementation.")
    worker.update({
        "status": "READY_FOR_REVIEW",
        "readyAt": timestamp(),
        "summary": args.summary.strip(),
        "gitStatus": status.splitlines(),
        "changedFiles": changed,
    })
    write_manifest(path_out, data)
    print(f"{args.agent_id}: READY_FOR_REVIEW ({len(changed)} changed file(s))")
    for filename in changed:
        print(f"  {filename}")


def export_patch(args: argparse.Namespace) -> None:
    path_out, data = read_manifest(args.id)
    worker = find_worker(data, args.agent_id)
    if worker["status"] != "READY_FOR_REVIEW":
        raise WorkspaceError("Only READY_FOR_REVIEW workspaces can be exported.")
    worker_path = Path(worker["path"])
    untracked = [
        line for line in str(git(worker_path, "ls-files", "--others", "--exclude-standard")).splitlines()
        if line
    ]
    if untracked:
        # Intent-to-add exposes new files to git diff without staging their contents.
        git(worker_path, "add", "-N", "--", *untracked)
    patch = git(
        worker_path, "diff", "--binary", "--full-index", worker["baseCommit"], "--", binary=True
    )
    if not patch:
        raise WorkspaceError("Git produced an empty patch for a workspace that reported changes.")

    patch_dir = work_item_dir(args.id) / "workspace-patches"
    patch_dir.mkdir(parents=True, exist_ok=True)
    patch_file = patch_dir / f"{args.agent_id}.patch"
    patch_file.write_bytes(patch)
    patch_hash = hashlib.sha256(patch).hexdigest()
    worker["patchPath"] = patch_file.relative_to(ROOT).as_posix()
    worker["patchSha256"] = patch_hash
    worker["exportedAt"] = timestamp()
    write_manifest(path_out, data)
    print(f"Exported patch: {worker['patchPath']}")
    print(f"SHA-256: {patch_hash}")


def integrate(args: argparse.Namespace) -> None:
    path_out, data = read_manifest(args.id)
    worker = find_worker(data, args.agent_id)
    if worker["status"] != "READY_FOR_REVIEW":
        raise WorkspaceError(f"Worker must be READY_FOR_REVIEW; current status is {worker['status']}.")
    patch_rel = worker.get("patchPath")
    if not patch_rel:
        raise WorkspaceError("Export the worker patch before integration.")
    primary = Path(data["primary"]["path"])
    if str(git(primary, "rev-parse", "HEAD")).strip() != worker["baseCommit"]:
        raise WorkspaceError("Primary HEAD changed since worker creation; this patch is stale. Re-plan or rebase explicitly.")
    patch_file = (ROOT / patch_rel).resolve()
    try:
        patch_file.relative_to(work_item_dir(args.id).resolve())
    except ValueError as exc:
        raise WorkspaceError("Patch path escapes the current work-item directory.") from exc
    if not patch_file.is_file():
        raise WorkspaceError(f"Patch file is missing: {patch_file}")
    patch = patch_file.read_bytes()
    actual_hash = hashlib.sha256(patch).hexdigest()
    if actual_hash != worker.get("patchSha256"):
        raise WorkspaceError("Patch hash mismatch; exported evidence was modified after registration.")

    # The check is non-mutating; only apply after it succeeds.
    git(primary, "apply", "--check", "--binary", str(patch_file))
    git(primary, "apply", "--binary", str(patch_file))
    worker.update({
        "status": "INTEGRATED",
        "integratedAt": timestamp(),
        "integratedBy": args.by.strip(),
        "integrationNote": args.note.strip(),
    })
    write_manifest(path_out, data)
    print(f"Integrated {args.agent_id} into primary workspace {primary}.")
    print("The patch is applied but not committed; run tests and independent reviews in the primary workspace.")


def close_worker(args: argparse.Namespace) -> None:
    path_out, data = read_manifest(args.id)
    worker = find_worker(data, args.agent_id)
    if worker["status"] not in {"ACTIVE", "READY_FOR_REVIEW"}:
        raise WorkspaceError(f"Worker cannot be closed from state {worker['status']}.")
    worker.update({
        "status": args.decision.upper(),
        "closedAt": timestamp(),
        "closedBy": args.by.strip(),
        "closeNote": args.note.strip(),
    })
    write_manifest(path_out, data)
    print(f"{args.agent_id}: {worker['status']}")


def show_status(args: argparse.Namespace) -> None:
    _, data = read_manifest(args.id)
    primary = data["primary"]
    print(f"Work item : {args.id}")
    print(f"Primary   : {primary['path']}")
    print(f"Branch    : {primary['branch']}")
    print(f"Base HEAD : {primary['baseCommit']}")
    if not data["workers"]:
        print("Workers   : none")
        return
    print("Workers   :")
    for worker in data["workers"]:
        print(f"  {worker['agentId']}: {worker['status']} | {worker['branch']} | {worker['path']}")
        print(f"    task: {worker['task']}")
        if worker.get("changedFiles"):
            print(f"    changed files: {', '.join(worker['changedFiles'])}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage Claude Code workspaces for eShop work items.")
    commands = parser.add_subparsers(dest="command", required=True)

    init_parser = commands.add_parser("init", help="Register the current workflow worktree as primary.")
    init_parser.add_argument("--id", required=True)
    init_parser.add_argument("--path", default=".")
    init_parser.set_defaults(handler=initialize)

    register_parser = commands.add_parser("register", help="Register a Claude-created isolated agent worktree.")
    register_parser.add_argument("--id", required=True)
    register_parser.add_argument("--agent-id", required=True)
    register_parser.add_argument("--agent", required=True)
    register_parser.add_argument("--task", required=True)
    register_parser.add_argument("--path", required=True)
    register_parser.set_defaults(handler=register)

    ready_parser = commands.add_parser("ready", help="Capture the worker diff and mark it ready for review.")
    ready_parser.add_argument("--id", required=True)
    ready_parser.add_argument("--agent-id", required=True)
    ready_parser.add_argument("--summary", required=True)
    ready_parser.set_defaults(handler=mark_ready)

    export_parser = commands.add_parser("export", help="Export a hash-verified patch, including new files.")
    export_parser.add_argument("--id", required=True)
    export_parser.add_argument("--agent-id", required=True)
    export_parser.set_defaults(handler=export_patch)

    integrate_parser = commands.add_parser("integrate", help="Apply a reviewed worker patch to the primary workspace.")
    integrate_parser.add_argument("--id", required=True)
    integrate_parser.add_argument("--agent-id", required=True)
    integrate_parser.add_argument("--by", required=True)
    integrate_parser.add_argument("--note", default="")
    integrate_parser.set_defaults(handler=integrate)

    close_parser = commands.add_parser("close", help="Reject or discard an isolated workspace without applying it.")
    close_parser.add_argument("--id", required=True)
    close_parser.add_argument("--agent-id", required=True)
    close_parser.add_argument("--decision", required=True, choices=("rejected", "discarded"))
    close_parser.add_argument("--by", required=True)
    close_parser.add_argument("--note", default="")
    close_parser.set_defaults(handler=close_worker)

    status_parser = commands.add_parser("status", help="Show primary and worker workspace assignments.")
    status_parser.add_argument("--id", required=True)
    status_parser.set_defaults(handler=show_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if hasattr(args, "by") and not args.by.strip():
            raise WorkspaceError("Actor identifier (--by) cannot be empty.")
        args.handler(args)
        return 0
    except WorkspaceError as exc:
        print(f"workspace error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"I/O error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
