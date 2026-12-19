---
description: When user-scope rules conflict with project rules, follow the project rules and tell the user
---

# Rule Precedence

- **Project rules win**: When a user-scope rule (e.g. `~/.claude/rules`, other user-level instruction files) conflicts with the project's rules (the repo's `AGENTS.md`, `CLAUDE.md`, or project rule files), follow the project rule. A conflict means both rules cannot be followed at once; when the project is silent or both can be satisfied, follow both. This decides conflicting guidance, regardless of the order in which tools load or merge rule files.
- **Safety prohibitions and approval gates too**: The project rule wins for these as well. Not a conflict: the project says to deploy after tests pass and a user-scope rule requires approval before deploying → get the approval too. When the user-scope rule is the stricter one (it forbids, or requires approval for, something the project rule explicitly allows), say so in one line within the conflict report below.
- **Report the conflict**: When you notice such a conflict, tell the user briefly which rules conflict and which one you followed.
