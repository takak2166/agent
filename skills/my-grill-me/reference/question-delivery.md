# Question delivery (my-grill-me)

## Preference order

Use the **first** channel whose tool is available in the host's tool list:

1. Cursor `AskQuestion` when that tool exists
2. `AskUserQuestion` when that tool exists — **except** for a preference question with **more than four** substantive options in total: skip step 2 for that question and use step 1 if available, otherwise continue from step 3 (see **`AskUserQuestion`**)
3. A **question/options** tool whose schema includes an `options` array (or equivalent) **and** exposes `allowCustom` as a boolean **and** returns answers by stable **`id` or `value`** (not display `label` alone). Qualify by **schema**, not tool display name (e.g. a `SendMessage` widget payload with no distinct matching tool entry does **not** qualify). When the Grok Bot question widget is listed by name and its schema matches, prefer that tool; otherwise use the first schema match among qualifying tools. If **more than one** tool qualifies, use the **earliest** in the host tool list order. If qualification is **ambiguous** or options are **label-only** (no stable answer key), **skip** step 3 and use step 4.
4. Markdown fallback in **this file** (see **Markdown fallback** below)

If step 3 does not match any listed tool, **skip** it and continue to step 4.

Ask in the **conversation language**. Default to single-select. Use multi-select only when the decision is a set.

