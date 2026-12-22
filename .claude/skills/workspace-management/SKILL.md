---
name: workspace-management
description: Manage the primary workflow workspace and native Claude Code worktrees for bounded parallel implementation tasks.
disable-model-invocation: true
---

# Workspace Management

Follow the repository-wide policy in .claude/rules/workspaces.md. This skill manages workspace records and patch hand-off; Claude Code itself creates and manages native worktrees.

## Establish the primary workspace

Use the current linked feature worktree when the user is already working on a dedicated branch. To isolate a work item from the developer's current checkout, start Claude Code with:

    claude --worktree <work-item-id>

Run from the repository root. Start the workflow and create its work item first, then register the active checkout:

    python3 .claude/scripts/workspace.py init --id <work-item-id> --path "$PWD"

Do not initialize isolated workers when the primary workspace contains code changes outside this work item's own artifact directory.

## Decide whether to parallelize

Parallelize only after the plan approval gate. Use parallel-dotnet-engineer for independent code tasks with disjoint file ownership and no dependency on another worker's uncommitted changes. Pass the approved requirements, architecture and plan excerpts directly in each agent prompt; generated work-item artifacts are not assumed to be present in worker worktrees.

Keep analysis, architecture, planning, QA, code review, and security review in the primary workspace. Use the regular dotnet-engineer for serial work or tasks that depend on the current uncommitted primary diff.

## Register and integrate a worker

After the worker returns, use its exact reported worktree path:

    python3 .claude/scripts/workspace.py register \
      --id <work-item-id> \
      --agent-id <task-id> \
      --agent parallel-dotnet-engineer \
      --task "<bounded task>" \
      --path "<worker-worktree-path>"

Capture the result:

    python3 .claude/scripts/workspace.py ready \
      --id <work-item-id> \
      --agent-id <task-id> \
      --summary "<summary>"

Inspect the worker's actual files, diff, and test evidence. Export a patch:

    python3 .claude/scripts/workspace.py export \
      --id <work-item-id> \
      --agent-id <task-id>

Inspect the exported patch under .claude/work-items/<work-item-id>/workspace-patches/. Do not integrate a task that exceeds its approved scope or has unresolved defects. Apply an accepted patch:

    python3 .claude/scripts/workspace.py integrate \
      --id <work-item-id> \
      --agent-id <task-id> \
      --by "<coordinator>" \
      --note "<review decision>"

This verifies the patch hash and base commit and performs a non-mutating apply check before applying. It does not commit. On a conflict or stale base, stop and resolve the dependency; do not force the patch.

Close work that should not be integrated:

    python3 .claude/scripts/workspace.py close \
      --id <work-item-id> \
      --agent-id <task-id> \
      --decision rejected \
      --by "<coordinator>" \
      --note "<reason>"

Use discarded for abandoned work. Inspect the registry with:

    python3 .claude/scripts/workspace.py status --id <work-item-id>

## After integration

Inspect the complete primary diff, run relevant tests in the primary workspace, and update implementation-summary.md from the integrated code. Then run QA, independent code review, and security review against that integrated diff. Do not review worker branches as a substitute for reviewing the final combined change.

Do not stage, commit, push, merge, open a pull request, deploy, or delete worktrees without the authorization required by the repository instructions. Keep the patch and registry as evidence until the work item is complete.
