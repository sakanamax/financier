# 程式語言 Linter 工具鏈規範 (Language Linter Specification)

> 最後更新：2026-11-28
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

適用情境：任何由 AI 工具協作或多人共同維護的軟體專案，作為各程式語言「第一道靜態語法與品質檢查（Static Analysis）」之標準選型與執行依據。

本規範支援掛載為自動化 Stop Hook（如 `.agents/scripts/check_language_linter.py`）：透過「僅掃描本次 Git 新增／修改檔案」與「環境自適應分級（有 `.venv` 指引安裝 `ruff`、無 `.venv` 退回 `ast.parse`；Shell 必跑 `-n` 並於具備 `shellcheck` 時攔截 `error` 等級錯誤）」，徹底避免歷史舊檔無窮迴圈與環境缺套件卡死問題。

---

## 核心原則

1. **用哪種語言，就配哪種語言的標準 Linter**：凡專案新增或修改某程式語言之檔案，應使用該語言對應之標準 Linter 進行毫秒級靜態檢查，在進入單元測試（Unit Test）與品管腳本（QA）前先攔截語法錯誤、未定義變數與死程式碼。
2. **單一語言、唯一首選工具（Rust 核心優先）**：避免傳統多套件疊床架屋（例如同時裝 Flake8 + Black + isort），優先選用高速、零配置或單一設定檔之現代 Linter。
3. **嚴格環境隔離**：所有需要安裝的 Linter 必須安裝於專案本地虛擬環境（如 Python `.venv`、Node `node_modules`），**禁止使用全域安裝（如全域 `pip install`）污染系統環境**。
4. **先擋錯誤（Error），不強求舊檔全量排版（Formatting）**：對既有專案執行 Linter 時，優先修正「語法錯誤、未定義變數、未使用之 import、明顯邏輯瑕疵」，避免無故對未修改的舊檔案進行全檔排版而產生大量無意義的 Git diff。

---

## 各程式語言標準 Linter 對照表

只要專案中使用以下語言或檔案格式，應依本表選用對應之標準 Linter：

| 語言 / 檔案類型 | 副檔名 | 標準指定 Linter | 安裝位置與隔離要求 | 標準檢查指令 |
| :--- | :--- | :--- | :--- | :--- |
| **Python** | `*.py` | **`ruff`** | 必須安裝於專案 `.venv`<br>（`.venv/bin/pip install ruff`） | 有設定檔：`.venv/bin/ruff check <目標路徑>`<br>無設定檔：`.venv/bin/ruff check --no-cache --select E,F,B --ignore E501,B008,E402,B905 <目標路徑>` |
| **JavaScript / TypeScript（無打包工具之輕量專案）** | `*.js`, `*.mjs` | **`node --check`** | 使用系統既有 Node.js runtime（免額外安裝套件） | `node --check <檔案路徑>` |
| **JavaScript / TypeScript（含 `package.json` 之工程專案）** | `*.js`, `*.jsx`, `*.ts`, `*.tsx` | **`@biomejs/biome`**（首選）或 **`eslint`** | 安裝於專案 `devDependencies` | `npx biome check <目標路徑>` 或 `npx eslint <目標路徑>` |
| **Shell Script** | `*.sh`, `*.bash`, `*.zsh` | 基礎：**`bash -n` / `zsh -n`**<br>進階：**`shellcheck`** | `bash -n` 內建免裝；`shellcheck` 由系統套件管理提供 | `bash -n <檔案路徑>`<br>`shellcheck <檔案路徑>` |
| **HTML / CSS** | `*.html`, `*.css` | **`stylelint`** / **`htmlhint`**（前端工程按需啟用） | 安裝於專案 `devDependencies` | `npx htmlhint <檔案路徑>` |
| **Markdown** | `*.md` | **`markdownlint-cli2`**（文件型專案按需啟用） | 透過 `npx` 或本地開發依賴執行 | `npx markdownlint-cli2 "**/*.md"` |
| **SQL / BigQuery / dbt** | `*.sql` | **`sqlfluff`** | 安裝於專案 `.venv` | `.venv/bin/sqlfluff lint <目標路徑>` |
| **Dockerfile / YAML** | `Dockerfile`, `*.yml`, `*.yaml` | **`hadolint`** / **`yamllint`** | 容器化或 CI/CD 密集專案按需啟用 | `yamllint <檔案路徑>` |

---

## 各主力語言設定與執行細則

### 1. Python (`ruff`)