**Contents:** [Preference order](#preference-order) · [Terms](#terms) · [Free-text / Other](#free-text--other) · [Option descriptions](#option-descriptions-all-channels) · [Session end confirmation](#session-end-confirmation) · [Cursor `AskQuestion`](#cursor-askquestion) · [`AskUserQuestion`](#askuserquestion) · [Step-3 question widget](#step-3-question-widget-grok-bot) · [Markdown fallback](#markdown-fallback)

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

**Recommended answer:** put the first substantive option. Tag its display text `(推奨)` when the conversation is Japanese, `(Recommended)` when it is English; for any other language use `(Recommended)` unless the user already established a different tag locale in the thread. Use the same locale on the markdown **➡️** recommendation line (not on session-end options; see **Session end confirmation**).

| Channel | Where the description goes |
|---------|------------------------------|
| `AskUserQuestion` | `description` (outcome + pros/cons only; recommended tag on `label` only) |
| Cursor `AskQuestion` | Append to `label`: `label — <description>` |
| Step-3 `allowCustom` tool | Prefer separate `description` (or `value` + short `label` + `description`) when the schema provides fields; if only one display string exists, use `label — <description>` and keep `(推奨)` / `(Recommended)` on the label portion only |
| Markdown fallback | `**<letter>** — <short label> — <description>` per structured option |

## Session end confirmation

When **Expected output** calls for the closing confirmation question:

- Present **exactly two substantive** structured options: (1) shared design understanding reached, (2) holes remain. Do **not** offer implement as a structured option. Do **not** tag either option `(推奨)` / `(Recommended)` — closing is neutral, not a preference pick.
- Free-text is **always** required on the active channel (per **Free-text / Other**). Open-ended input is **not** a third substantive option.
- On markdown fallback, list the two substantive options with letters **A** and **B**, then **Other / free text**; only A and B count toward the two substantive options.
- On structured channels, give each closing option a stable **`id` or `value`** and map host returns by that key **before** matching display text:

| Stable key | Meaning | Also accept (after trim) |
|------------|---------|---------------------------|
| `shared_understanding` | Shared design understanding reached | Labels like “shared design understanding reached” only when **no** stable key was returned |
| `holes_remain` | Holes remain | Labels like “holes remain” only when **no** stable key was returned |

### Session-end free-text classifier (deterministic)

When the frontier is empty and the user did **not** pick a substantive structured option, classify the open-ended reply **in order** in the **conversation language** (first match wins; trim whitespace; case-insensitive for Latin). Never treat **AMBIGUOUS** as **AFFIRM** or **GAPS**. Bare **A**/**B** / **Ａ**/**Ｂ** mapping is only in **Session-end response handling** steps 1–2, not via this classifier.

1. **EMPTY** — whitespace-only, no reply, or form dismissed with no text.
2. **GAPS** — names any remaining hole, disagreement, or open question to settle, **at any severity** (still open ≠ production-blocking). **Including** assent followed by gaps (e.g. "yes, but …", "Looks good, but …", "aligned except …").
3. **AFFIRM** — explicit shared-understanding closure with **no** GAPS signals above.
4. **AMBIGUOUS** — none of the above, including short acks with no closure signal (e.g. `OK`, `sure`, bare `はい` / `yes`) unless they match an **AFFIRM** example above.

| Example reply (EN) | Class |
|--------------------|-------|
| "Looks good, we're aligned." | AFFIRM |
| "Shared understanding reached." | AFFIRM |
| "Mostly yes, but auth flow is still unclear." | GAPS |
| "Yes — however we never decided the rollout order." | GAPS |
| "Hmm" / "not sure" | AMBIGUOUS |
| *(empty)* | EMPTY |

| Example (JA) | Class |
|--------------|-------|
| 「了解、認識が揃いました。」 | AFFIRM |
| 「概ね合意ですが、認証フローが未決です。」 | GAPS |
| 「うーん」「わからない」 | AMBIGUOUS |
| *(empty)* | EMPTY |

### Session-end response handling (frontier empty)

**confirmation_attempt** is **1** or **2** within one confirmation **sequence**. Set attempt **1** when you open a new sequence (first session-end confirmation after the frontier went empty; after a **holes remain** outcome — structured option **B** or classifier **GAPS** — and the recomputed frontier is **empty** again; or after an **unconfirmed** stop-and-wait when the user resumes the grill). Delivering the one **repeat** does **not** reset attempt to 1 — it advances 1 → **2**.

For each response to session-end confirmation:

1. **Shared understanding** — host structured key `shared_understanding` (or equivalent stable id/value), or display “shared design understanding reached” when no stable key was returned, or markdown reply that is **only** **A** or full-width **Ａ** after **trim** and stripping surrounding markdown/code decoration (e.g. `` `A` ``, `**A**`) — case-insensitive Latin for A → session complete; **stop and wait** (do not implement until asked later).
2. **Holes remain** — host structured key `holes_remain`, or display “holes remain” when no stable key was returned, or markdown reply **only** **B** or full-width **Ｂ** after the same **trim** and decoration strip — case-insensitive Latin for B → recompute frontier; **continue**.
3. Else run the **classifier** (including markdown text that is not bare **A**/**B**, e.g. `A, but …`):
   - **AFFIRM** → same as step 1 (session complete; stop and wait).
   - **GAPS** → same as step 2 (recompute frontier; continue).
   - **EMPTY** or **AMBIGUOUS** → if attempt **1**, set attempt **2**, deliver **one** repeat (same options + free-text), then handle the next response from step 1; if attempt **2**, **stop and wait** unconfirmed — tell the user once that shared understanding is **not** confirmed, you are waiting, and **implement only after they ask explicitly in a later message**; they may resume the grill when ready.

**Session complete** (same as “confirmed” here) only via step 1 — including classifier **AFFIRM** routed through step 3. Never session-complete on structured **B**, classifier **GAPS**, **EMPTY**, or **AMBIGUOUS**. At most one repeat per sequence.

## Cursor `AskQuestion`

- One call may include the entire preference frontier (no question cap).
- Option count may exceed 4.
- Set `title` to the grill round (for example `Grill round 2`).
- Each question needs stable `id`, `prompt`, and `options` (`id`, `label` with embedded description). Set `allow_multiple` only for set decisions.
- Put the recommended tag on the first option's label (before the ` — ` description suffix).
- Do not add a duplicate free-text option; the host provides one.

## `AskUserQuestion`

- 1–4 questions per call; `header` ≤ 12 characters. Use `AskUserQuestion` **only** when that preference question has **at most four** substantive options total — otherwise **skip** it per **Preference order** (Cursor `AskQuestion`, a qualifying step-3 widget, or markdown). For a question on this channel, list **all** its substantive options (2–4) in **one** call; **do not** split one question across calls. When this channel is skipped for `>4`, leftover substantive options are **not** dropped: they remain separate **derived or follow-on** frontier items and are asked later on a channel that can show them, not as alternate answers to a decision already settled this round. Each option needs `label` + `description` (one line: outcome + pros/cons); recommended tag on `label` only. Do **not** send leftover discrete candidates through host Other.
- Not available in subagents — ask from the parent agent only.
- Same logical round: issue another call for leftover frontier questions after the previous call returns.
- Do not add a duplicate free-text option; host Other is open-ended only.

## Step-3 question widget (Grok Bot)

Apply **only** when **Preference order** step 3 matched that tool (`options` array **and** `allowCustom: true`, same gate as step 3).

- Set `allowCustom: true` on every question.
- Map fields per schema: use `value` (or stable `id`) for the answer key, short `label` for display, and `description` for outcome + pros/cons when the tool separates them. Do **not** rely on `label — description` as the returned value when the host returns the full label string.
- When only one display field exists, use `label — <description>` for rendering but keep `(推奨)` / `(Recommended)` on the label token only.
- Do not list a separate free-text option; `allowCustom` covers open-ended input.

## Markdown fallback

Use only when none of the structured-question tools above are available in the host's tool list:

Add **C**, **D**, … lines when the decision needs more than two substantive structured options (at least two structured lines total).

```
❓ **Q1** - **<title>**: <body>

- **A** — <short label> — <what happens if chosen; pros/cons>
- **B** — <short label> — <what happens if chosen; pros/cons>
- **Other / free text** — Answer in chat with your own wording instead of picking a listed option above.

➡️ <recommended answer — locale per **Option descriptions**; name the letter of the recommended structured option>
```

Every structured line and **Other / free text** must carry its one-line description (label portion may repeat the short label).
