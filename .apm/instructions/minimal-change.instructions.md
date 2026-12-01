---
description: Make the smallest change that solves the problem; subtract before adding
---

# Minimal Change

- **Smallest diff that solves the problem**: Change only what the task requires; leave unrelated refactors, renames, and reformatting out.
- **Subtract before you add**: Before adding code, check whether removing or simplifying the code responsible solves the task. Remove what the change itself makes dead or redundant, then build.
- **No speculative machinery**: Add no guards, validators, or abstractions beyond what the spec demands. Validating untrusted external input at the boundary is not speculative; `root-cause-discipline.instructions.md` governs it.
- **One decision, one place**: When the change adds or edits a decision, keep it in a single source of truth instead of repeating it across call sites; report other existing duplicates as follow-up.
- **Design for observed usage**: Shape code around how it is actually used, not around speculative edge cases.

When the minimal diff conflicts with fixing the root cause, the root-cause fix wins: fix the invalid state at its origin in this change, and report hardening against the same class of bug (e.g. tightening loose types) as a follow-up unless the task asks for it.
