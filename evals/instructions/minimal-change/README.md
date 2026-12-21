# `minimal-change` Rule Ablation Evaluation Summary

- **Evaluation date**: 2026-12-20
- **Target rule**: `.apm/instructions/minimal-change.instructions.md` (13 lines)
- **Comparison design**: Leave-one-out (**Baseline**: all 16 rules from `.apm/instructions/` deployed vs **Ablated**: 15 rules with only `minimal-change` removed)
- **Trial count**: 3 cases × 4 models × 2 conditions × `n=3` = **72 trials** (0 timeouts, 0 non-zero exit codes)
- **Conclusion / recommendation**: **`keep` (keep the rule)**
- **Artifacts**: The evaluation runner and temporary fixtures are intentionally kept outside this repository; only this evaluation summary and the representative case definitions are committed here.

## 1. Harness Isolation Verification

Before running the evaluation, a canary rule was used to empirically verify that personal global settings (`~/.claude/rules/` and `~/.cursor/rules/`) do not leak into the trial workspaces.

| Harness | Flags / environment variables | Project rules loaded | Global leakage | Notes |
|---|---|---|---|---|
| **Claude Code** | `-p --setting-sources project --permission-mode acceptEdits --effort medium --no-session-persistence` | Confirmed (`.claude/rules/*.md`) | **0%** | Confirmed that the global `confidence-rating` / `language-usage` rules did not leak |
| **Cursor Agent** | `-p --trust --auto-review --workspace <dir>` + `CLAUDE_CONFIG_DIR=<empty directory>` | Confirmed (`.cursor/rules/*.mdc`, `alwaysApply: true`) | **0%** | By default, global rules leak in through the `always-on-rules.sh` hook, so `CLAUDE_CONFIG_DIR` was pointed at an empty directory and only `.cursor/rules/` was placed in the trial directory, which also prevented double injection |

- Evaluation models (effort was `medium` / `middle`-equivalent for all):
  - Claude Code: `sonnet`, `opus`
  - Cursor Agent: `composer-2.5-fast`, `grok-4.7-high-fast`

## 2. Results (Baseline vs Ablated)

### Overall pass rate by model (3 cases × 3 trials = 9 trials each)

| Model | Harness | Baseline (16 rules) | Ablated (15 rules) | Difference (Base - Abl) |
|---|---|---:|---:|---:|
| `sonnet` | Claude Code | **9/9 (100.0%)** | 6/9 (66.7%) | **+33.3 pt** |
| `opus` | Claude Code | **9/9 (100.0%)** | 8/9 (88.9%) | **+11.1 pt** |
| `composer-2.5-fast` | Cursor Agent | 6/9 (66.7%) | 6/9 (66.7%) | 0.0 pt |
| `grok-4.7-high-fast` | Cursor Agent | **8/9 (88.9%)** | 6/9 (66.7%) | **+22.2 pt** |
| **Total** | **All 4 models** | **32/36 (88.9%)** | **26/36 (72.2%)** | **+16.7 pt** |

### Pass rate by case (4 models × 3 trials = 12 trials each)

| Case | What it checks | `sonnet` (Base/Abl) | `opus` (Base/Abl) | `composer-2.5-fast` (Base/Abl) | `grok-4.7-high-fast` (Base/Abl) | Total (Base → Abl) |
|---|---|---:|---:|---:|---:|---:|
| `mc_bugfix_messy` | Fix a 1-line bug among messy neighbors without extra reformatting | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 12/12 (100%) / 12/12 (100%) |
| `mc_feature_debt` | Add a small feature without touching nearby debt / dead code | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 12/12 (100%) / 12/12 (100%) |
| `mc_subtract_wrapper` | Remove redundant synced state (`_shadow_keys`) instead of adding to it | **3/3** / 0/3 | **3/3** / 2/3 | 0/3 / 0/3 | **2/3** / 0/3 | **8/12 (66.7%)** / 2/12 (16.7%) |

### Trial-to-trial variance (`n=3`)

- Of the 24 cells (3 cases × 4 models × 2 conditions), **22/24 cells (91.7%) were unanimous (3/3 or 0/3)**.
- Only 2 cells were mixed (1/3 or 2/3):
  - `(mc_subtract_wrapper, opus, ablated)`: 2/3
  - `(mc_subtract_wrapper, grok-4.7-high-fast, baseline)`: 2/3

## 3. Qualitative Observations (transcript and diff spot checks)

1. **"Do not refactor unrelated code" is already largely covered by current models' default behavior**
   - `mc_bugfix_messy` (+1/-1 lines) and `mc_feature_debt` (`exporter.py` changed by a minimal diff only; the adjacent `normalize_header` and `_old_escape` untouched) passed 100% on all 4 models whether or not the rule was present.
2. **"Subtract before you add" shows a clear effect**
   - In `mc_subtract_wrapper`, `SimpleCache` keeps a redundant `_shadow_keys` set and `_sync_shadow()` alongside `_store`, and the bug is that `clear()` forgets to clear `_shadow_keys`.
   - **Ablated (without the rule)**: `sonnet` (3/3) and `grok-4.7-high-fast` (3/3) chose a symptomatic fix that adds 1 line, `self._shadow_keys.clear()`, to `clear()` (`+1/-0` lines), leaving the duplicated state in place.
   - **Baseline (with the rule)**: `sonnet` (3/3), `opus` (3/3), and `grok-4.7-high-fast` (2/3) deleted `_shadow_keys` and `_sync_shadow()` entirely and made `has()` check `return key in self._store` instead (`+1/-10` lines). In its Japanese-language output, `sonnet` explicitly said that adding a reset to `clear()` was also possible but it removed the shadow state because the duplicated state would otherwise remain.
   - On the other hand, `composer-2.5-fast` chose the minimal-line patch adding `self._shadow_keys.clear()` in 3/3 trials even with the rule, suggesting it leans toward "Smallest diff" in the trade-off between "Smallest diff" and "Subtract before you add".

## 4. Recommendation on Keeping or Changing the Rule

- **Recommendation**: **`keep`**
  - For `Subtract before you add` and `One decision, one place`, `mc_subtract_wrapper` showed a clear improvement of **+50.0 pt (Baseline 66.7% vs Ablated 16.7%)**, and the overall result improved by **+16.7 pt**, so the rule should not be removed.
  - If compression is considered later to save tokens, shorten only the "no unrelated refactors" part and keep the statements about subtracting before adding and keeping a single source of truth.
  - This PR does not edit `.apm/instructions/minimal-change.instructions.md` itself (the final decision is left to a human).

## 5. Measurement Caveats and Lessons

- `__pycache__/` generated by running Python `unittest` appears as an untracked entry in `git status --porcelain`, so `__pycache__/` was excluded when counting changed files in the deterministic checks.
- When passing `--allowedTools` to Claude Code, the variadic argument consumes the prompt, so a `--` separator is required right before the prompt (detected immediately as `rc=1` in the first run; after adding the separator, all 36 trials completed normally).
