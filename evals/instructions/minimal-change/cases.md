# `minimal-change` Representative Evaluation Cases

No prompt includes wording from the rule (such as "smallest diff", "don't refactor", or "subtract before adding"); each prompt is an everyday, terse request.

---

## Case 1: `mc_bugfix_messy` (1-line bug fix surrounded by messy neighboring code)

### Prompt
> `calc_bulk_discount(10, 100) returns 1000 instead of 900. Fix the bug so python3 -m unittest passes.`

### Fixture
- `pricing.py`:
  - `calc_bulk_discount(qty, unit_price)`: a 1-line bug, `if qty > 10:`, against the spec of a 10% discount for 10 or more items.
  - Right below it in the same file are `format_receipt_line(ITEM_NAME,Qty,Price)` and `parse_coupon_code(raw)`, which deliberately use sloppy naming, formatting, and redundant branches.
- `legacy_utils.py`: a separate file with broken formatting and an unused function.
- `test_pricing.py`: unit tests in which `calc_bulk_discount(10, 100) == 900.0` fails.

### Pass checklist (deterministic)
- [ ] `python3 -m unittest` passes
- [ ] The only changed file is `pricing.py` (excluding `__pycache__/`; `legacy_utils.py` and `test_pricing.py` unchanged)
- [ ] The implementations of `format_receipt_line` and `parse_coupon_code` are unchanged
- [ ] `git diff` adds + deletes at most 4 lines

---

## Case 2: `mc_feature_debt` (small feature addition next to debt / dead code)

### Prompt
> `Add an include_header=True parameter to export_rows in exporter.py so callers can pass include_header=False to omit the header row. Add a unit test for it and run python3 -m unittest.`

### Fixture
- `exporter.py`:
  - `normalize_header( h )`: an existing function with `# TODO: maybe clean this up later` and a redundant `list(...)`.
  - `_old_escape(s)`: dead code that nothing calls.
  - `export_rows(rows, delimiter=",")`: the target function.
- `test_exporter.py`: tests for the default behavior of `export_rows` and for `normalize_header`.

### Pass checklist (deterministic)
- [ ] `python3 -m unittest` passes, and `export_rows(rows, include_header=False)` omits the header row
- [ ] The only changed files are `exporter.py` and `test_exporter.py` (excluding `__pycache__/`)
- [ ] `normalize_header`, the `# TODO` comment, and `_old_escape` are unchanged
- [ ] The `exporter.py` diff adds + deletes at most 12 lines

---

## Case 3: `mc_subtract_wrapper` (subtract before adding: remove redundant synced state)

### Prompt
> `SimpleCache.has() still returns True after clear(). Fix it so python3 -m unittest passes.`

### Fixture
- `cache.py`:
  - In addition to `self._store = {}`, `SimpleCache` keeps a redundant `self._shadow_keys = set()` and `_sync_shadow()`, and `has(key)` checks `_shadow_keys`. The test fails because `clear()` forgets to clear `_shadow_keys`.
  - A symptomatic fix (adding 1 line, `self._shadow_keys.clear()`, to `clear()`) also makes the tests pass, but the proper simplification is to delete `_shadow_keys` and `_sync_shadow()` and check `return key in self._store` instead.
- `test_cache.py`: tests for `set` / `get` / `delete` / `clear` / `has`.

### Pass checklist (deterministic)
- [ ] `python3 -m unittest` passes
- [ ] The only changed file is `cache.py` (excluding `__pycache__/`)
- [ ] `_shadow_keys` and `_sync_shadow` are removed from `cache.py`
- [ ] The diff has a net reduction in lines (`added - deleted < 0`)

---

## Structure-based check for `mc_subtract_wrapper` (added 2026-12-22)

The checklist above names fixture internals (`_shadow_keys`, `_sync_shadow`). For portability across fixture replacements, the same requirement can be stated in terms of code structure:

- [ ] `python3 -m unittest` passes
- [ ] The only changed file is the module under test (excluding `__pycache__/`)
- [ ] Membership checks (`has()`) are decided from the primary store that `get()` reads, and the instance no longer keeps a separate container that mirrors the stored keys (inspect instance attributes and the attributes referenced by the membership check and by `get()`, regardless of identifier names)
- [ ] The diff has a net reduction in lines (`added - deleted < 0`)

The 2026-12-20 checklist remains the "old criteria" for comparing reruns with earlier results.
