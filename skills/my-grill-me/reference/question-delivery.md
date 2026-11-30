# Question delivery (my-grill-me)

Preference order (use the **first** channel whose tool is available in the host's tool list):

1. Cursor `AskQuestion` when that tool exists
2. `AskUserQuestion` when that tool exists (Claude Code, OpenCode, …)
3. A host question/options tool that supports `allowCustom: true` — match the Grok Bot question widget **by that tool name when present**, otherwise by capability: the tool schema or documented contract accepts an options payload with `allowCustom: true`
4. Markdown fallback in **this file** (see **Markdown fallback** below)

If step 3 does not match any listed tool, **skip** it and continue to step 4.

Ask in the **conversation language**. Default to single-select. Use multi-select only when the decision is a set.

## Terms

- **Substantive structured option:** A listed choice that commits to a specific interview outcome if selected — **excluding** host Other / free-text fields and markdown **Other / free text** lines (those are parallel free-text paths, not additional substantive options).

## Free-text / Other

Every grill question — **including session-end confirmation** — must expose a free-text path on the active channel. Never drop free-text to satisfy a two-option preference.

| Channel | Built-in free text? | What to do |
|---------|---------------------|------------|
| Cursor `AskQuestion` | Yes (host "Other") | Do **not** add a duplicate free-text option |
| `AskUserQuestion` | Yes (host "Other") | Do **not** add a duplicate free-text option |
| Grok Bot question widget (or step-3 capability match) | Only when `allowCustom: true` | Always set `allowCustom: true`; do **not** add a duplicate free-text option in the option list |
| Markdown fallback | No | Always include an explicit **Other / free text** option |

If a decision is not naturally closed, still invent at least two honest structured options. Freeform answers go through the host's built-in free-text field, or through the markdown **Other / free text** option.

**After Other / freeform (preference frontier non-empty):** accept it in chat. If the boundary is still unclear, resettle that decision in the **next** logical round. Do not immediately fire a replacement form unless the answer was empty.

**Logical round = the full current preference frontier.** If the tool caps questions per call, split into sequential calls. Do not recompute the tree until that frontier is fully answered.

## Option descriptions (all channels)

Every structured option needs a one-line description: what happens if the user chooses it, plus brief pros and cons.

**Recommended answer:** put it first. Tag the label `(推奨)` when the conversation is Japanese, `(Recommended)` when it is English; for any other language use `(Recommended)` unless the user already established a different tag locale in the thread. Use the same locale on the markdown **➡️** recommendation line.

| Channel | Where the description goes |
|---------|------------------------------|
| `AskUserQuestion` | `description` on each option (outcome + pros/cons only; recommended tag stays on `label`) |
| Cursor `AskQuestion` | Append to `label`: `label — <description>` |
| Grok Bot question widget | Append to label text: `label — <description>` |
| Markdown fallback | Append after the choice line: `label — <description>` |

## Session end confirmation

When **Expected output** calls for the closing confirmation question:

- Present **exactly two substantive** structured options: (1) shared design understanding reached, (2) holes remain. Do **not** offer implement as a structured option.
- Free-text is **always** required on the active channel (per **Free-text / Other** above). The free-text path is **not** a third substantive choice.
- On markdown fallback, the list shows A, B, and **Other / free text** lines; only A and B count toward the two substantive options.

### After session-end answers (frontier empty)

Apply when the preference frontier is already empty:

| User input | Next step |
|------------|-----------|
| Structured **shared understanding reached** | Session complete — stop and wait (do not implement until asked later). |
| Structured **holes remain** | Recompute the preference frontier from the answer; continue the interview (see **Session end** in `SKILL.md`). |
| Free-text / Other that **clearly affirms** shared understanding | Treat as **shared understanding reached**. |
| Free-text / Other that **clearly names gaps** or new concerns | Treat as **holes remain** — recompute frontier and continue. |
| Free-text / Other that is **ambiguous** | Do **not** silently end. Continue with at least one clarifying preference question in the **next** logical round (frontier may be non-empty again). |
| Empty free-text or no selection (form skipped without input) | Ask once for clarification via the active channel; do not end the session. |

Never silently end the grill on session-end free-text without mapping to shared understanding or continuing for holes / clarification.

## Cursor `AskQuestion`

- One call may include the entire preference frontier (no question cap).
- Option count may exceed 4.
- Set `title` to the grill round (for example `Grill round 2`).
- Each question needs stable `id`, `prompt`, and `options` (`id`, `label` with embedded description). Set `allow_multiple` only for set decisions.
- Put the recommended tag on the first option's label (before the ` — ` description suffix).
- Do not add a duplicate free-text option; the host provides one.

## `AskUserQuestion` (Claude Code, OpenCode, …)

- 1–4 questions per call, 2–4 options each. `header` ≤ 12 characters.
- Each option needs `label` + `description` (one line: outcome if chosen + pros/cons). Put the recommended tag on the first option's `label` only (per **Option descriptions**); do **not** duplicate it in `description`.
- Collapse to 4 options; leftover candidates go through host Other / free text.
- Not available in subagents — ask from the parent agent only.
- Same logical round: issue another call for leftover frontier questions after the previous call returns.
- Do not add a duplicate free-text option; the host provides one.

## Grok Bot question widget

Apply this section **only** when step 3 matched (widget name in the tool list **or** capability match for `allowCustom`). Otherwise fall through to markdown fallback.

- Set `allowCustom: true` on every question.
- Append descriptions to each option label: `label — <description>`.
- Put the recommended tag on the first option's label (before the ` — ` description suffix).
- Do not list a separate free-text option; `allowCustom` covers it.

## Markdown fallback

Use only when none of the structured-question tools above are available in the host's tool list:

```
❓ **Q1** - **<title>**: <body>

- **A** — <what happens if chosen; pros/cons>
- **B** — <what happens if chosen; pros/cons>
- **Other / free text** — State your own answer in chat instead of picking A or B.

➡️ <recommended answer — same locale as labels: (推奨) on first option when Japanese, (Recommended) when English or other languages per Option descriptions>
```

Every listed option (including **Other / free text**) must carry its one-line description.

