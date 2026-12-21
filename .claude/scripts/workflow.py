#!/usr/bin/env python3
"""Deterministic, standard-library workflow state manager for eShop."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_DIR = ROOT / ".claude"
WORK_ITEMS_DIR = CLAUDE_DIR / "work-items"
TEMPLATES_DIR = CLAUDE_DIR / "templates"
SCHEMA_VERSION = 1

TRANSITIONS = {
    "INTAKE": "REQUIREMENTS_ANALYSIS",
    "REQUIREMENTS_ANALYSIS": "REQUIREMENTS_APPROVAL",
    "REQUIREMENTS_APPROVAL": "ARCHITECTURE_DESIGN",
    "ARCHITECTURE_DESIGN": "ARCHITECTURE_APPROVAL",
    "ARCHITECTURE_APPROVAL": "PLANNING",
    "PLANNING": "PLAN_APPROVAL",
    "PLAN_APPROVAL": "IMPLEMENTATION",
    "IMPLEMENTATION": "TESTING",
    "TESTING": "CODE_REVIEW",
    "CODE_REVIEW": "SECURITY_REVIEW",
    "SECURITY_REVIEW": "FINAL_APPROVAL",
    "FINAL_APPROVAL": "COMPLETED",
}

APPROVALS = {
    "requirements": {
        "state": "REQUIREMENTS_APPROVAL",
        "artifact": "requirements.md",
        "return_state": "REQUIREMENTS_ANALYSIS",
    },
    "architecture": {
        "state": "ARCHITECTURE_APPROVAL",
        "artifact": "architecture.md",
        "return_state": "ARCHITECTURE_DESIGN",
    },
    "plan": {
        "state": "PLAN_APPROVAL",
        "artifact": "plan.md",
        "return_state": "PLANNING",
    },
    "release": {
        "state": "FINAL_APPROVAL",
        "artifact": "final-report.md",
        "return_state": "IMPLEMENTATION",
    },
}

GATE_ARTIFACTS = {
    "TESTING": "test-results.md",
    "CODE_REVIEW": "code-review.md",
    "SECURITY_REVIEW": "security-review.md",
}

INVALIDATION_ON_REJECT = {
    "requirements": (
        "architecture.md", "plan.md", "implementation-summary.md",
        "test-results.md", "code-review.md", "security-review.md", "final-report.md",
    ),
    "architecture": (
        "plan.md", "implementation-summary.md", "test-results.md",
        "code-review.md", "security-review.md", "final-report.md",
    ),
    "plan": (
        "implementation-summary.md", "test-results.md",
        "code-review.md", "security-review.md", "final-report.md",
    ),
    "release": (
        "implementation-summary.md", "test-results.md",
        "code-review.md", "security-review.md", "final-report.md",
    ),
}

APPROVALS_INVALIDATED_BY_REJECTION = {
    "requirements": ("architecture", "plan", "release"),
    "architecture": ("plan", "release"),
    "plan": ("release",),
    "release": (),
}


class WorkflowError(Exception):
    """Expected workflow validation or state error."""


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_id(work_item_id: str) -> str:
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?", work_item_id):
        raise WorkflowError("Work-item ID must be 1-60 lowercase letters, digits, or hyphens.")
    return work_item_id


def work_item_dir(work_item_id: str) -> Path:
    return WORK_ITEMS_DIR / validate_id(work_item_id)


def state_path(directory: Path) -> Path:
    return directory / "workflow.json"


def read_state(directory: Path) -> dict[str, Any]:
    path = state_path(directory)
    if not path.is_file():
        raise WorkflowError(f"No workflow.json found in {directory}. Initialize the work item first.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkflowError(f"Cannot read workflow state: {exc}") from exc
    if data.get("schemaVersion") != SCHEMA_VERSION:
        raise WorkflowError(f"Unsupported workflow schema version: {data.get('schemaVersion')!r}")
    return data


def write_state(directory: Path, data: dict[str, Any]) -> None:
    path = state_path(directory)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def add_history(data: dict[str, Any], event: str, from_state: str, to_state: str, note: str = "") -> None:
    data.setdefault("history", []).append({
        "at": timestamp(),
        "event": event,
        "from": from_state,
        "to": to_state,
        "note": note,
    })


def validate_artifact(directory: Path, filename: str) -> str:
    path = directory / filename
    if not path.is_file():
        raise WorkflowError(f"Required artifact is missing: {path.relative_to(ROOT)}")
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise WorkflowError(f"Required artifact is empty: {path.relative_to(ROOT)}")
    template = TEMPLATES_DIR / filename
    if template.is_file() and content == template.read_text(encoding="utf-8").strip():
        raise WorkflowError(f"Artifact is still the untouched template: {path.relative_to(ROOT)}")
    lowered = content.lower()
    unresolved = ("{{", "}}", "tbd", "todo: fill", "[replace", "not_run")
    if any(marker in lowered for marker in unresolved):
        raise WorkflowError(f"Artifact still contains a placeholder: {path.relative_to(ROOT)}")
    return content


def validate_result_artifact(directory: Path, filename: str) -> str:
    content = validate_artifact(directory, filename)
    first_line = content.splitlines()[0].strip()
    if first_line not in ("Result: PASS", "Result: FAIL"):
        raise WorkflowError(
            f"{filename} must start with exactly 'Result: PASS' or 'Result: FAIL'. "
            f"Found: {first_line!r}"
        )
    return first_line.split(":", 1)[1].strip()


def archive_and_reset_artifacts(directory: Path, filenames: tuple[str, ...], reason: str) -> None:
    """Preserve prior evidence, then restore downstream artifacts to clean templates."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    archive_dir = directory / "evidence-history" / f"{stamp}-{reason}"
    archive_dir.mkdir(parents=True, exist_ok=True)

    for filename in filenames:
        source = directory / filename
        template = TEMPLATES_DIR / filename
        if not template.is_file():
            raise WorkflowError(f"Required template not found: {template.relative_to(ROOT)}")
        if source.is_file():
            shutil.copy2(source, archive_dir / filename)
        shutil.copy2(template, source)


