# Question delivery (my-grill-me)

Preference order (use the **first** channel whose tool is available in the host's tool list):

1. Cursor `AskQuestion` when that tool exists
2. `AskUserQuestion` when that tool exists
3. A **question/options** tool whose schema includes an `options` array (or equivalent) **and** exposes `allowCustom` as a boolean — match the Grok Bot question widget **by that tool name when present**, otherwise the first schema match. If more than one tool qualifies or the match is ambiguous, **skip** step 3 and use step 4.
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

1. **EMPTY** — whitespace-only, no reply, or form dismissed with no text.
2. **GAPS** — names remaining holes, disagreements, open questions, or lists items still to settle; **including** assent followed by blocking gaps (e.g. "yes, but …", "aligned except …").
3. **AFFIRM** — explicit shared-understanding closure with **no** GAPS signals above.
4. **AMBIGUOUS** — none of the above.

| Example reply (EN) | Class |
|--------------------|-------|
| "Looks good, we're aligned." | AFFIRM |
| "Shared understanding reached." | AFFIRM |
| "Mostly yes, but auth flow is still unclear." | GAPS |
| "Yes — however we never decided the rollout order." | GAPS |
| "Hmm" / "not sure" | AMBIGUOUS |
| *(empty)* | EMPTY |

### Session-end response handling (frontier empty)

Track `confirmation_round` starting at **1** each time you deliver the session-end confirmation.

For **each** user response (structured choice or open-ended), in order:

1. Structured **shared understanding reached** → session complete; **stop and wait** (do not implement until asked later).
2. Structured **holes remain** → recompute the preference frontier; **continue** the interview.
3. Else run the **classifier** on open-ended text:
   - **AFFIRM** → same as step 1 (session complete; stop and wait).
   - **GAPS** → same as step 2 (recompute frontier; continue).
   - **EMPTY** or **AMBIGUOUS** → if `confirmation_round` is **1**, set it to **2**, deliver **one** repeat of the session-end confirmation (same substantive options + free-text), then process the next response from step 1; if `confirmation_round` is already **2**, **stop and wait** without marking shared understanding (session not confirmed).

Every classifier outcome on every round (including repeat) maps to a defined next step above; there is no third confirmation attempt.

Never mark the session confirmed without step 1 (structured or **AFFIRM** class).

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
