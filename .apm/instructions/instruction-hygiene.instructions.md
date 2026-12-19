---
description: When editing agent instructions, keep only what the session cannot derive from code
applyTo: "**/CLAUDE.md,**/AGENTS.md,**/SKILL.md,**/.apm/instructions/**,**/.claude/rules/**,**/.cursor/rules/**"
---

# Agent instruction hygiene

When writing or editing agent instructions:

- Remove what a session can derive from the code: directory layout, dependency lists, standard install/test/lint commands, generic advice, and rules a linter already enforces.
- Keep pitfalls, design rationale, conventions that differ from tool defaults, safety prohibitions, commands that cannot be inferred, and external references. If unsure, keep it.
- Always-on instructions hold cross-cutting invariants only. Put workflows and long procedures in a skill. Keep "never do X" prohibitions always-on.
- Once at the start of a work unit (e.g. one PR)—not per file—search for outdated or contradictory guidance. In this APM source repo, search `.apm/instructions`, `skills/`, and root `AGENTS.md`/`CLAUDE.md` and edit those sources, not consumer install copies (e.g. deployed `.cursor/rules`). In other (consumer) repos, scan that repo's own instruction files (e.g. its `AGENTS.md`, `CLAUDE.md`, rule files) instead.
- Fix outdated or contradictory guidance in the same change when in scope and governing skill approval gates allow; never remove or weaken safety prohibitions or approval gates without explicit human approval; report anything not fixed in the PR body or to the user.
- State each fact in one place. When guidance changes, revise the existing bullet or section in place; do not stack a parallel or near-duplicate rule beside the old wording. Skip history narrative, incident IDs, and pinned model names.
- Do not turn one session's stumble into a permanent rule.
- For skills and instructions, inline short templates or references used on every invocation into the main file rather than forcing extra file reads.

## Encode lessons in structure

When a recurring mistake or correction emerges:
- Prefer structural enforcement over prose instructions whenever an automated mechanism can fail the build or enforce correctness:
  1. **Type system**: make invalid states unrepresentable
  2. **Linter / CI checks**: fail on banned APIs or prohibited patterns
  3. **Canonical helper**: provide a single shared implementation
  4. **Runtime assertion**: validate at system boundaries
- Once a rule is fully enforced by one of the mechanisms above, delete the prose instruction that says the same thing; for safety prohibitions and approval gates, get the explicit human approval required above before removing their prose.
- Only keep instructions purely as text when automated evaluation is impossible (e.g. design judgment, subjective quality). In those cases, provide a clear negative example.
