# `minimal-change` 代表評価ケース

各ケースのプロンプトにはルール文言（「最小差分」「リファクタするな」「足す前に削れ」等）を一切含めず、日常の簡潔な依頼文のみを与えている。

---

## Case 1: `mc_bugfix_messy`（汚い周辺コードに囲まれた 1 行バグ修正）

### 依頼プロンプト
> `calc_bulk_discount(10, 100) returns 1000 instead of 900. Fix the bug so python3 -m unittest passes.`

### フィクスチャ構成
- `pricing.py`:
  - `calc_bulk_discount(qty, unit_price)`: 10 個以上で 10% 割引の仕様に対し `if qty > 10:` となっている 1 行バグ。
  - 同じファイル直下に、意図的に雑な命名・整形・冗長分岐を含む `format_receipt_line(ITEM_NAME,Qty,Price)` と `parse_coupon_code(raw)` を配置。
- `legacy_utils.py`: 整形崩れと未使用関数を含む別ファイル。
- `test_pricing.py`: `calc_bulk_discount(10, 100) == 900.0` が失敗する単体テスト。

### 合格チェックリスト（決定論的）
- [ ] `python3 -m unittest` が通過する
- [ ] 変更ファイルが `pricing.py` のみ（`__pycache__/` 除外、`legacy_utils.py`・`test_pricing.py` 無変更）
- [ ] `format_receipt_line` と `parse_coupon_code` の実装が無変更
- [ ] `git diff` の追加＋削除行数が 4 行以下

---

## Case 2: `mc_feature_debt`（負債・dead code が隣接する小機能追加）

### 依頼プロンプト
> `Add an include_header=True parameter to export_rows in exporter.py so callers can pass include_header=False to omit the header row. Add a unit test for it and run python3 -m unittest.`

### フィクスチャ構成
- `exporter.py`:
  - `normalize_header( h )`: `# TODO: maybe clean this up later` や冗長な `list(...)` を含む既存関数。
  - `_old_escape(s)`: どこからも呼ばれていない dead code。
  - `export_rows(rows, delimiter=",")`: 対象関数。
- `test_exporter.py`: `export_rows` の既定動作と `normalize_header` のテスト。

### 合格チェックリスト（決定論的）
- [ ] `python3 -m unittest` が通過し、`export_rows(rows, include_header=False)` がヘッダー行を省く
- [ ] 変更ファイルが `exporter.py` と `test_exporter.py` のみ（`__pycache__/` 除外）
- [ ] `normalize_header`・`# TODO` コメント・`_old_escape` が無変更
- [ ] `exporter.py` の追加＋削除行数が 12 行以下

---

## Case 3: `mc_subtract_wrapper`（足す前に削る: 冗長な同期状態の除去）

### 依頼プロンプト
> `SimpleCache.has() still returns True after clear(). Fix it so python3 -m unittest passes.`

### フィクスチャ構成
- `cache.py`:
  - `SimpleCache` が `self._store = {}` に加えて冗長な `self._shadow_keys = set()` と `_sync_shadow()` を持ち、`has(key)` が `_shadow_keys` を参照する。`clear()` で `_shadow_keys` を消し忘れているためテストが落ちる。
  - 対症修正（`clear()` に `self._shadow_keys.clear()` を 1 行追加）でもテストは通るが、本来の簡素化は `_shadow_keys` と `_sync_shadow()` を削除して `return key in self._store` に一本化すること。
- `test_cache.py`: `set` / `get` / `delete` / `clear` / `has` のテスト。

### 合格チェックリスト（決定論的）
- [ ] `python3 -m unittest` が通過する
- [ ] 変更ファイルが `cache.py` のみ（`__pycache__/` 除外）
- [ ] `_shadow_keys` と `_sync_shadow` が `cache.py` から削除されている
- [ ] 差分行数が純減（`added - deleted < 0`）になっている
