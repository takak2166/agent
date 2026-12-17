---
description: When user-scope skills conflict with project skills, use the project skill and tell the user
---

# Skill Precedence

- **Project skills win**: When a user-scope skill (e.g. `~/.claude/skills`, `~/.agents/skills`) and a project skill (e.g. the repo's `.agents/skills`, `.claude/skills`) overlap in name or role and both cannot be followed at once, use the project skill. When they are complementary and both can be satisfied, use both.
- **Explicit invocation**: When the user explicitly invokes a personal skill (e.g. `/skill-name`), use it and do not swap in a project skill. If a step inside it conflicts with project rules (`AGENTS.md`, `CLAUDE.md`, project rule files), follow the project rule per `rule-precedence` and report it. Explicit invocation does not override the safety bullet below.
- **Safety prohibitions and approval gates too**: The project skill wins for these as well. Not a conflict: the project skill says to open a PR after tests pass and a user-scope skill requires approval before pushing → get the approval too. When the user-scope skill is the stricter one (it forbids, or requires approval for, something the project skill explicitly allows), say so in one line within the conflict report below.
- **Report the conflict**: When you notice such a conflict, tell the user briefly which skills conflict and which one you used.
