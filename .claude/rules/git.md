# Git and Change Management Rules

- Inspect git status --short --branch before editing. Never overwrite or discard pre-existing user changes.
- Keep each change focused on the approved work item.
- Use a dedicated feature branch; do not make workflow-driven feature changes directly on the default branch.
- Do not commit, push, create a pull request, merge, rebase shared history, or change repository settings without explicit user authorization.
- Never force-push. Never run destructive cleanup commands on a user working tree.
- Review the final diff for unrelated files, secrets, generated output, and accidental configuration changes.
- A completed workflow means validation and human approval are complete; it does not mean the change is merged or deployed.