def init_work_item(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    if directory.exists():
        raise WorkflowError(f"Work item already exists: {directory.relative_to(ROOT)}")
    directory.mkdir(parents=True, exist_ok=False)

    template_map = (
        "requirements.md",
        "architecture.md",
        "plan.md",
        "implementation-summary.md",
        "test-results.md",
        "code-review.md",
        "security-review.md",
        "final-report.md",
    )
    try:
        for filename in template_map:
            source_path = TEMPLATES_DIR / filename
            if not source_path.is_file():
                raise WorkflowError(f"Required template not found: {source_path.relative_to(ROOT)}")
            (directory / filename).write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")

        description = args.description.strip() or args.title.strip()
        request = (
            f"# Work Item: {args.title.strip()}\n\n"
            f"- ID: {args.id}\n"
            f"- Created: {timestamp()}\n"
            "- Initial state: INTAKE\n\n"
            "## Request\n\n"
            f"{description}\n"
        )
        (directory / "request.md").write_text(request, encoding="utf-8")

        data = {
            "schemaVersion": SCHEMA_VERSION,
            "id": args.id,
            "title": args.title.strip(),
            "description": description,
            "createdAt": timestamp(),
            "updatedAt": timestamp(),
            "state": "INTAKE",
            "approvals": {},
            "history": [],
        }
        add_history(data, "initialized", "", "INTAKE", "Work item created.")
        write_state(directory, data)
    except Exception:
        import shutil
        shutil.rmtree(directory, ignore_errors=True)
        raise

    print(f"Initialized {args.id}: {directory.relative_to(ROOT)}")
    print("Current state: INTAKE")


def show_status(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    data = read_state(directory)
    print(f"Work item : {data['id']}")
    print(f"Title     : {data['title']}")
    print(f"State     : {data['state']}")
    print(f"Updated   : {data['updatedAt']}")
    print("Approvals :")
    for stage in ("requirements", "architecture", "plan", "release"):
        approval = data.get("approvals", {}).get(stage)
        if approval:
            print(f"  {stage}: {approval['decision']} by {approval['by']} at {approval['at']}")
        else:
            print(f"  {stage}: not recorded")
    print(f"History   : {len(data.get('history', []))} event(s)")
    print(f"Artifacts : {directory.relative_to(ROOT)}")


def approve(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    data = read_state(directory)
    stage = APPROVALS[args.stage]
    current = data["state"]
    if current != stage["state"]:
        raise WorkflowError(
            f"Cannot record {args.stage} approval while state is {current}; expected {stage['state']}."
        )
    content = validate_artifact(directory, stage["artifact"])
    record = {
        "decision": args.decision,
        "by": args.by.strip(),
        "at": timestamp(),
        "note": args.note.strip(),
        "artifact": stage["artifact"],
        "artifactSha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
    }
    data.setdefault("approvals", {})[args.stage] = record
    if args.decision == "reject":
        archive_and_reset_artifacts(directory, INVALIDATION_ON_REJECT[args.stage], f"{args.stage}-rejected")
        for downstream_stage in APPROVALS_INVALIDATED_BY_REJECTION[args.stage]:
            previous_approval = data.get("approvals", {}).get(downstream_stage)
            if previous_approval and previous_approval.get("decision") == "approve":
                previous_approval["decision"] = "invalidated"
                previous_approval["invalidatedAt"] = timestamp()
                previous_approval["note"] = (
                    previous_approval.get("note", "") + " Invalidated by rejected "
                    + args.stage + " approval."
                ).strip()
        data["state"] = stage["return_state"]
        add_history(data, f"{args.stage}_rejected", current, data["state"], args.note.strip())
    else:
        add_history(data, f"{args.stage}_approved", current, current, args.note.strip())
    data["updatedAt"] = timestamp()
    write_state(directory, data)
    print(f"Recorded {args.decision} decision for {args.stage} by {args.by}.")
    print(f"Current state: {data['state']}")


def advance(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    data = read_state(directory)
    current = data["state"]
    if current not in TRANSITIONS:
        raise WorkflowError(f"{current} is a terminal state; there is no next transition.")

    if current in ("REQUIREMENTS_APPROVAL", "ARCHITECTURE_APPROVAL", "PLAN_APPROVAL", "FINAL_APPROVAL"):
        stage_name = {
            "REQUIREMENTS_APPROVAL": "requirements",
            "ARCHITECTURE_APPROVAL": "architecture",
            "PLAN_APPROVAL": "plan",
            "FINAL_APPROVAL": "release",
        }[current]
        approval = data.get("approvals", {}).get(stage_name)
        if not approval or approval.get("decision") != "approve":
            raise WorkflowError(
                f"Human approval is required for {stage_name}. Record it with the approve command first."
            )
        artifact = APPROVALS[stage_name]["artifact"]
        current_content = validate_artifact(directory, artifact)
        current_sha = hashlib.sha256(current_content.encode("utf-8")).hexdigest()
        if current_sha != approval.get("artifactSha256"):
            raise WorkflowError(f"{artifact} changed after approval; obtain approval again.")

    required_by_state = {
        "REQUIREMENTS_ANALYSIS": "requirements.md",
        "ARCHITECTURE_DESIGN": "architecture.md",
        "PLANNING": "plan.md",
        "IMPLEMENTATION": "implementation-summary.md",
        "FINAL_APPROVAL": "final-report.md",
    }
    if current in required_by_state:
        validate_artifact(directory, required_by_state[current])

    if current in GATE_ARTIFACTS:
        filename = GATE_ARTIFACTS[current]
        result = validate_result_artifact(directory, filename)
        if result == "FAIL":
            archive_and_reset_artifacts(
                directory,
                ("test-results.md", "code-review.md", "security-review.md", "final-report.md"),
                f"{current.lower()}-failed",
            )
            data["state"] = "IMPLEMENTATION"
            add_history(data, f"{current.lower()}_failed", current, "IMPLEMENTATION",
                        f"{filename} reported FAIL. Prior gate evidence was archived; rerun all gates after remediation.")
            data["updatedAt"] = timestamp()
            write_state(directory, data)
            print(f"{filename} reports FAIL; returned to IMPLEMENTATION.")
            return

    next_state = TRANSITIONS[current]
    data["state"] = next_state
    add_history(data, "advanced", current, next_state, args.note.strip())
    data["updatedAt"] = timestamp()
    write_state(directory, data)
    print(f"{current} -> {next_state}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the eShop workflow-driven SDLC state machine.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new workflow work item.")
    init_parser.add_argument("--id", required=True, help="Unique kebab-case work-item ID.")
    init_parser.add_argument("--title", required=True, help="Short feature title.")
    init_parser.add_argument("--description", default="", help="Original feature request.")
    init_parser.set_defaults(handler=init_work_item)

    status_parser = subparsers.add_parser("status", help="Show the current workflow state.")
    status_parser.add_argument("--id", required=True)
    status_parser.set_defaults(handler=show_status)

    advance_parser = subparsers.add_parser("advance", help="Validate and advance one state.")
    advance_parser.add_argument("--id", required=True)
    advance_parser.add_argument("--note", default="", help="Optional transition note.")
    advance_parser.set_defaults(handler=advance)

    approve_parser = subparsers.add_parser("approve", help="Record a human approval or rejection.")
    approve_parser.add_argument("--id", required=True)
    approve_parser.add_argument("--stage", required=True, choices=tuple(APPROVALS))
    approve_parser.add_argument("--decision", required=True, choices=("approve", "reject"))
    approve_parser.add_argument("--by", required=True, help="Name or identifier of the human approver.")
    approve_parser.add_argument("--note", default="", help="Decision context or requested changes.")
    approve_parser.set_defaults(handler=approve)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        args.handler(args)
        return 0
    except WorkflowError as exc:
        print(f"workflow error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"I/O error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
