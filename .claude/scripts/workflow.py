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

COMMON_TEMPLATES = (
    "plan.md",
    "implementation-summary.md",
    "test-results.md",
    "code-review.md",
    "security-review.md",
    "final-report.md",
)

WORKFLOWS: dict[str, dict[str, Any]] = {
    "feature-development": {
        "description": "Deliver a feature through requirements, architecture, planning, implementation and independent validation.",
        "transitions": {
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
        },
        "templates": (
            "requirements.md", "architecture.md", *COMMON_TEMPLATES,
        ),
        "required": {
            "REQUIREMENTS_ANALYSIS": ("requirements.md",),
            "ARCHITECTURE_DESIGN": ("architecture.md",),
            "PLANNING": ("plan.md",),
            "IMPLEMENTATION": ("implementation-summary.md",),
            "FINAL_APPROVAL": ("final-report.md",),
        },
        "approvals": {
            "requirements": {"state": "REQUIREMENTS_APPROVAL", "artifacts": ("requirements.md",), "return_state": "REQUIREMENTS_ANALYSIS"},
            "architecture": {"state": "ARCHITECTURE_APPROVAL", "artifacts": ("architecture.md",), "return_state": "ARCHITECTURE_DESIGN"},
            "plan": {"state": "PLAN_APPROVAL", "artifacts": ("plan.md",), "return_state": "PLANNING"},
            "release": {"state": "FINAL_APPROVAL", "artifacts": ("final-report.md",), "return_state": "IMPLEMENTATION"},
        },
        "gates": {"TESTING": "test-results.md", "CODE_REVIEW": "code-review.md", "SECURITY_REVIEW": "security-review.md"},
        "rework_state": "IMPLEMENTATION",
        "rework_artifacts": ("test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        "invalidate_on_reject": {
            "requirements": ("architecture.md", "plan.md", "implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "architecture": ("plan.md", "implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "plan": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "release": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        },
        "invalidate_approvals": {
            "requirements": ("architecture", "plan", "release"),
            "architecture": ("plan", "release"),
            "plan": ("release",),
            "release": (),
        },
    },
    "autonomous-feature-development": {
        "description": "Autonomously deliver a bounded feature through specialist authors, independent validators, and bounded remediation.",
        "transitions": {
            "INTAKE": "REQUIREMENTS_ANALYSIS",
            "REQUIREMENTS_ANALYSIS": "REQUIREMENTS_VALIDATION",
            "REQUIREMENTS_VALIDATION": "ARCHITECTURE_DESIGN",
            "ARCHITECTURE_DESIGN": "ARCHITECTURE_VALIDATION",
            "ARCHITECTURE_VALIDATION": "PLANNING",
            "PLANNING": "PLAN_VALIDATION",
            "PLAN_VALIDATION": "IMPLEMENTATION",
            "IMPLEMENTATION": "TESTING",
            "TESTING": "CODE_REVIEW",
            "CODE_REVIEW": "SECURITY_REVIEW",
            "SECURITY_REVIEW": "FINAL_AUDIT",
            "FINAL_AUDIT": "COMPLETED",
        },
        "templates": (
            "requirements.md", "requirements-review.md",
            "architecture.md", "architecture-review.md",
            "plan.md", "plan-review.md",
            *COMMON_TEMPLATES, "delivery-audit.md",
        ),
        "required": {
            "REQUIREMENTS_ANALYSIS": ("requirements.md",),
            "ARCHITECTURE_DESIGN": ("architecture.md",),
            "PLANNING": ("plan.md",),
            "IMPLEMENTATION": ("implementation-summary.md",),
            "FINAL_AUDIT": ("final-report.md",),
        },
        "approvals": {},
        "gates": {
            "REQUIREMENTS_VALIDATION": {
                "artifact": "requirements-review.md",
                "pass_state": "ARCHITECTURE_DESIGN",
                "fail_state": "REQUIREMENTS_ANALYSIS",
                "reset_artifacts": (
                    "requirements-review.md", "architecture.md", "architecture-review.md",
                    "plan.md", "plan-review.md", "implementation-summary.md",
                    "test-results.md", "code-review.md", "security-review.md",
                    "final-report.md", "delivery-audit.md",
                ),
            },
            "ARCHITECTURE_VALIDATION": {
                "artifact": "architecture-review.md",
                "pass_state": "PLANNING",
                "fail_state": "ARCHITECTURE_DESIGN",
                "reset_artifacts": (
                    "architecture-review.md", "plan.md", "plan-review.md",
                    "implementation-summary.md", "test-results.md", "code-review.md",
                    "security-review.md", "final-report.md", "delivery-audit.md",
                ),
            },
            "PLAN_VALIDATION": {
                "artifact": "plan-review.md",
                "pass_state": "IMPLEMENTATION",
                "fail_state": "PLANNING",
                "reset_artifacts": (
                    "plan-review.md", "implementation-summary.md", "test-results.md",
                    "code-review.md", "security-review.md", "final-report.md",
                    "delivery-audit.md",
                ),
            },
            "TESTING": {
                "artifact": "test-results.md",
                "pass_state": "CODE_REVIEW",
                "fail_state": "IMPLEMENTATION",
                "reset_artifacts": (
                    "test-results.md", "code-review.md", "security-review.md",
                    "final-report.md", "delivery-audit.md",
                ),
            },
            "CODE_REVIEW": {
                "artifact": "code-review.md",
                "pass_state": "SECURITY_REVIEW",
                "fail_state": "IMPLEMENTATION",
                "reset_artifacts": (
                    "test-results.md", "code-review.md", "security-review.md",
                    "final-report.md", "delivery-audit.md",
                ),
            },
            "SECURITY_REVIEW": {
                "artifact": "security-review.md",
                "pass_state": "FINAL_AUDIT",
                "fail_state": "IMPLEMENTATION",
                "reset_artifacts": (
                    "test-results.md", "code-review.md", "security-review.md",
                    "final-report.md", "delivery-audit.md",
                ),
            },
            "FINAL_AUDIT": {
                "artifact": "delivery-audit.md",
                "pass_state": "COMPLETED",
                "fail_state": "IMPLEMENTATION",
                "reset_artifacts": (
                    "test-results.md", "code-review.md", "security-review.md",
                    "final-report.md", "delivery-audit.md",
                ),
            },
        },
        "rework_state": "IMPLEMENTATION",
        "rework_artifacts": (
            "test-results.md", "code-review.md", "security-review.md",
            "final-report.md", "delivery-audit.md",
        ),
    },
    "bug-fix": {
        "description": "Triage a defect, establish root cause, plan a minimal fix and prove the regression is covered.",
        "transitions": {
            "INTAKE": "TRIAGE",
            "TRIAGE": "ROOT_CAUSE_ANALYSIS",
            "ROOT_CAUSE_ANALYSIS": "FIX_PLANNING",
            "FIX_PLANNING": "PLAN_APPROVAL",
            "PLAN_APPROVAL": "IMPLEMENTATION",
            "IMPLEMENTATION": "TESTING",
            "TESTING": "CODE_REVIEW",
            "CODE_REVIEW": "SECURITY_REVIEW",
            "SECURITY_REVIEW": "FINAL_APPROVAL",
            "FINAL_APPROVAL": "COMPLETED",
        },
        "templates": ("triage.md", "root-cause.md", *COMMON_TEMPLATES),
        "required": {
            "TRIAGE": ("triage.md",),
            "ROOT_CAUSE_ANALYSIS": ("root-cause.md",),
            "FIX_PLANNING": ("plan.md",),
            "IMPLEMENTATION": ("implementation-summary.md",),
            "FINAL_APPROVAL": ("final-report.md",),
        },
        "approvals": {
            "plan": {"state": "PLAN_APPROVAL", "artifacts": ("plan.md",), "return_state": "FIX_PLANNING"},
            "release": {"state": "FINAL_APPROVAL", "artifacts": ("final-report.md",), "return_state": "IMPLEMENTATION"},
        },
        "gates": {"TESTING": "test-results.md", "CODE_REVIEW": "code-review.md", "SECURITY_REVIEW": "security-review.md"},
        "rework_state": "IMPLEMENTATION",
        "rework_artifacts": ("test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        "invalidate_on_reject": {
            "plan": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "release": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        },
        "invalidate_approvals": {"plan": ("release",), "release": ()},
    },
    "refactoring": {
        "description": "Improve internal structure while proving observable behavior remains unchanged.",
        "transitions": {
            "INTAKE": "BASELINE_ASSESSMENT",
            "BASELINE_ASSESSMENT": "REFACTOR_DESIGN",
            "REFACTOR_DESIGN": "DESIGN_APPROVAL",
            "DESIGN_APPROVAL": "PLANNING",
            "PLANNING": "PLAN_APPROVAL",
            "PLAN_APPROVAL": "IMPLEMENTATION",
            "IMPLEMENTATION": "REGRESSION_TESTING",
            "REGRESSION_TESTING": "CODE_REVIEW",
            "CODE_REVIEW": "SECURITY_REVIEW",
            "SECURITY_REVIEW": "FINAL_APPROVAL",
            "FINAL_APPROVAL": "COMPLETED",
        },
        "templates": ("baseline.md", "architecture.md", *COMMON_TEMPLATES),
        "required": {
            "BASELINE_ASSESSMENT": ("baseline.md",),
            "REFACTOR_DESIGN": ("architecture.md",),
            "PLANNING": ("plan.md",),
            "IMPLEMENTATION": ("implementation-summary.md",),
            "FINAL_APPROVAL": ("final-report.md",),
        },
        "approvals": {
            "architecture": {"state": "DESIGN_APPROVAL", "artifacts": ("architecture.md",), "return_state": "REFACTOR_DESIGN"},
            "plan": {"state": "PLAN_APPROVAL", "artifacts": ("plan.md",), "return_state": "PLANNING"},
            "release": {"state": "FINAL_APPROVAL", "artifacts": ("final-report.md",), "return_state": "IMPLEMENTATION"},
        },
        "gates": {"REGRESSION_TESTING": "test-results.md", "CODE_REVIEW": "code-review.md", "SECURITY_REVIEW": "security-review.md"},
        "rework_state": "IMPLEMENTATION",
        "rework_artifacts": ("test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        "invalidate_on_reject": {
            "architecture": ("plan.md", "implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "plan": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
            "release": ("implementation-summary.md", "test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        },
        "invalidate_approvals": {"architecture": ("plan", "release"), "plan": ("release",), "release": ()},
    },
    "architecture-change": {
        "description": "Assess an architecture change, approve its ADR, plan migration and validate implementation.",
        "transitions": {
            "INTAKE": "ARCHITECTURE_ASSESSMENT",
            "ARCHITECTURE_ASSESSMENT": "ADR_DRAFT",
            "ADR_DRAFT": "ARCHITECTURE_APPROVAL",
            "ARCHITECTURE_APPROVAL": "MIGRATION_PLANNING",
            "MIGRATION_PLANNING": "PLAN_APPROVAL",
            "PLAN_APPROVAL": "IMPLEMENTATION",
            "IMPLEMENTATION": "VALIDATION",
            "VALIDATION": "SECURITY_REVIEW",
            "SECURITY_REVIEW": "CODE_REVIEW",
            "CODE_REVIEW": "FINAL_APPROVAL",
            "FINAL_APPROVAL": "COMPLETED",
        },
        "templates": ("architecture-assessment.md", "architecture.md", "adr.md", *COMMON_TEMPLATES),
        "required": {
            "ARCHITECTURE_ASSESSMENT": ("architecture-assessment.md",),
            "ADR_DRAFT": ("architecture.md", "adr.md"),
            "MIGRATION_PLANNING": ("plan.md",),
            "IMPLEMENTATION": ("implementation-summary.md",),
            "FINAL_APPROVAL": ("final-report.md",),
        },
        "approvals": {
            "architecture": {"state": "ARCHITECTURE_APPROVAL", "artifacts": ("architecture.md", "adr.md"), "return_state": "ADR_DRAFT"},
            "plan": {"state": "PLAN_APPROVAL", "artifacts": ("plan.md",), "return_state": "MIGRATION_PLANNING"},
            "release": {"state": "FINAL_APPROVAL", "artifacts": ("final-report.md",), "return_state": "IMPLEMENTATION"},
        },
        "gates": {"VALIDATION": "test-results.md", "SECURITY_REVIEW": "security-review.md", "CODE_REVIEW": "code-review.md"},
        "rework_state": "IMPLEMENTATION",
        "rework_artifacts": ("test-results.md", "code-review.md", "security-review.md", "final-report.md"),
        "invalidate_on_reject": {
            "architecture": ("plan.md", "implementation-summary.md", "test-results.md", "security-review.md", "code-review.md", "final-report.md"),
            "plan": ("implementation-summary.md", "test-results.md", "security-review.md", "code-review.md", "final-report.md"),
            "release": ("implementation-summary.md", "test-results.md", "security-review.md", "code-review.md", "final-report.md"),
        },
        "invalidate_approvals": {"architecture": ("plan", "release"), "plan": ("release",), "release": ()},
    },
}

class WorkflowError(Exception):
    """Expected workflow validation or state error."""


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_id(work_item_id: str) -> str:
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?", work_item_id):
        raise WorkflowError("Work-item ID must be 1-60 lowercase letters, digits, or hyphens.")
    return work_item_id


def get_workflow(name: str) -> dict[str, Any]:
    try:
        return WORKFLOWS[name]
    except KeyError as exc:
        raise WorkflowError(f"Unknown workflow type: {name}") from exc


def definition_for_state(data: dict[str, Any]) -> dict[str, Any]:
    return get_workflow(data.get("workflowType", "feature-development"))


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
    definition_for_state(data)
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
    workflow_name = getattr(args, "workflow", "feature-development")
    definition = get_workflow(workflow_name)
    directory.mkdir(parents=True, exist_ok=False)
    try:
        for filename in definition["templates"]:
            source_path = TEMPLATES_DIR / filename
            if not source_path.is_file():
                raise WorkflowError(f"Required template not found: {source_path.relative_to(ROOT)}")
            (directory / filename).write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")

        description = args.description.strip() or args.title.strip()
        request = (
            f"# Work Item: {args.title.strip()}\n\n"
            f"- ID: {args.id}\n"
            f"- Workflow: {workflow_name}\n"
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
            "workflowType": workflow_name,
            "createdAt": timestamp(),
            "updatedAt": timestamp(),
            "state": "INTAKE",
            "approvals": {},
            "history": [],
        }
        add_history(data, "initialized", "", "INTAKE", f"Work item created for {workflow_name}.")
        write_state(directory, data)
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise
    print(f"Initialized {args.id}: {directory.relative_to(ROOT)}")
    print(f"Workflow: {workflow_name}")
    print("Current state: INTAKE")


def show_status(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    data = read_state(directory)
    print(f"Work item : {data['id']}")
    print(f"Title     : {data['title']}")
    print(f"Workflow  : {data.get('workflowType', 'feature-development')}")
    print(f"State     : {data['state']}")
    print(f"Updated   : {data['updatedAt']}")
    print("Approvals :")
    for stage, approval in data.get("approvals", {}).items():
        print(f"  {stage}: {approval['decision']} by {approval['by']} at {approval['at']}")
    if not data.get("approvals"):
        print("  none")
    print(f"History   : {len(data.get('history', []))} event(s)")
    print(f"Artifacts : {directory.relative_to(ROOT)}")


def approve(args: argparse.Namespace) -> None:
    directory = work_item_dir(args.id)
    data = read_state(directory)
    definition = definition_for_state(data)
    if args.stage not in definition["approvals"]:
        raise WorkflowError(f"Approval stage '{args.stage}' is not defined for {data['workflowType']}.")
    stage = definition["approvals"][args.stage]
    current = data["state"]
    if current != stage["state"]:
        raise WorkflowError(
            f"Cannot record {args.stage} approval while state is {current}; expected {stage['state']}."
        )
    if not args.by.strip():
        raise WorkflowError("The human approver identifier cannot be empty.")

    hashes = {}
    for filename in stage["artifacts"]:
        content = validate_artifact(directory, filename)
        hashes[filename] = hashlib.sha256(content.encode("utf-8")).hexdigest()
    record = {
        "decision": args.decision,
        "by": args.by.strip(),
        "at": timestamp(),
        "note": args.note.strip(),
        "artifacts": hashes,
    }
    data.setdefault("approvals", {})[args.stage] = record
    if args.decision == "reject":
        artifacts_to_reset = definition["invalidate_on_reject"][args.stage]
        archive_and_reset_artifacts(directory, artifacts_to_reset, f"{args.stage}-rejected")
        for downstream_stage in definition["invalidate_approvals"].get(args.stage, ()):
            previous = data.get("approvals", {}).get(downstream_stage)
            if previous and previous.get("decision") == "approve":
                previous["decision"] = "invalidated"
                previous["invalidatedAt"] = timestamp()
                previous["note"] = (
                    previous.get("note", "") + f" Invalidated by rejected {args.stage} approval."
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
    definition = definition_for_state(data)
    transitions = definition["transitions"]
    current = data["state"]
    if current not in transitions:
        raise WorkflowError(f"{current} is a terminal state; there is no next transition.")

    approval_stage = next(
        (name for name, approval in definition["approvals"].items() if approval["state"] == current),
        None,
    )
    if approval_stage:
        approval = data.get("approvals", {}).get(approval_stage)
        if not approval or approval.get("decision") != "approve":
            raise WorkflowError(
                f"Human approval is required for {approval_stage}. Record it with the approve command first."
            )
        current_hashes = {}
        for filename in definition["approvals"][approval_stage]["artifacts"]:
            artifact_content = validate_artifact(directory, filename)
            current_hashes[filename] = hashlib.sha256(artifact_content.encode("utf-8")).hexdigest()
        if current_hashes != approval.get("artifacts"):
            raise WorkflowError("An approved artifact changed after approval; obtain approval again.")

    for filename in definition["required"].get(current, ()):
        validate_artifact(directory, filename)

    gate_definition = definition["gates"].get(current)
    if gate_definition:
        # Legacy workflows use a string artifact name and one shared rework path.
        # Autonomous workflows use explicit pass/fail states and stage-specific invalidation.
        if isinstance(gate_definition, str):
            gate_artifact = gate_definition
            pass_state = transitions[current]
            fail_state = definition["rework_state"]
            reset_artifacts = definition["rework_artifacts"]
        else:
            gate_artifact = gate_definition["artifact"]
            pass_state = gate_definition["pass_state"]
            fail_state = gate_definition["fail_state"]
            reset_artifacts = gate_definition["reset_artifacts"]

        result = validate_result_artifact(directory, gate_artifact)
        if result == "FAIL":
            archive_and_reset_artifacts(directory, reset_artifacts, f"{current.lower()}-failed")
            data["state"] = fail_state
            add_history(
                data, f"{current.lower()}_failed", current, fail_state,
                f"{gate_artifact} reported FAIL. Prior evidence was archived; the owning phase must remediate and rerun affected gates.",
            )
            data["updatedAt"] = timestamp()
            write_state(directory, data)
            print(f"{gate_artifact} reports FAIL; returned to {fail_state}.")
            return
        next_state = pass_state
    else:
        next_state = transitions[current]
    data["state"] = next_state
    add_history(data, "advanced", current, next_state, args.note.strip())
    data["updatedAt"] = timestamp()
    write_state(directory, data)
    print(f"{current} -> {next_state}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage eShop's workflow-driven SDLC.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new workflow work item.")
    init_parser.add_argument("--id", required=True, help="Unique kebab-case work-item ID.")
    init_parser.add_argument("--title", required=True, help="Short work-item title.")
    init_parser.add_argument("--description", default="", help="Original request.")
    init_parser.add_argument("--workflow", choices=tuple(WORKFLOWS), default="feature-development")
    init_parser.set_defaults(handler=init_work_item)

    status_parser = subparsers.add_parser("status", help="Show the current workflow state.")
    status_parser.add_argument("--id", required=True)
    status_parser.set_defaults(handler=show_status)

    advance_parser = subparsers.add_parser("advance", help="Validate and advance one state.")
    advance_parser.add_argument("--id", required=True)
    advance_parser.add_argument("--note", default="", help="Optional transition note.")
    advance_parser.set_defaults(handler=advance)

    all_approval_stages = sorted({stage for definition in WORKFLOWS.values() for stage in definition["approvals"]})
    approve_parser = subparsers.add_parser("approve", help="Record a human approval or rejection.")
    approve_parser.add_argument("--id", required=True)
    approve_parser.add_argument("--stage", required=True, choices=all_approval_stages)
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
