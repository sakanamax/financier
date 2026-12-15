# Antigravity Hook 與自動化門禁維護規範

> 規範版本：1.4.0
>
> 最後更新：2026-12-15
>
> 適用工具：Google Antigravity
>
> 範本來源：`agent_templates/antigravity/.agents/`
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

適用情境：使用 Google Antigravity 協作開發，並透過 `.agents/` 建立自動化 Stop / PreToolUse 門禁腳本與規範之專案。Codex 與 Claude Code 必須分別使用 `codex-hook-spec.md` 與 `claude-hook-spec.md`，不得直接套用本規範的設定格式或輸入輸出協定。

## 套用規範

- `specs/chinese-comment-style.md`
- `specs/dev-spec.md`
- `specs/git-commit-spec.md`
- `specs/keepass-spec.md`
- `specs/language-linter-spec.md`
- `specs/qa-spec.md`
- `specs/todo-spec.md`
- `specs/unit-test-spec.md`

---

## 核心原則

**改 Hook 必更版本與日期；改規則必同步 CHANGELOG 與規範。**

---

## 規則一：腳本標準標頭與版本元資料

所有位於 `.agents/scripts/*.py` 之門禁腳本，必須在頂部宣告標準 Docstring 標頭與 Dunder 常數，不得省略：

```python
#!/usr/bin/env python3
# ==============================================================================
# 模組名稱：<規範中文名稱> 自動化門禁檢查腳本
# 檔案路徑：.agents/scripts/<腳本檔名>.py
# 版本編號：<語意化版本號，如 1.1.0>
# 最後更新：YYYY-MM-DD
# 相容規範：specs/<對應規範檔名>.md (YYYY-MM-DD+)
#
# 維護要求：
# 1. 新增、刪除或修改本腳本實質邏輯時，必須同步更新「最後更新」日期與「版本編號」。
# 2. 僅複製或搬移檔案而未改變內容時，不得更新日期與版本。
# ==============================================================================

__version__ = "1.1.0"
__last_updated__ = "2026-08-29"
__spec_ref__ = "specs/<對應規範檔名>.md"
```

### CLI 參數支援要求

每個門禁腳本的 `main()` 函式開頭必須支援 `--version` 與 `-v` 查詢參數：

```python
if len(sys.argv) > 1 and sys.argv[1] in ("--version", "-v"):
    print(f"{os.path.basename(__file__)} v{__version__} ({__last_updated__})")
    return
```

---

## 規則二：同步更新 CHANGELOG.md

當任何 `.agents/scripts/*.py` 腳本之邏輯被新增、修改或修復時，AI 必須在該次任務結束前同步更新 `.agents/CHANGELOG.md`：

1. **更新「腳本版本總表」**：更新該腳本的「目前版本」、「最後更新日期」與「核心功能與防護」。
2. **新增「版本演進紀錄」**：記錄版本號、日期（`YYYY-MM-DD`）與本次修改的條列說明。

---

## 規則三：雙向規範同步

當修改涉及規範條文或檢查邏輯變更時：
1. 必須同步更新 `specs/<規範名>.md` 與 `.agents/rules/<規範名>.md`。
2. 兩份檔案內容必須完全一致。
3. 必須同步更新文件頂部的 `> 最後更新：YYYY-MM-DD`。

---

## 規則四：子專案就近感知與獨立 Git 隔離原則

所有檢查工作區檔案狀態的 Stop Hook（如 `git status --porcelain`），必須具備：
1. **動態獨立子 Repo 隔離**（`is_in_nested_repo`）：若檔案路徑所屬父目錄含有獨立 `.git`，代表其為獨立版本庫，外層門禁應主動跳過，由該子專案自己的 Git / Hook 守護。
2. **階段子專案就近感知**：對於共用根版本庫的子專案（如 `01_待實作`、`02_實作中`、`03_須建立文件_實作完成`、`04_待刪除`、`idea` 等目錄下的各子專案），不得整體粗暴排除，必須正常納入開發規範門禁；但各項檢查應**優先就近對齊子專案內部檔案**（例如優先檢查 `<子專案目錄>/docs/deployment/validation_log.md`、`<子專案目錄>/tests/` 或 `<子專案目錄>/scripts/qa/`，若子專案未建立則回退檢查根目錄）。
3. **路徑編碼保護**：執行 `git status` 時必須附加 `-c core.quotepath=false`，避免非 ASCII / 中文字元目錄名稱被 Octal 逸出而導致路徑解析與過濾失效。
4. **純刪除與搬移豁免**：若檔案異動僅為純刪除（Git 狀態 `D`），不強制要求撰寫建置與部署日誌，避免目錄整理與搬移重構時遭誤判攔截。
5. **工具與規格目錄白名單排除**：所有門禁檢查腳本之 `EXCLUDE_DIRS` 必須排除專案規格目錄（`specs`、`openspec`）、文檔目錄（`docs`）、AI 工具鏈目錄（`.agents`、`.agent`、`.codex`、`.gemini`、`.claude`、`.antigravitycli`）以及相依環境目錄（`node_modules`、`.venv`、`__pycache__` 等），確保規格探討與工具設定不會被誤判為產品程式碼變更。其中 `.agent`（單數）為向下相容尚未升級之 OpenSpec `1.x` 舊專案技能目錄，不得移除；`.agents/skills/` 則供 OpenSpec `2.x` 跨工具共用技能存放，異動時不會觸發 `.agents/CHANGELOG.md` 門禁攔截（版本判別與轉移流程見 `specs/openspec-update-spec.md`）。

