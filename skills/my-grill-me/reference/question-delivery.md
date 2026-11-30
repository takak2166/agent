# Question delivery (my-grill-me)

Preference order (use the **first** channel whose tool is available in the host's tool list):

1. Cursor `AskQuestion` when that tool exists
2. `AskUserQuestion` when that tool exists
3. A question/options tool whose **input schema exposes `allowCustom` as a boolean** on the options payload — match the Grok Bot question widget **by that tool name when present**, otherwise by that schema field (not by informal label shape alone)
4. Markdown fallback in **this file** (see **Markdown fallback** below)

If step 3 does not match any listed tool, **skip** it and continue to step 4.

Ask in the **conversation language**. Default to single-select. Use multi-select only when the decision is a set.

## Terms

- **Substantive structured option:** A listed choice that commits to a specific interview outcome if selected — **excluding** host Other / free-text fields and markdown **Other / free text** lines (parallel open-ended input only, not extra discrete forks).
- **Open-ended input:** Host Other / free-text fields or markdown **Other / free text** — for answers that do not map to a pre-listed substantive option. Do **not** route leftover discrete substantive candidates through open-ended input.

## Free-text / Other

Every grill question — **including session-end confirmation** — must expose a free-text path on the active channel. Never drop free-text to satisfy a two-option preference.

| Channel | Built-in free text? | What to do |
|---------|---------------------|------------|
| Cursor `AskQuestion` | Yes (host "Other") | Do **not** add a duplicate free-text option |
| `AskUserQuestion` | Yes (host "Other") | Do **not** add a duplicate free-text option |
| Step-3 `allowCustom` tool | When `allowCustom: true` | Always set `allowCustom: true`; do **not** add a duplicate free-text option in the option list |
| Markdown fallback | No | Always include an explicit **Other / free text** option |

If a decision is not naturally closed, still invent at least two honest structured options. Open-ended answers use the host's built-in free-text field or markdown **Other / free text** only when the user's answer is not one of the listed substantive options.

**After open-ended input (preference frontier non-empty):** accept it in chat. If the boundary is still unclear, resettle that decision in the **next** logical round. Do not immediately fire a replacement form unless the answer was empty.

**Logical round = the full current preference frontier.** If the tool caps questions per call, split into sequential calls. Do not recompute the tree until that frontier is fully answered.

## Option descriptions (all channels)

Every substantive structured option needs a one-line description: what happens if the user chooses it, plus brief pros and cons.

**Recommended answer:** put the first substantive option. Tag its display text `(推奨)` when the conversation is Japanese, `(Recommended)` when it is English; for any other language use `(Recommended)` unless the user already established a different tag locale in the thread. Session-end confirmation uses the same rule on the first substantive option. Use the same locale on the markdown **➡️** recommendation line.

| Channel | Where the description goes |
|---------|------------------------------|
| `AskUserQuestion` | `description` (outcome + pros/cons only; recommended tag on `label` only) |
| Cursor `AskQuestion` | Append to `label`: `label — <description>` |
| Step-3 `allowCustom` tool | Prefer separate `description` (or `value` + short `label` + `description`) when the schema provides fields; if only one display string exists, use `label — <description>` and keep `(推奨)` / `(Recommended)` on the label portion only |
| Markdown fallback | `**<letter>** — <short label> — <description>` per structured option |

## Session end confirmation

When **Expected output** calls for the closing confirmation question:

- Present **exactly two substantive** structured options: (1) shared design understanding reached, (2) holes remain. Do **not** offer implement as a structured option.
- Free-text is **always** required on the active channel (per **Free-text / Other**). Open-ended input is **not** a third substantive option.
- On markdown fallback, list the two substantive options with letters **A** and **B**, then **Other / free text**; only A and B count toward the two substantive options.

### Session-end free-text classifier (deterministic)

When the frontier is empty and the user did **not** pick a substantive structured option, classify the open-ended reply **in order** (first match wins; case-insensitive on trimmed text):

1. **EMPTY** — whitespace-only or no reply after the confirmation was delivered.
2. **AFFIRM** — explicit closure without naming new blocking gaps, e.g. states shared understanding / alignment / agreement / "no further questions" / equivalent in the conversation language, and does **not** enumerate new unresolved decisions.
3. **GAPS** — names remaining holes, disagreements, open questions, or lists concrete items still to settle (including "almost" plus a but/however clause with substantive gaps).
4. **AMBIGUOUS** — none of the above.

### After session-end answers (frontier empty)

| Class or input | Next step |
|----------------|-----------|
| Structured **shared understanding reached** | Session complete — stop and wait (do not implement until asked later). |
| Structured **holes remain** | Recompute the preference frontier from the answer; continue the interview (see **Design tree** in `SKILL.md`). |
| Free-text class **AFFIRM** | Same as structured shared understanding reached. |
| Free-text class **GAPS** | Same as structured holes remain. |
| Free-text class **AMBIGUOUS** | Deliver **one** repeat of the session-end confirmation (same two substantive options + free-text). Re-run the classifier on the second reply; if still **AMBIGUOUS** or **EMPTY**, **stop and wait** without marking shared understanding (session not confirmed). |
| Free-text class **EMPTY** (first reply only) | Deliver **one** repeat of the session-end confirmation; on second **EMPTY**, **stop and wait** without marking shared understanding. |
| No selection and no text (form dismissed) | Same as **EMPTY**. |

Never silently mark the session confirmed on open-ended input without **AFFIRM** or a structured shared-understanding choice.

## Cursor `AskQuestion`

- One call may include the entire preference frontier (no question cap).
- Option count may exceed 4.
- Set `title` to the grill round (for example `Grill round 2`).
- Each question needs stable `id`, `prompt`, and `options` (`id`, `label` with embedded description). Set `allow_multiple` only for set decisions.
- Put the recommended tag on the first option's label (before the ` — ` description suffix).
- Do not add a duplicate free-text option; the host provides one.

## `AskUserQuestion`

- 1–4 questions per call, 2–4 **substantive** options each. `header` ≤ 12 characters.
- Each option needs `label` + `description` (one line: outcome + pros/cons). Recommended tag on `label` only.
- When more than four substantive candidates exist for one question, include the **four strongest** in this call; deliver the rest in **another `AskUserQuestion` call in the same logical round** (same `header` when possible). Do **not** send leftover discrete candidates through host Other.
- Not available in subagents — ask from the parent agent only.
- Same logical round: issue another call for leftover frontier questions after the previous call returns.
- Do not add a duplicate free-text option; host Other is open-ended only.

## Grok Bot question widget

Apply **only** when step 3 matched (tool name **or** schema exposes `allowCustom: true` on the options object).

- Set `allowCustom: true` on every question.
- Map fields per schema: use `value` (or stable `id`) for the answer key, short `label` for display, and `description` for outcome + pros/cons when the tool separates them. Do **not** rely on `label — description` as the returned value when the host returns the full label string.
- When only one display field exists, use `label — <description>` for rendering but keep `(推奨)` / `(Recommended)` on the label token only.
- Do not list a separate free-text option; `allowCustom` covers open-ended input.

## Markdown fallback

Use only when none of the structured-question tools above are available in the host's tool list:

```
❓ **Q1** - **<title>**: <body>

- **A** — <short label> — <what happens if chosen; pros/cons>
- **B** — <short label> — <what happens if chosen; pros/cons>
(... one line per additional substantive option: **C**, **D**, … as needed — at least two structured lines total ...)
- **Other / free text** — Answer in chat with your own wording instead of picking a listed option above.

➡️ <recommended answer — locale per **Option descriptions**; name the letter of the recommended structured option>
```

Every structured line and **Other / free text** must carry its one-line description (label portion may repeat the short label).
