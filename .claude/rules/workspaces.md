# Workspace and Git Worktree Rules

## Workspace roles

Every work item has one canonical primary workflow workspace and may have zero or more isolated implementation workspaces.

- **Primary workflow workspace:** the only authoritative location for requirements, architecture, plan, approvals, workflow state, implementation summary, test evidence, reviews, and final report.
- **Isolated implementation workspace:** a temporary Git worktree assigned to one bounded, independent code-writing task. It is not authoritative for workflow artifacts and cannot advance workflow state.
- **Integration:** the coordinator reviews and applies a worker's patch to the primary workspace. QA, code review, and security review run against the integrated primary workspace, never against a worker's unintegrated branch.

The regular dotnet-engineer remains a serial implementer in the primary workspace. Use parallel-dotnet-engineer only when independent implementation tasks can safely proceed in parallel.

## Native worktree policy

Use Claude Code's native mechanisms. Do not write custom scripts that create, remove, or switch Git worktrees.

- For an existing feature branch or linked worktree, use it as the primary workspace.
- To isolate an entire work item from the developer's checkout, start Claude Code with claude --worktree <work-item-id> before invoking the workflow.
- For a parallel implementation task, delegate to parallel-dotnet-engineer, whose agent definition declares isolation: worktree.
- Project settings set worktree.baseRef to head. A child worker must therefore start from the current local HEAD of the primary workflow workspace, not from the remote default branch.
- Do not set isolation: worktree on analysts, architects, planners, QA, or reviewers. They should read/write canonical artifacts or review the integrated implementation in the primary workspace.

## Preconditions for parallel implementation

Parallelize only after the plan has been approved and only when tasks:
- Have no dependency on another worker's uncommitted output.
- Have disjoint or clearly partitioned file ownership.
- Can be validated independently before integration.
- Can all start from the same primary HEAD.

Before initializing the workspace registry, inspect Git status. workspace.py init and register allow changes only under the current work item's own .claude/work-items/<id>/ directory; other uncommitted changes block isolated worker assignment. If the primary code baseline is dirty, use serial implementation in the primary workspace or establish a clean baseline through the normal, authorized Git process.

Register every worker for a parallel batch before integrating any worker patch. Registration checks that the primary code baseline is clean outside the work-item artifact directory, so registering another worker after the first patch has been integrated is intentionally rejected. Keep the primary HEAD unchanged throughout the batch. If it changes, the workspace tool rejects stale patches. A later parallel wave that depends on previously integrated but uncommitted code must run serially, or start from a newly established clean baseline.

Work-item artifacts are maintained in the primary workspace and may be uncommitted. They are not assumed to exist in a worker's fresh worktree. Pass the approved requirements, architecture excerpts, task scope, acceptance criteria, and relevant plan section explicitly in the worker prompt.

## Registration, review, and integration

Initialize the registry after workflow.py has created the work item:

    python3 .claude/scripts/workspace.py init --id <work-item-id> --path "$PWD"

After a worker returns, use its exact reported worktree path:

    python3 .claude/scripts/workspace.py register \
      --id <work-item-id> \
      --agent-id <unique-task-id> \
      --agent parallel-dotnet-engineer \
      --task "<bounded task>" \
      --path "<reported-worktree-path>"

Capture the hand-off:

    python3 .claude/scripts/workspace.py ready \
      --id <work-item-id> \
      --agent-id <unique-task-id> \
      --summary "<implementation summary>"

Review the actual worker diff, files, tests, and hand-off before exporting:

    python3 .claude/scripts/workspace.py export \
      --id <work-item-id> \
      --agent-id <unique-task-id>

The export is stored under .claude/work-items/<id>/workspace-patches/. It includes tracked changes and untracked new files, and records a SHA-256 hash in workspaces.json. Export uses Git intent-to-add for untracked files; it does not stage their contents or create a commit.

Only after reviewing the patch and confirming the task is still within the approved plan, integrate it:

    python3 .claude/scripts/workspace.py integrate \
      --id <work-item-id> \
      --agent-id <unique-task-id> \
      --by "<coordinator>" \
      --note "<review and integration decision>"

Integration verifies the patch hash, verifies the primary HEAD still matches the worker baseline, runs git apply --check, and then applies the patch. It does not commit. A conflict or stale baseline stops before applying the patch; resolve the dependency or conflict explicitly rather than forcing it.

To reject or abandon a worker without applying its patch:

    python3 .claude/scripts/workspace.py close \
      --id <work-item-id> \
      --agent-id <unique-task-id> \
      --decision rejected \
      --by "<coordinator>" \
      --note "<reason>"

Use discarded instead of rejected when the work is abandoned rather than reviewed and rejected.

Inspect assignments at any time:

    python3 .claude/scripts/workspace.py status --id <work-item-id>

## Completion and cleanup

- After all intended worker patches are integrated, inspect the combined primary diff and run relevant tests in the primary workspace.
- Update implementation-summary.md from the integrated result, not from worker summaries alone.
- Run QA, code review, and security review against the same integrated primary diff.
- Keep exported patches and workspaces.json as work-item evidence.
- Do not delete worker worktrees until their output is either integrated and validated or explicitly rejected/discarded. Claude Code manages native worktree creation and session cleanup; cleanup of retained, changed subagent worktrees is a deliberate operator action.
- No workspace operation authorizes commit, push, merge, PR creation, deployment, or destructive cleanup.

The workspace registry is an operational audit aid, not a security boundary or proof that code is correct. Human review, source inspection, tests, branch protection, and pull-request review remain authoritative.