---

## 門禁檢查機制

由 `check_dev_spec.py` 統一執行以下檢驗：
- 若 git 異動清單中包含 `.agents/scripts/*.py`，但未包含 `.agents/CHANGELOG.md`，則判定為違規並阻擋結束。
- 提示訊息應指引 AI 補齊 CHANGELOG 記錄與腳本版本資訊。

### QA Stop 門禁分級

1. 專案或子專案存在 `scripts/qa/qa_all.py` 時，`check_qa_execution.py` 必須只執行該日常完整入口。
2. `qa_all.py` 必須依 `qa-spec.md` 驗證所有 `qa_*` 腳本已完整分類，Hook 不可以單純忽略清單代替防漏檢查。
3. 只有在 `qa_all.py` 不存在時，Hook 才可回退為逐支執行 QA。
4. Hook 必須保留 exit code `1`、`2` 與 timeout 失敗語意，不得將前置條件不足轉成成功。

### Language Linter Stop 門禁分流

1. `check_language_linter.py` 僅針對本次 Git 新增或修改之檔案執行增量靜態檢查（涵蓋產品程式碼、`scripts/qa/`、`scripts/test/` 與 `.agents/scripts/`，排除 `.venv`、`node_modules` 等相依產物與獨立子 Git Repo），嚴禁全庫掃描未修改之歷史舊檔。
2. Python（`*.py`）：若專案或子專案存在 `.venv`/`venv` 但未安裝 `ruff`，門禁應攔截並指引執行 `<venv>/bin/pip install ruff`；已安裝 `ruff` 時自動判別有無設定檔（無設定檔時帶入 `--no-cache --select E,F,B --ignore E501,B008,E402,B905`）；若專案無虛擬環境則退回內建 `ast.parse` 檢查語法。
3. JavaScript／TypeScript：優先呼叫專案本地 `node_modules/.bin/biome` 或 `eslint`（需具備對應設定檔），無打包工具之純 JS 則呼叫 `node --check`。
4. Shell（`*.sh`, `*.bash`, `*.zsh`）：必跑對應直譯器 `-n` 語法檢查；若系統安裝 `shellcheck`，對 `sh`/`bash` 腳本額外執行 `--severity=error` 嚴重錯誤檢查（`zsh` 跳過 `shellcheck` 避免 `SC1071` 誤報）。

---

## 每個 Clone 的自動實機驗證

1. `hooks.json` 的命令必須以 `git rev-parse --show-toplevel` 取得 repository root，再組合 `.agents/scripts/` 絕對路徑；不得假設 Hook runner 的目前工作目錄是 repository root。
2. 禁止為了補救相對路徑而建立 `.agents/.agents/` 巢狀 wrapper，或用 `.agents/.gitignore` 隱藏這類路徑錯誤。
3. Manifest 只記錄驗證機制，不得使用需人工維護的 `runtime_verified` Boolean。
4. 所有 Hook 必須經 `run_with_runtime_state.py` 透明轉送；Wrapper 不得改變原門禁的 stdin、stdout、stderr 或結束碼。
5. Hook 實際觸發時，必須以 `.agents/hooks.json` 的 SHA-256 與事件名稱更新 `.agents/runtime-state.local.json`。
6. `PreToolUse` 與 `Stop` 各只記錄目前設定的首次觸發時間；相同設定不得持續改寫，設定雜湊改變時才重建狀態。
7. 狀態檔、鎖定檔與原子寫入暫存檔必須由 `.agents/.gitignore` 排除，並以 `600` 權限建立。
8. 狀態不得包含 prompt、命令內容、工具輸入、Transcript、憑證或其他敏感資料。
9. 狀態寫入必須使用檔案鎖與原子替換；任何記錄錯誤不得阻擋或放行原本門禁。
10. 離線模擬測試必須設定 `AGENT_HOOK_RUNTIME_STATE_DISABLE=1`，不得偽造實機觸發紀錄。
