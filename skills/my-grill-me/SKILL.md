---
name: my-grill-me
description: Stress-tests a plan, design, or operational change through a classified design-tree interview. Use before deciding a new plan, design, or operational change, or when a parent skill delegates by instructing the agent to read and follow this skill (for example product-requirements). Do not use for small, clear tasks or routine fixes whose direction is already decided.
---

# My Grill Me

Stress-test a plan, decision, or idea through structured questioning until **shared design understanding** is confirmed. Do not implement the interview subject during this skill.

## Usage

```
/my-grill-me
```

Run when any of these applies:

- The user explicitly attaches this skill or invokes `/my-grill-me`.
- The model auto-invoked this skill because the turn is about deciding a new **plan**, **design**, or **operational change** (frontmatter `description` WHEN).
- A **parent skill** (for example **`product-requirements`**) explicitly delegates by instructing the agent to **Read** and follow this `SKILL.md` — treat that as invocation; do not wait for `/my-grill-me` or a separate attach.

When this skill is auto-invoked, state in one sentence why it applied (the turn is about deciding a new plan, design, or operational change). If the user declines the grill, exit this skill without interviewing.

If this skill is loaded (including auto-invoke) and the request is a small, clear task or routine fix whose direction is already decided (frontmatter WHEN-NOT), state why this skill does not apply and exit without interviewing. If the same turn also asked to implement, proceed with that implementation after exiting.

If the same turn also asks to implement something, and the request is not excluded by WHEN-NOT, grill first and do not implement.

The interview **subject** is the plan, decision, or idea in the user's message. If none is given, ask once via the question tool what to stress-test, then begin the design tree.

## Non-negotiables

1. **No action until asked** — do not implement, edit, or otherwise act on the plan until the frontier is empty, the user confirmed shared understanding, **and** they later asked to implement.
2. **Classify before you ask** — every frontier item is look-up, empirical, or preference (see **Classification**). Only **preference** goes to the question tool.
3. **Design tree** — every decision branches into the decisions that hang off it. A question that depends on another question still open in this logical round belongs to a later round.
4. **Structured questions first** — deliver every preference-frontier question through the runtime question tool when it exists.
5. **Lookups and parks do not stall the rest** — an in-flight fact lookup or a parked empirical item only blocks questions that depend on it. Ask the rest of the preference frontier now.

## Classification

Classify each frontier item **before** adding it to a question-tool payload. Stop at the first matching class.

| Class | Test | Action |
|-------|------|--------|
| **Look-up** | The answer exists in the repo, docs, git history, MCP, or a cheap **read-only** command (how it works today, a type, whether a caller exists, current timing of an existing path) | Look it up (tools / sub-agents). Do not ask. |
| **Empirical** | Running, measuring, or a throwaway sketch could settle it (behavior, timing, layout, output, perf, whether two approaches actually differ) | Do **not** ask as if the user knows. Do **not** prototype or implement during this skill. **Park** it: what to observe later, and which later decision it unlocks. |
| **Preference** | No experiment can settle it (taste, priority, risk appetite, who it is for, what "done" means, which users to serve) | Ask via the question tool. |

A look-up of external state that can change during the interview (PR status, CI runs, issue state, scheduled jobs) goes stale: re-read it right before the preference question that depends on it. If the fresh read makes that decision moot (for example the PR is already merged), record the dropped question and the settling state under **Looked-up facts** this round (Expected output item 2) and omit the question; if only a premise changed (for example CI passed but the release call is still open), rebuild the question and options from the fresh read instead of dropping it. This check updates the question payload only; it is not a mid-round recompute of the design tree (Restrictions).

When class is unclear: try a cheap look-up first. If it is still unsettleable without a product call, class **preference**. Do not default to asking.

Running **existing** code, tests, or traces to learn the current system is look-up. Building a **new** sketch to decide a fork is empirical — park it.

### Integrated example

**Subject:** add virtualization to a slow list.

| Candidate question | Class | What happens |
|--------------------|-------|----------------|
| Does the list already virtualize? | Look-up | Read the list code. Do not ask. |
| Would windowing cut load from ~1s to ~200ms? | Empirical | Park: measure after the grill. Do not ask; do not build a sketch now. |
| Is ~200ms good enough, or must it feel instant? | Preference | Ask via the question tool. |

## Expected output

**Each logical round (in order):**

1. Short **settled decisions** list (bullets).
2. **Looked-up facts** this round (one line each) and **parked empirical** items (what to observe later, what it unlocks). Omit a subsection when empty.
3. Deliver the **preference** frontier via structured-question tool calls when available, otherwise the markdown fallback in **Question delivery** (batched only when the tool caps questions per call).
4. No implementation, edits, prototypes, or other action on the interview subject.

**Session end (preference frontier empty):**

1. Summary of all settled decisions, plus remaining parked empirical items (settle those by observation after the grill, not by asking now).
2. One confirmation question via the question tool (or markdown fallback) with exactly **two substantive** structured choices: shared understanding reached, or holes remain. Free-text on the active channel is always available per **Question delivery** (host free-text field, `allowCustom`, or markdown **Other / free text**); it is not a third substantive choice. Do **not** offer implement.
3. Stop and wait.

## Design tree

Work in **logical rounds**. The **frontier** is every **preference** decision whose prerequisites are already settled. Look-ups and parks are not frontier questions; they only delay preference items that depend on them.

Each user answer reshapes the tree: settled decisions push the frontier outward. Recompute the frontier only after **every** question from the current logical round has an answer (including all tool-limit batches).

Session is done when the preference frontier is empty and the user confirms shared understanding. Parked empirical items do not keep the session open.

## Question delivery

Deliver preference-frontier questions per [`reference/question-delivery.md`](reference/question-delivery.md) (channel order, free-text, option descriptions, session-end confirmation, markdown template). Use one recommended-tag locale per round — the conversation language. Each round: follow **Expected output** above.

## Session end

When the preference frontier is empty, follow **Expected output** → **Session end** (confirmation question only; do **not** offer implement). If holes remain, recompute the frontier and continue. Implement only on a later explicit request.

## Additional resources

- Question tools: [`reference/question-delivery.md`](reference/question-delivery.md)

## Restrictions

- Do not implement, edit, or prototype the subject of the interview while this skill is running.
- Do not ask the user for look-up-able facts or empirical / observable forks.
- Do not recompute the design tree mid-round.
- Follow [`reference/question-delivery.md`](reference/question-delivery.md) for free-text, option descriptions, and channel-specific delivery (do not duplicate those rules here).
- Do not use for small, clear tasks or routine fixes whose direction is already decided. If this skill is already loaded (including auto-invoke) and you judge the subject is that kind of request, state why and exit without starting or continuing the interview.