- **為什麼選 `ruff`**：以 Rust 編寫，執行速度比傳統 Flake8 / Pylint 快 10～100 倍，單一工具即可涵蓋語法錯誤（`E` / `F`）、import 排序（`I`）與常見 Bug 防護（`B`）。
- **最小建議設定（可寫入 `pyproject.toml` 或 `ruff.toml`）**：
  ```toml
  [tool.ruff]
  line-length = 100
  target-version = "py311"

  [tool.ruff.lint]
  # E/F: Pyflakes 與基礎語法錯誤, B: flake8-bugbear 常見陷阱
  select = ["E", "F", "B"]
  # E501: 行寬放寬；B008: 豁免 FastAPI Depends/Query 預設參數；E402: 豁免 CLI/QA 腳本頂端 sys.path 動態載入；B905: 豁免 zip strict 強制要求
  ignore = ["E501", "B008", "E402", "B905"]
  ```
- **執行方式（依專案是否具備設定檔雙軌分流）**：
  - **情境 A｜已具備 `pyproject.toml` 或 `ruff.toml`（且已配置 `[tool.ruff.lint]`）之工程專案**：
    確認 `.gitignore` 已排除 `.ruff_cache/` 後，直接針對本次修改的檔案或模組目錄執行：
    ```bash
    .venv/bin/ruff check app/ scripts/
    ```
  - **情境 B｜無 `pyproject.toml` / `ruff.toml` 之輕量腳本專案（免新增設定檔）**：
    新版 Ruff（`0.17+`）在無設定檔時的內建預設規則包含大量風格與限制項（如 `BLE001` 禁抓 `except Exception`、`I001` 強制重排 `import`、`PLW1510` 等），直接裸跑易破壞防禦性容錯設計或造成大範圍無關排版。此時應直接於 CLI 顯式指定標準規則集並加上 `--no-cache`（避免殘留未追蹤之 `.ruff_cache/` 目錄）：
    ```bash
    .venv/bin/ruff check --no-cache --select E,F,B --ignore E501,B008,E402,B905 <目標路徑>
    ```

### 2. JavaScript / TypeScript (`node --check` / `Biome` / `ESLint`)

- **純靜態前端（如 FastAPI / Flask 掛載 `static/app.js`，無 `package.json`）**：
  - 每次修改 `.js` 後，**必須至少執行一次 `node --check`**，確保沒有括號漏合、語法錯誤或重複宣告常數：
    ```bash
    node --check app/static/app.js
    ```
- **現代前端專案（React / Vite / Next.js / Node.js，有 `package.json`）**：
  - 若專案已有 `.eslintrc*` 或 `eslint.config.*`，沿用既有 `npm run lint`。
  - 若為新建專案，優先推薦安裝單一無外部相依的 `@biomejs/biome`：
    ```bash
    npm install --save-dev --save-exact @biomejs/biome
    npx biome check --write src/
    ```

### 3. Shell Script (`bash -n` & `shellcheck`)

- 凡新增或修改部署腳本（如 `deploy_cloud_run.sh`）、環境啟動腳本或自動化腳本：
  1. **必跑語法檢查**：`bash -n scripts/deploy_cloud_run.sh`（0 秒確認無語法結構損壞）。
  2. **若環境有 `shellcheck`**：執行 `shellcheck scripts/deploy_cloud_run.sh`，重點攔截「變數未加雙引號導致空白路徑斷裂（SC2086）」與「未檢查 `cd` 失敗（SC2164）」。

---

## AI 協作行為協定

當使用者要求遵循 `language-linter-spec.md` 或執行靜態檢查時，AI 應依序執行：

1. **盤點語言**：根據 `git status --short` 識別本次新增或修改了哪些語言的檔案。
2. **檢查工具與隔離環境**：
   - 若為 Python 且 `.venv` 尚未安裝 `ruff`，先確認虛擬環境存在後安裝於 `.venv`。
   - 若為無 `package.json` 之 `.js` 檔，直接使用 `node --check`，不得擅自在專案根目錄初始化 `package.json` 或 `node_modules`。
3. **精準執行**：優先針對「本次修改的檔案或模組目錄」執行 Linter，避免一次掃描第三方目錄（`.venv/`、`node_modules/`、`build/`）。
4. **回報格式**：
   ```text
   Linter 檢查：
   - Python (ruff check): ✅ 0 errors
   - JavaScript (node --check app/static/app.js): ✅ syntax ok
   - Shell (bash -n scripts/deploy_cloud_run.sh): ✅ syntax ok
   ```

---

## 禁止事項

```text
# 直接在系統全域執行 pip install ruff / eslint       ← 禁止（違反虛擬環境隔離）
# 為純靜態單檔 JS 專案擅自建立肥大的 node_modules     ← 禁止（違反比例原則，應用 node --check）
# 在無設定檔專案裸跑 ruff check 亂改 except Exception 或重排舊檔 ← 禁止（應帶顯式 --select E,F,B 與 --no-cache）
# 為了讓 Linter 通過而大規模格式化無關的歷史舊檔案    ← 禁止（污染 Git blame 與 diff）
# 修改 .js / .py / .sh 後完全未檢查語法即宣稱完成      ← 禁止
```
