---
name: code-review-agents
description: Runs a multi-perspective code review by launching 8 specialist analysis subagents in parallel (language spec, refactoring, DDD, clean architecture, security, performance, TDD, observability) plus 1 integration subagent that deduplicates, applies Google eng-practices gap checks, and emits Critical/Major/Minor/Nit severities in a structured report (no merge verdict).
disable-model-invocation: true
---

# Code Review Agents

Orchestrate 8 specialist analysis subagents (parallel), then 1 integration subagent (sequential). Produce review text only.

## Restrictions

These bullets govern the orchestrator (you):

- Do not modify any file — this skill produces review output only.
- Do not post review comments to GitHub (use `/reply-pr-comment` for that).
- Limit shell use to `gh pr diff`, `gh pr view`, `gh issue view`, `git diff`, `git show`, `git cat-file`, `git fetch`, `git log`, `git branch`, `git branch --list`, and `git status --porcelain`. Inspect the workspace with `Read`, `Glob`, and `Grep` only (no `ls`, `cat`, `find`, or similar). Paths taken from diff metadata must be **shell-quoted** in every `git show` (e.g. `git show -- "$rev:$path"`).
- Do not create git commits.

Subagents carry their own constraints: copy **Shared: Restrictions** from [agent-prompts.md](agent-prompts.md) verbatim as the first block of every analysis and integration `Task` prompt. Never substitute the bullets above into a `Task` prompt, and never merge the two blocks.

## Before launching analysis subagents

Confirm all four before the eight parallel analysis `Task` calls (Step 8 integration uses the same **Shared: Restrictions** rule separately):

- [ ] Code Context block for the current round is complete — Changed Files + Stated Intent + Diff + File Contents; add **Project Notes** (structure only) and/or **Revision coverage** (omitted File Contents) only when Step 2 requires them (Step 4)
- [ ] [agent-prompts.md](agent-prompts.md) read (Step 3)
- [ ] Launch plan ready: all 8 analysis `Task` calls will go in one assistant message (Step 5)
- [ ] Each of the 8 analysis `Task` prompts starts with **Shared: Restrictions** from [agent-prompts.md](agent-prompts.md)

## Before launching the integration subagent

Confirm all three before the integration `Task` call (Step 8):

- [ ] **Stated Intent** text matches Step 4 (same across rounds)
- [ ] **Change Scope** assembled — review-wide Changed Files + full unified diff (Step 7)
- [ ] Integration `prompt` assembled per [agent-prompts.md](agent-prompts.md) **How to construct prompts** integration steps 1–6 (`## Specialist Findings` heading before concatenated outputs; `---` separators; template **and** Matrix-end prohibition in step 2 — not `## Shared:` doc headings)

## Usage

```
/code-review-agents [PR number | base branch]
```

| Argument | Review target |
|----------|---------------|
| Bare integer (e.g. `42`) | PR diff — `gh pr diff 42` |
| Branch name (e.g. `main`) | Committed diff — `git diff main...HEAD` |
| None | Staged changes — `git diff --staged`; only when that output is empty, `git diff HEAD` for unstaged changes to tracked files |

## Steps

1. **Determine the review target** — resolve whether the argument is a PR number, a base branch, or omitted (no-argument flow) using the Usage table and [reference.md](reference.md) **Target resolution**. **Before** `gh pr diff`, for a bare integer run `git branch --list <arg>` per **PR number vs branch name**. When that command lists a matching local branch, **stop and ask** whether the integer is a PR number or that branch name — **do not** call `gh pr view` or `gh pr diff` for that integer until the user answers. A skipped, failed, or unavailable user prompt is **not** permission to assume a PR number. For a base-branch argument, run `git diff <branch>...HEAD` directly; if that command fails, follow **Missing base branch** (do not treat the failure as **Empty diff**). Then collect the changed files with a one-line summary each (`hunks:<N>, +<A>/-<D>`). In the **no-argument flow**, run `git diff --staged` first, run `git diff HEAD` only when staged output is empty, then run `git status --porcelain` — never run porcelain before the staged/HEAD diff sequence. Run only the commands named in the table and in **Restrictions**: use `git status --porcelain` for working-tree state, not bare `git status` or `git diff --stat`. Compute each `hunks:<N>, +<A>/-<D>` summary by reading the diff text — never pipe it through `awk`, `grep`, `wc`, or similar. When staged/HEAD diffs are empty **and** porcelain shows no untracked paths to include per [reference.md](reference.md) **Untracked files**, tell the user there is nothing to review and stop — never launch subagents with zero files in scope. When diffs are empty but porcelain lists untracked paths, include those files (not an empty-diff stop). For empty-diff reporting or unavailable `gh`, follow [reference.md](reference.md) **Target resolution**.

2. **Gather full context** — load each changed file's full text for **File Contents** so it matches the **Diff** revision (not an unstaged worktree skew). Always pass paths with **shell quoting** (see [reference.md](reference.md) **File contents at review revision**): when the no-argument flow used non-empty `git diff --staged`, use `git show -- ":$path"` per file (index); when the target is unstaged `git diff HEAD`, `Read` the worktree; when the target is a base-branch `git diff <branch>...HEAD`, use `git show -- "HEAD:$path"` per file (committed tip — not the worktree); when the target is a PR number, read `headRefOid` from the same `gh pr view <N> --json …` call as **Stated intent** in [reference.md](reference.md) **Stated intent**, then for each changed path run `git show -- "$headRefOid:$path"` — when `git cat-file -e "$headRefOid^{commit}"` fails, run `git fetch origin "$headRefOid"` once and retry; if the object is still missing, list the path under **Revision coverage** (Step 4) and omit **File Contents** for that path (never fall back to worktree `Read` for in-scope paths). Still detect language(s) from extensions and optionally `Glob` for structure. Fetch **stated intent** per [reference.md](reference.md) **Stated intent** for PR targets. Split large diffs into rounds per [reference.md](reference.md) **Context budget and rounds**.

