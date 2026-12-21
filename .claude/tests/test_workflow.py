"""Unit tests for the eShop workflow CLI using only Python's standard library."""

import argparse
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "workflow.py"
SPEC = importlib.util.spec_from_file_location("eshop_workflow", SOURCE)
workflow = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(workflow)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workflow_dir = self.root / ".claude"
        self.items_dir = self.workflow_dir / "work-items"
        self.items_dir.mkdir(parents=True)
        workflow.ROOT = self.root
        workflow.WORK_ITEMS_DIR = self.items_dir
        workflow.TEMPLATES_DIR = SOURCE.parents[1] / "templates"
        self.work_id = "test-feature"
        workflow.init_work_item(argparse.Namespace(
            id=self.work_id,
            title="Test feature",
            description="A test feature request",
        ))

    def tearDown(self):
        self.temp.cleanup()

    @property
    def item_dir(self):
        return self.items_dir / self.work_id

    def advance(self):
        workflow.advance(argparse.Namespace(id=self.work_id, note="unit test"))

    def write(self, name, content):
        (self.item_dir / name).write_text(content, encoding="utf-8")

    def state(self):
        return workflow.read_state(self.item_dir)

    def test_workflow_definitions_and_registry_are_consistent(self):
        for workflow_name, definition in workflow.WORKFLOWS.items():
            transitions = definition["transitions"]
            state = "INTAKE"
            visited = []
            while state in transitions:
                self.assertNotIn(state, visited, f"Cycle in {workflow_name} at {state}")
                visited.append(state)
                state = transitions[state]
            self.assertEqual(state, "COMPLETED", workflow_name)
            self.assertEqual(set(visited), set(transitions), workflow_name)

            for approval in definition["approvals"].values():
                self.assertIn(approval["state"], transitions)
                self.assertIn(approval["return_state"], transitions)
                for artifact in approval["artifacts"]:
                    self.assertIn(artifact, definition["templates"])
            for state_name, gate in definition["gates"].items():
                self.assertIn(state_name, transitions)
                artifact = gate["artifact"] if isinstance(gate, dict) else gate
                self.assertIn(artifact, definition["templates"])
                if isinstance(gate, dict):
                    self.assertIn(gate["pass_state"], set(transitions.values()) | {"COMPLETED"})
                    self.assertIn(gate["fail_state"], transitions)
                    for reset_artifact in gate["reset_artifacts"]:
                        self.assertIn(reset_artifact, definition["templates"])
            for required_artifacts in definition["required"].values():
                for artifact in required_artifacts:
                    self.assertIn(artifact, definition["templates"])

        repository_root = SOURCE.parents[2]
        registry_path = SOURCE.parents[1] / "registry" / "registry.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        registered_workflows = {item["name"] for item in registry["workflows"]}
        registered_workflows.update(
            item["engineWorkflow"] for item in registry.get("orchestrators", [])
        )
        self.assertEqual(registered_workflows, set(workflow.WORKFLOWS))

        for collection in ("agents", "workflows"):
            for item in registry[collection]:
                self.assertTrue(
                    (repository_root / item["path"]).is_file(),
                    f"Missing registry path: {item['path']}",
                )
                if collection == "workflows":
                    self.assertTrue(
                        (repository_root / item["skill"]).is_file(),
                        f"Missing skill path: {item['skill']}",
                    )

        registered_agents = {item["name"] for item in registry["agents"]}
        for orchestrator in registry.get("orchestrators", []):
            self.assertTrue((repository_root / orchestrator["path"]).is_file())
            self.assertTrue((repository_root / orchestrator["definition"]).is_file())
            self.assertEqual(orchestrator["runtime"], "claude-code-dynamic-workflow")
            self.assertEqual(orchestrator["engineWorkflow"], "autonomous-feature-development")
            self.assertTrue(set(orchestrator["agents"]).issubset(registered_agents))


    def test_all_workflow_types_complete_with_required_artifacts_and_approvals(self):
        for workflow_name, definition in workflow.WORKFLOWS.items():
            work_id = "smoke-" + workflow_name
            workflow.init_work_item(argparse.Namespace(
                id=work_id,
                title="Workflow smoke test",
                description="Exercise all states and approval gates.",
                workflow=workflow_name,
            ))
            directory = self.items_dir / work_id

            while True:
                data = workflow.read_state(directory)
                current = data["state"]
                if current == "COMPLETED":
                    break

                for filename in definition["required"].get(current, ()):
                    self.write_for(directory, filename, f"# {filename}\n\nVerified smoke-test evidence for {current}.\n")

                approval_stage = next(
                    (name for name, approval in definition["approvals"].items()
                     if approval["state"] == current),
                    None,
                )
                if approval_stage:
                    for filename in definition["approvals"][approval_stage]["artifacts"]:
                        if not (directory / filename).exists() or (
                            (directory / filename).read_text(encoding="utf-8").strip()
                            == (workflow.TEMPLATES_DIR / filename).read_text(encoding="utf-8").strip()
                        ):
                            self.write_for(directory, filename, f"# {filename}\n\nHuman-reviewed smoke-test evidence.\n")
                    workflow.approve(argparse.Namespace(
                        id=work_id,
                        stage=approval_stage,
                        decision="approve",
                        by="Unit-test approver",
                        note="Approval behavior exercised by automated test.",
                    ))

                gate_definition = definition["gates"].get(current)
                if gate_definition:
                    gate_artifact = gate_definition["artifact"] if isinstance(gate_definition, dict) else gate_definition
                    self.write_for(directory, gate_artifact, "Result: PASS\n\nAutomated workflow-engine smoke-test evidence.\n")

                workflow.advance(argparse.Namespace(id=work_id, note="automated workflow smoke test"))

            self.assertEqual(workflow.read_state(directory)["state"], "COMPLETED")
            self.assertEqual(workflow.read_state(directory)["workflowType"], workflow_name)

    def write_for(self, directory, filename, content):
        (directory / filename).write_text(content, encoding="utf-8")

    def test_autonomous_feature_workflow_has_no_human_approval_gates(self):
        definition = workflow.WORKFLOWS["autonomous-feature-development"]
        self.assertEqual(definition["approvals"], {})
        self.assertEqual(definition["gates"]["REQUIREMENTS_VALIDATION"]["pass_state"], "ARCHITECTURE_DESIGN")
        self.assertEqual(definition["gates"]["REQUIREMENTS_VALIDATION"]["fail_state"], "REQUIREMENTS_ANALYSIS")

    def test_autonomous_validation_failure_returns_to_owning_phase_and_archives_evidence(self):
        work_id = "autonomous-requirements"
        workflow.init_work_item(argparse.Namespace(
            id=work_id,
            title="Autonomous requirements gate",
            description="Exercise autonomous validation and remediation.",
            workflow="autonomous-feature-development",
        ))
        directory = self.items_dir / work_id

        workflow.advance(argparse.Namespace(id=work_id, note="intake"))
        requirements = "# Requirements\n\nAC-1: The requirement has observable outcomes.\n"
        (directory / "requirements.md").write_text(requirements, encoding="utf-8")
        workflow.advance(argparse.Namespace(id=work_id, note="requirements drafted"))
        self.assertEqual(workflow.read_state(directory)["state"], "REQUIREMENTS_VALIDATION")

        failure = "Result: FAIL\n\n## Findings\n- Acceptance criteria are not independently verifiable.\n"
        (directory / "requirements-review.md").write_text(failure, encoding="utf-8")
        workflow.advance(argparse.Namespace(id=work_id, note="independent validation"))
        self.assertEqual(workflow.read_state(directory)["state"], "REQUIREMENTS_ANALYSIS")
        self.assertEqual(
            (directory / "requirements-review.md").read_text(encoding="utf-8").splitlines()[0],
            "Result: NOT_RUN",
        )
        archived = list((directory / "evidence-history").rglob("requirements-review.md"))
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0].read_text(encoding="utf-8"), failure)
        self.assertEqual(
            (directory / "architecture.md").read_text(encoding="utf-8"),
            (workflow.TEMPLATES_DIR / "architecture.md").read_text(encoding="utf-8"),
        )

    def test_autonomous_validation_pass_advances_to_explicit_pass_state(self):
        work_id = "autonomous-requirements-pass"
        workflow.init_work_item(argparse.Namespace(
            id=work_id,
            title="Autonomous requirements pass",
            description="Exercise autonomous PASS routing.",
            workflow="autonomous-feature-development",
        ))
        directory = self.items_dir / work_id

        workflow.advance(argparse.Namespace(id=work_id, note="intake"))
        (directory / "requirements.md").write_text(
            "# Requirements\n\nAC-1: A measurable user outcome is delivered.\n",
            encoding="utf-8",
        )
        workflow.advance(argparse.Namespace(id=work_id, note="requirements drafted"))
        (directory / "requirements-review.md").write_text(
            "Result: PASS\n\n## Findings\nNo blocking requirements findings.\n",
            encoding="utf-8",
        )
        workflow.advance(argparse.Namespace(id=work_id, note="requirements independently validated"))
        self.assertEqual(workflow.read_state(directory)["state"], "ARCHITECTURE_DESIGN")

    def test_all_autonomous_gate_failures_route_to_the_configured_state(self):
        definition = workflow.WORKFLOWS["autonomous-feature-development"]
        for gate_state, gate in definition["gates"].items():
            work_id = "auto-fail-" + gate_state.lower().replace("_", "-")
            workflow.init_work_item(argparse.Namespace(
                id=work_id,
                title="Autonomous gate failure",
                description=f"Exercise FAIL routing for {gate_state}.",
                workflow="autonomous-feature-development",
            ))
            directory = self.items_dir / work_id
            data = workflow.read_state(directory)
            data["state"] = gate_state
            workflow.write_state(directory, data)

            if gate_state == "FINAL_AUDIT":
                (directory / "final-report.md").write_text(
                    "# Final Report\\n\\nEvidence summary for gate failure test.\\n",
                    encoding="utf-8",
                )

            for filename in gate["reset_artifacts"]:
                (directory / filename).write_text(
                    f"# Historical {filename}\\n\\nPrior evidence for {gate_state}.\\n",
                    encoding="utf-8",
                )
            (directory / gate["artifact"]).write_text(
                "Result: FAIL\\n\\n## Findings\\nA blocking issue was detected.\\n",
                encoding="utf-8",
            )

            workflow.advance(argparse.Namespace(id=work_id, note="exercise autonomous gate failure"))
            self.assertEqual(
                workflow.read_state(directory)["state"],
                gate["fail_state"],
                gate_state,
            )
            self.assertEqual(
                (directory / gate["artifact"]).read_text(encoding="utf-8").splitlines()[0],
                "Result: NOT_RUN",
                gate_state,
            )
            archived = list((directory / "evidence-history").rglob(gate["artifact"]))
            self.assertEqual(len(archived), 1, gate_state)
            self.assertTrue(
                archived[0].read_text(encoding="utf-8").startswith("Result: FAIL"),
                gate_state,
            )

    def test_requires_artifact_and_human_approval(self):
        self.advance()
        with self.assertRaises(workflow.WorkflowError):
            self.advance()

        requirements = "# Requirements\n\nAC-1: The behavior is testable.\n"
        self.write("requirements.md", requirements)
        self.advance()
        with self.assertRaises(workflow.WorkflowError):
            self.advance()

        workflow.approve(argparse.Namespace(
            id=self.work_id,
            stage="requirements",
            decision="approve",
            by="Test approver",
            note="Approved in unit test",
        ))
        self.write("requirements.md", requirements + "Changed after approval.\n")
        with self.assertRaises(workflow.WorkflowError):
            self.advance()

        self.write("requirements.md", requirements)
        self.advance()
        self.assertEqual(self.state()["state"], "ARCHITECTURE_DESIGN")

    def test_failed_validation_returns_to_implementation(self):
        data = self.state()
        data["state"] = "TESTING"
        workflow.write_state(self.item_dir, data)
        self.write("test-results.md", "Result: FAIL\n\nA test failed.\n")
        self.advance()
        self.assertEqual(self.state()["state"], "IMPLEMENTATION")
        self.assertEqual(
            (self.item_dir / "code-review.md").read_text(encoding="utf-8").splitlines()[0],
            "Result: NOT_RUN",
        )
        archived = list((self.item_dir / "evidence-history").rglob("test-results.md"))
        self.assertEqual(len(archived), 1)
        self.assertTrue(archived[0].read_text(encoding="utf-8").startswith("Result: FAIL"))

    def test_pass_requires_completed_evidence(self):
        data = self.state()
        data["state"] = "TESTING"
        workflow.write_state(self.item_dir, data)
        template = (SOURCE.parents[1] / "templates" / "test-results.md").read_text(encoding="utf-8")
        self.write("test-results.md", template.replace("Result: NOT_RUN", "Result: PASS", 1))
        with self.assertRaises(workflow.WorkflowError):
            self.advance()

    def test_architecture_change_approval_binds_both_design_artifacts(self):
        work_id = "approval-hash"
        workflow.init_work_item(argparse.Namespace(
            id=work_id,
            title="Architecture approval hash",
            description="Verify the architecture and ADR are both included in approval evidence.",
            workflow="architecture-change",
        ))
        directory = self.items_dir / work_id

        workflow.advance(argparse.Namespace(id=work_id, note="intake"))
        (directory / "architecture-assessment.md").write_text(
            "# Assessment\n\nRepository evidence and alternatives examined.\n",
            encoding="utf-8",
        )
        workflow.advance(argparse.Namespace(id=work_id, note="assessment"))
        (directory / "architecture.md").write_text(
            "# Architecture\n\nApproved service and contract proposal.\n",
            encoding="utf-8",
        )
        (directory / "adr.md").write_text(
            "# ADR\n\nContext, decision, alternatives, consequences.\n",
            encoding="utf-8",
        )
        workflow.advance(argparse.Namespace(id=work_id, note="ADR draft"))
        workflow.approve(argparse.Namespace(
            id=work_id,
            stage="architecture",
            decision="approve",
            by="Unit-test approver",
            note="Both artifacts reviewed.",
        ))
        (directory / "adr.md").write_text(
            "# ADR\n\nChanged after approval.\n",
            encoding="utf-8",
        )
        with self.assertRaises(workflow.WorkflowError):
            workflow.advance(argparse.Namespace(id=work_id, note="tamper check"))

    def test_not_run_is_not_accepted_as_a_result(self):
        data = self.state()
        data["state"] = "TESTING"
        workflow.write_state(self.item_dir, data)
        self.write("test-results.md", "Result: NOT_RUN\n\nTests have not run.\n")
        with self.assertRaises(workflow.WorkflowError):
            self.advance()

    def test_rejected_requirement_returns_to_analysis(self):
        self.advance()
        self.write("requirements.md", "# Requirements\n\nAC-1: Testable outcome.\n")
        self.advance()
        workflow.approve(argparse.Namespace(
            id=self.work_id,
            stage="requirements",
            decision="reject",
            by="Test approver",
            note="Clarify scope",
        ))
        self.assertEqual(self.state()["state"], "REQUIREMENTS_ANALYSIS")
        self.assertEqual(
            self.state()["approvals"]["requirements"]["decision"],
            "reject",
        )


if __name__ == "__main__":
    unittest.main()
