"""Integration tests for Claude Code worktree bookkeeping and patch hand-off."""

import argparse
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "workspace.py"
SPEC = importlib.util.spec_from_file_location("eshop_workspace", SOURCE)
workspace = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(workspace)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.primary = self.root / "primary"
        self.worker = self.root / "worker"
        self.items = self.primary / ".claude" / "work-items"
        self.work_id = "test-feature"
        self.item_dir = self.items / self.work_id
        self.item_dir.mkdir(parents=True)
        (self.item_dir / "workflow.json").write_text(
            json.dumps({"id": self.work_id}), encoding="utf-8"
        )

        self.git(self.root, "init", str(self.primary))
        self.git(self.primary, "config", "user.name", "Workspace Test")
        self.git(self.primary, "config", "user.email", "workspace-test@example.com")
        (self.primary / "existing.txt").write_text("base\n", encoding="utf-8")
        (self.primary / "obsolete.txt").write_text("remove me\n", encoding="utf-8")
        self.git(self.primary, "add", "existing.txt", "obsolete.txt")
        self.git(self.primary, "commit", "-m", "initial")
        self.base = self.git(self.primary, "rev-parse", "HEAD").strip()
        self.git(self.primary, "worktree", "add", "-b", "agent-feature", str(self.worker), self.base)

        workspace.ROOT = self.primary
        workspace.WORK_ITEMS_DIR = self.items
        workspace.initialize(argparse.Namespace(id=self.work_id, path=str(self.primary)))

    def tearDown(self):
        self.temp.cleanup()

    def git(self, path, *args):
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise AssertionError(result.stderr)
        return result.stdout

    def register(self):
        workspace.register(argparse.Namespace(
            id=self.work_id,
            agent_id="dotnet-api",
            agent="parallel-dotnet-engineer",
            task="Implement the API endpoint and tests.",
            path=str(self.worker),
        ))

    def test_export_and_integrate_includes_modified_new_and_deleted_files(self):
        self.register()
        (self.worker / "existing.txt").write_text("base\nmodified\n", encoding="utf-8")
        self.git(self.worker, "rm", "obsolete.txt")
        (self.worker / "newdir").mkdir()
        (self.worker / "newdir" / "new.txt").write_text("new content\n", encoding="utf-8")

        workspace.mark_ready(argparse.Namespace(
            id=self.work_id,
            agent_id="dotnet-api",
            summary="Implemented endpoint, tests and documentation.",
        ))
        workspace.export_patch(argparse.Namespace(id=self.work_id, agent_id="dotnet-api"))
        manifest = json.loads((self.item_dir / "workspaces.json").read_text(encoding="utf-8"))
        worker = manifest["workers"][0]
        self.assertIn("newdir/new.txt", worker["changedFiles"])
        self.assertIn("existing.txt", worker["changedFiles"])
        self.assertIn("obsolete.txt", worker["changedFiles"])

        workspace.integrate(argparse.Namespace(
            id=self.work_id,
            agent_id="dotnet-api",
            by="test-operator",
            note="Patch reviewed and applied.",
        ))
        self.assertEqual(
            (self.primary / "existing.txt").read_text(encoding="utf-8"),
            "base\nmodified\n",
        )
        self.assertEqual(
            (self.primary / "newdir" / "new.txt").read_text(encoding="utf-8"),
            "new content\n",
        )
        self.assertFalse((self.primary / "obsolete.txt").exists())
        final = json.loads((self.item_dir / "workspaces.json").read_text(encoding="utf-8"))
        self.assertEqual(final["workers"][0]["status"], "INTEGRATED")

    def test_register_rejects_non_worktree(self):
        clone = self.root / "clone"
        self.git(self.root, "clone", str(self.primary), str(clone))
        with self.assertRaises(workspace.WorkspaceError):
            workspace.register(argparse.Namespace(
                id=self.work_id,
                agent_id="clone",
                agent="parallel-dotnet-engineer",
                task="Not a linked worktree",
                path=str(clone),
            ))

    def test_register_rejects_primary_changes_outside_work_item(self):
        (self.primary / "existing.txt").write_text("user change\n", encoding="utf-8")
        with self.assertRaises(workspace.WorkspaceError):
            self.register()

    def test_integration_rejects_stale_primary_head(self):
        self.register()
        (self.worker / "existing.txt").write_text("worker change\n", encoding="utf-8")
        workspace.mark_ready(argparse.Namespace(
            id=self.work_id, agent_id="dotnet-api", summary="Change existing file."
        ))
        workspace.export_patch(argparse.Namespace(id=self.work_id, agent_id="dotnet-api"))
        (self.primary / "another.txt").write_text("new baseline\n", encoding="utf-8")
        self.git(self.primary, "add", "another.txt")
        self.git(self.primary, "commit", "-m", "move primary baseline")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.integrate(argparse.Namespace(
                id=self.work_id, agent_id="dotnet-api", by="test", note="stale baseline"
            ))

    def test_integration_rejects_modified_patch(self):
        self.register()
        (self.worker / "existing.txt").write_text("worker change\n", encoding="utf-8")
        workspace.mark_ready(argparse.Namespace(
            id=self.work_id, agent_id="dotnet-api", summary="Change existing file."
        ))
        workspace.export_patch(argparse.Namespace(id=self.work_id, agent_id="dotnet-api"))
        patch = self.item_dir / "workspace-patches" / "dotnet-api.patch"
        patch.write_bytes(patch.read_bytes() + b"# tampered\n")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.integrate(argparse.Namespace(
                id=self.work_id, agent_id="dotnet-api", by="test", note="hash guard"
            ))

    def test_native_worktree_configuration_is_consistent(self):
        repository_root = SOURCE.parents[2]
        settings = json.loads(
            (repository_root / ".claude" / "settings.json").read_text(encoding="utf-8")
        )
        self.assertEqual(settings["worktree"]["baseRef"], "head")
        agent = (repository_root / ".claude" / "agents" / "parallel-dotnet-engineer.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("isolation: worktree", agent)
        ignore = (repository_root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".claude/worktrees/", ignore)
        registry = json.loads(
            (repository_root / ".claude" / "registry" / "registry.json").read_text(encoding="utf-8")
        )
        self.assertEqual(registry["workspaceCli"], ".claude/scripts/workspace.py")
        worker = next(item for item in registry["agents"] if item["name"] == "parallel-dotnet-engineer")
        self.assertEqual(worker["isolation"], "worktree")

    def test_worker_must_not_commit(self):
        self.register()
        (self.worker / "existing.txt").write_text("worker change\n", encoding="utf-8")
        self.git(self.worker, "add", "existing.txt")
        self.git(self.worker, "commit", "-m", "not permitted")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.mark_ready(argparse.Namespace(
                id=self.work_id, agent_id="dotnet-api", summary="Change existing file."
            ))


if __name__ == "__main__":
    unittest.main()