3. **Read the prompt templates** — read [agent-prompts.md](agent-prompts.md) for the shared blocks and per-agent sections.

4. **Build the shared Code Context block** — assemble this text once per round and embed it in every analysis prompt:

   ```
   ## Changed Files
   <changed files, one line of summary each>

   ## Stated Intent
   <PR title and body; linked issue title/body when available — see reference.md **Stated intent**. For non-PR targets, use the non-PR fallback text from **Branch or working-tree targets** in that section.>

   ## Project Notes
   <optional — omit when Step 2 found no structure facts: e.g. "no test directory exists"; do not use this heading for omitted File Contents>

   ## Revision coverage
   <optional — omit when every scoped file has File Contents: paths omitted, why (e.g. missing `headRefOid` after fetch), and "Diff-only for these paths">

   ## Diff
   <diff for the files in this round; write "(none — untracked files only)" when the round has no diff blocks>

   ## File Contents
   <full content of each file in this round, labeled by path>
   ```

   Keep each round's Code Context under ~50 000 characters; the same block is duplicated into 8 prompts, so split at ~35–40k when close to the limit. **Multi-round:** list only this round's files under Changed Files; repeat Steps 4–6 per round, then run Steps 7–8 once using concatenated specialist outputs from all rounds ([reference.md](reference.md) **Context budget and rounds**). Grouping, merging, and per-round rules: same section.

5. **Launch the 8 analysis subagents in parallel** — issue 8 `Task` calls in one assistant message so they run concurrently:

   | Parameter | Value |
   |-----------|-------|
   | `subagent_type` | `"generalPurpose"` |
   | `description` | Short label, e.g. `"Review: Security"` |
   | `prompt` | **Shared: Restrictions** + **Shared: Finding Format** + the agent's section from [agent-prompts.md](agent-prompts.md) + the Code Context block (see **How to construct prompts** there) |

6. **Collect results** — wait for all 8 to return. When a subagent times out or returns empty or unusable output, tell the user and retry that one subagent once with the same prompt; do not retry a second time, and do not retry a subagent that returned a usable report. Then proceed with the available outputs and instruct the integration subagent to record the gap.

7. **Assemble integration inputs** — once per review (not per round), before the integration `Task`:
   - **Stated Intent** — same text used in Step 4 (identical across rounds).
   - **Change Scope** — block with headings **## Change Scope**, **## Changed Files** (every scoped file with `hunks:<N>, +<A>/-<D>`), and **## Diff** (concatenate all `diff --git` blocks from every round; omit file contents). Required for Agent 9 intent alignment per [agent-prompts.md](agent-prompts.md) **Integration agent (9)**.

8. **Launch the integration subagent** — issue a single `Task` call:

   | Parameter | Value |
   |-----------|-------|
   | `subagent_type` | `"generalPurpose"` |
   | `description` | `"Integrate review findings"` |
   | `prompt` | Assemble per [agent-prompts.md](agent-prompts.md) **How to construct prompts** integration steps 1–6: **Shared: Restrictions**; **Shared: Final Report Format** (template fence **and** Matrix-end prohibition — step 2, not `## Shared:` doc headings); **Agent 9** section with heading; `---` + `## Stated Intent` (same as Step 4); `---` + `## Change Scope` (Step 7); `---` + `## Specialist Findings` + all available specialist outputs |

9. **Present the final review** — show the integration subagent's report only through **Agent Agreement Matrix** (verbatim; do not truncate specialist blocks inside the report). **Stop there** — do not append sections forbidden by **Shared: Final Report Format** in [agent-prompts.md](agent-prompts.md) (including in the user-facing reply). If the user asks for ship/hold or merge verdicts, decline in one sentence and point to external reviewer bots. Then offer to drill down into any area.

## Agent roster

| # | Agent | Focus area |
|---|-------|------------|
| 1 | Language Spec | Type safety, idioms, API misuse, deprecation |
| 2 | Refactoring & Patterns | Code smells, SOLID, Martin Fowler's refactoring catalog |
| 3 | DDD | Ubiquitous language, aggregates, value objects, bounded contexts |
| 4 | Clean Architecture | Placement in codebase, layer boundaries, dependency rule |
| 5 | Security | OWASP Top 10, injection, auth, secrets, input validation |
| 6 | Performance | Complexity, N+1, memory, I/O, caching |
| 7 | TDD | t-wada's principles, test efficacy, reliability, testability |
| 8 | Observability | Logging, metrics, tracing, error handling, operability |
| 9 | Integration | Synthesis, eng-practices gaps, deduplication, final report |

## Where formats live

[agent-prompts.md](agent-prompts.md) is the single source of truth for prompt blocks and output templates. Copy each block verbatim; when changing a format, edit that file only.

| Block | Goes into |
|-------|-----------|
| **Shared: Restrictions** | First block of every analysis and integration prompt |
| **Shared: Finding Format** | Each analysis prompt (structure + severity table) |
| **Shared: Final Report Format** | The integration prompt |

## Notes

- **Output language**: match the user's preference (default: 日本語).
- **Codebase exploration**: analysis subagents may `Read` / `Grep` surrounding code for context beyond the diff.
- **Model choice**: omit the `model` parameter so subagents inherit the parent model; if choosing a faster model instead, use `model: "composer-2.5-fast"` on all `Task` calls consistently.
