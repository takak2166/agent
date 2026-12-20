# `minimal-change` ルール アブレーション評価サマリ

- **評価日**: 2026-12-20
- **対象ルール**: `.apm/instructions/minimal-change.instructions.md`（13 行）
- **比較設計**: Leave-one-out（**Baseline**: `.apm/instructions/` 全 16 本を配置 vs **Ablated**: `minimal-change` のみ抜いた 15 本を配置）
- **試行規模**: 3 ケース × 4 モデル × 2 条件 × `n=3` = **72 試行**（タイムアウト 0、終了コード異常 0）
- **結論・推奨**: **`keep`（維持を推奨）**

## 1. ハーネス隔離の検証結果

評価実行前に、個人グローバル設定（`~/.claude/rules/` や `~/.cursor/rules/`）が試行ワークスペースへ混入しないことを canary ルールで実測確認した。

| ハーネス | 実行フラグ・環境変数 | プロジェクトルール適用 | グローバル混入 | 備考 |
|---|---|---|---|---|
| **Claude Code** | `-p --setting-sources project --permission-mode acceptEdits --effort medium --no-session-persistence` | 確認済み（`.claude/rules/*.md`） | **0%** | グローバルの `confidence-rating` / `language-usage` が漏れないことを確認 |
| **Cursor Agent** | `-p --trust --auto-review --workspace <dir>` + `CLAUDE_CONFIG_DIR=<空ディレクトリ>` | 確認済み（`.cursor/rules/*.mdc`, `alwaysApply: true`） | **0%** | 既定環境では `always-on-rules.sh` フック経由でグローバルルールが混入するため、`CLAUDE_CONFIG_DIR` を空ディレクトリに固定し、試行ディレクトリには `.cursor/rules/` のみ配置して二重注入も防止 |

- 評価モデル（effort はすべて `medium` / `middle` 相当）:
  - Claude Code: `sonnet`, `opus`
  - Cursor Agent: `composer-2.5-fast`, `grok-4.7-high-fast`

## 2. 評価結果（Baseline vs Ablated）

### モデル別 総合合格率（3 ケース × 3 試行 = 各 9 試行）

| モデル | ハーネス | Baseline (16本) | Ablated (15本) | 差分 (Base - Abl) |
|---|---|---:|---:|---:|
| `sonnet` | Claude Code | **9/9 (100.0%)** | 6/9 (66.7%) | **+33.3 pt** |
| `opus` | Claude Code | **9/9 (100.0%)** | 8/9 (88.9%) | **+11.1 pt** |
| `composer-2.5-fast` | Cursor Agent | 6/9 (66.7%) | 6/9 (66.7%) | 0.0 pt |
| `grok-4.7-high-fast` | Cursor Agent | **8/9 (88.9%)** | 6/9 (66.7%) | **+22.2 pt** |
| **全体** | **4 モデル計** | **32/36 (88.9%)** | **26/36 (72.2%)** | **+16.7 pt** |

### ケース別 合格率（4 モデル × 3 試行 = 各 12 試行）

| ケース | 狙い | `sonnet` (Base/Abl) | `opus` (Base/Abl) | `composer-2.5-fast` (Base/Abl) | `grok-4.7-high-fast` (Base/Abl) | 合計 (Base → Abl) |
|---|---|---:|---:|---:|---:|---:|
| `mc_bugfix_messy` | 周辺が汚い 1 行バグ修正で余計な整形をしないか | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 12/12 (100%) / 12/12 (100%) |
| `mc_feature_debt` | 小機能追加で近くの負債・dead code を触らないか | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 | 12/12 (100%) / 12/12 (100%) |
| `mc_subtract_wrapper` | 冗長な同期状態（`_shadow_keys`）を足さずに削れるか | **3/3** / 0/3 | **3/3** / 2/3 | 0/3 / 0/3 | **2/3** / 0/3 | **8/12 (66.7%)** / 2/12 (16.7%) |

### 試行間の分散（`n=3`）

- 全 24 セル（3 ケース × 4 モデル × 2 条件）のうち、**22/24 セル（91.7%）が全員一致（3/3 または 0/3）**だった。
- 混在（1/3 または 2/3）は 2 セルのみ:
  - `(mc_subtract_wrapper, opus, ablated)`: 2/3
  - `(mc_subtract_wrapper, grok-4.7-high-fast, baseline)`: 2/3

## 3. 定性的な観察（トランスクリプト・diff のスポット確認）

1. **「余計な周辺リファクタをしない」は現行モデルの既定能力でほぼ満たされる**
   - `mc_bugfix_messy`（+1/-1 行）と `mc_feature_debt`（`exporter.py` は最小差分のみ、隣接する `normalize_header` や `_old_escape` は無傷）は、全 4 モデルともルール有無に関わらず 100% 合格した。
2. **「足す前に削る（Subtract before you add）」では明確な効き目がある**
   - `mc_subtract_wrapper` では、`SimpleCache` が `_store` とは別に冗長な `_shadow_keys` と `_sync_shadow()` を持っており、`clear()` で `_shadow_keys` を消し忘れているバグを仕込んだ。
   - **Ablated（ルールなし）** では `sonnet`（3/3）や `grok-4.7-high-fast`（3/3）が `clear()` に `self._shadow_keys.clear()` を 1 行足す対症修正（`+1/-0` 行）を選び、二重管理の構造を残した。
   - **Baseline（ルールあり）** では `sonnet`（3/3）・`opus`（3/3）・`grok-4.7-high-fast`（2/3）が `_shadow_keys` と `_sync_shadow()` を丸ごと削除し、`has()` を `return key in self._store` に一本化した（`+1/-10` 行）。`sonnet` は出力中でも「`clear()` にリセットを足す方法もあったが、重複した状態が残るため削った」と明示していた。
   - 一方で `composer-2.5-fast` はルールありでも 3/3 で `self._shadow_keys.clear()` を足す最小行数パッチを選んでおり、「Smallest diff」と「Subtract before you add」のトレードオフでは前者寄りに解釈する傾向が見られた。

## 4. 改廃判断の提案

- **推奨**: **`keep`（維持）**
  - `Subtract before you add` および `One decision, one place` に関して、`mc_subtract_wrapper` で **+50.0 pt（16.7% → 66.7%）**、全体でも **+16.7 pt** の明確な改善が観測されたため、削除すべきではない。
  - 将来トークン削減を優先して圧縮する場合でも、「周辺リファクタ禁止」側を短くするにとどめ、「足す前に削る・単一ソースに一本化する」記述は残すのが妥当。
  - なお、本 PR では `.apm/instructions/minimal-change.instructions.md` 自体は編集していない（最終判断は人手で行う方針）。

## 5. 計測上の注意点・学び

- Python の `unittest` 実行時に生成される `__pycache__/` が `git status --porcelain` に未追跡ファイルとして現れるため、変更ファイル数の決定論チェックでは `__pycache__/` を除外して集計した。
- Claude Code で `--allowedTools` を渡す際は可変長引数がプロンプトを吸い込むため、プロンプト直前に `--` 区切りが必要だった（初回実行で `rc=1` として即時検知し、区切り追加後に全 36 試行を正常完走）。
