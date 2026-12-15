# .agents 門禁腳本版本紀錄 (Changelog)

> 本文件記錄 `.agents/scripts/` 下各自動化門禁腳本之版本演進歷史。
> 複製本目錄至新專案時，可直接參照本表確認各腳本功能與相容規範。

---

## 腳本版本總表

| 腳本名稱 | 目前版本 | 最後更新 | 守護規範 | 類型 | 核心功能與防護 |
|---|---|---|---|---|---|
| `check_dev_spec.py` | `v1.2.4` | `2026-11-22` | `specs/dev-spec.md`<br>`specs/antigravity-hook-spec.md` | Stop Hook | 1. Env 檔案 Key 對齊檢查<br>2. 變更程式時強制更新 validation log<br>3. 子專案就近感知（優先尋找子專案 log）<br>4. **獨立子 Git Repo 強固隔離與純刪除豁免**<br>5. **納入各 AI 工具設定目錄排除支援**<br>6. Hook 異動時強制更新 CHANGELOG.md |
| `check_language_linter.py` | `v1.0.0` | `2026-11-28` | `specs/language-linter-spec.md` | Stop Hook | 1. **增量變更精準檢查（不碰歷史舊檔防死循環）**<br>2. Python `ruff` 有無設定檔雙軌分流、缺 `ruff` 引導安裝至 `.venv`、無 `.venv` 退回 `ast.parse`<br>3. JS/TS 本地 `biome`/`eslint` 與 `node --check` 自適應<br>4. Shell 必跑 `-n` 語法檢查與 `shellcheck --severity=error` 防護（豁免 `zsh` 防 SC1071）<br>5. 涵蓋測試檔與 `.agents/scripts/` 自身受檢並隔離獨立子 Repo |
| `check_comment_style.py` | `v1.2.4` | `2026-09-24` | `specs/chinese-comment-style.md` | Stop Hook | 1. 繁體中文用途標頭與步驟大框檢查<br>2. 全面納入階段目錄程式碼檢查<br>3. 支援 .gitignore 與 requirements.txt 註解防護<br>4. **強固獨立子 Repo 邊界與排除 AI 工具設定目錄** |
| `check_qa_execution.py` | `v1.2.5` | `2026-11-22` | `specs/qa-spec.md` | Stop Hook | 1. 優先執行根目錄與子專案 `qa_all.py` 日常入口<br>2. 無 `qa_all.py` 時才回退逐支執行<br>3. **掃描子專案時嚴格過濾獨立子 Git Repo**<br>4. **保留所有非零 exit code 與 timeout 失敗語意** |
| `check_unit_test.py` | `v1.2.4` | `2026-11-22` | `specs/unit-test-spec.md` | Stop Hook | 1. 變更邏輯時自動探索並執行根目錄與子專案單元測試<br>2. **動態隔離獨立子 Git Repo（根治外層 Stop 攔截死循環）**<br>3. **語言對齊（僅 .py 異動觸發）與自適應 pytest 支援** |
| `check_todo_format.py` | `v1.2.1` | `2026-11-22` | `specs/todo-spec.md` | Stop Hook | 1. TODO.md 更新日期與單一（進行中）項目檢查<br>2. 無 TODO.md 時優雅放行 |
| `check_keepass_backup.py`| `v1.2.3` | `2026-09-24` | `specs/keepass-spec.md` | Stop Hook | 1. 敏感檔案（.env / key.json / .pem）防進 Git<br>2. 自動驗證主文件（README.md）備份表格完整性<br>3. **掃描排除各 AI 工具設定目錄**<br>4. KeePassXC 備份提醒 |
| `check_git_command.py` | `v1.2.0` | `2026-12-15` | `specs/git-commit-spec.md` | PreToolUse Hook | 1. 以 `shlex` 拆解 Git 子命令（消除引號字串誤殺與 `git -C` 漏抓）<br>2. 硬性 `deny`（敏感檔 `git add`、50/72 格式、複合寫入串接、未授權 Force Push）最優先執行防短路<br>3. 支援 `/goal` 與 `goal-spec` 跨回合自動 commit，其餘人工授權點升級為 `force_ask` |
| `runtime_state.py` | `v1.0.0` | `2026-09-25` | `specs/antigravity-hook-spec.md` | 共用元件 | 以設定雜湊記錄每個 clone 的首次實機觸發狀態，固定大小且失敗不阻擋門禁 |
| `run_with_runtime_state.py` | `v1.0.0` | `2026-09-25` | `specs/antigravity-hook-spec.md` | Hook Wrapper | 記錄事件後透明轉送 stdin、stdout、stderr 與結束碼至原門禁腳本 |

---

## 版本演進紀錄

### v1.4.0 (2026-12-15)
- **新增程式語言靜態檢查門禁 (`language-linter-guard` / `check_language_linter.py` v1.0.0)**：
  1. 僅針對本次 Git 新增或修改之檔案執行毫秒級靜態檢查（涵蓋產品程式碼、`scripts/qa/`、`scripts/test/` 與 `.agents/scripts/`，排除 `.venv`、`node_modules` 與獨立子 Git Repo），根治歷史舊檔引發之無窮迴圈。
  2. Python 雙軌與環境自適應：存在 `.venv` 但未裝 `ruff` 時攔截並指引安裝至 `.venv`；已裝 `ruff` 時自動區分有無設定檔；無 `.venv` 之輕量專案自動降級為 `ast.parse`。
  3. JS/TS 與 Shell 分級防護：支援本地 `biome` / `eslint` 與純 JS `node --check`；Shell 必跑直譯器 `-n` 語法檢查，並於系統具備 `shellcheck` 時對 `sh`/`bash` 額外攔截 `error` 等級嚴重錯誤。
- **雙向規範與 Manifest 對齊**：基於 `v1.3.7` 同步更新 `specs/language-linter-spec.md`、`.agents/rules/language-linter-spec.md`、`specs/antigravity-hook-spec.md`、`.agents/rules/antigravity-hook-spec.md` 與 `template-manifest.json` 版本至 `1.4.0`。

### v1.3.7 (2026-12-15)
- **修復 `check_git_command.py` 複合指令短路與授權放行缺口（升版至 `v1.2.0`）**：
  1. 以 `shlex` 拆解實際執行的 Git 子命令與參數（支援 `git -C` 全域選項並消除 `-m` 引號內文字或 `grep` 字串誤判）。
  2. 重排審查順序，將敏感檔案 `git add`（新增 `.keystore` 防護）、`git commit` 50/72 格式、同一行 `&&`/`;` 混用串接寫入操作（建分支／`commit`／`push`）與未明確授權之 Force Push 一律列為最優先硬性 `deny`，根治被前段分支／推送檢查提前 `return` 短路跳過的問題。
  3. 強化授權分流：支援讀取 `lastUserInput` 與 `transcript.jsonl` 跨回合識別 `/goal` 及 `goal-spec` 長任務自動放行合規 `git commit`，並將建分支、`git push` 與非 `/goal` 未見明確 `commit` 指示之提交由 `"ask"` 升級為 `"force_ask"`，防止遭快取或 `always-proceed` 靜默吞沒。
- **雙向規範同步**：同步更新 `.agents/rules/git-commit-spec.md`（補齊禁止 `&&` 串接、嚴禁擅自 Force Push 與同意改檔不等於授權提交條款）及 `.agents/rules/antigravity-hook-spec.md` 版本號為 `1.3.7`。

### v1.3.6 (2026-11-22)
- **通過 `ruff` 靜態語法與品質檢查 (`language-linter-spec`)**：修正 `check_dev_spec.py` (`B007` 未使用迴圈變數)、`check_git_command.py` (`F841` 未使用區域變數)、`check_qa_execution.py` (`F841` 未使用區域變數)、`check_todo_format.py` (`E741` 單字母變數 `l`) 與 `check_unit_test.py` (`E701` 單行多敘述)，全數通過 `ruff check` 零錯誤檢查。

### v1.3.5 (2026-11-21)
- **OpenSpec 2.x 架構對齊與範本純淨化**：配合母庫新增 `specs/openspec-update-spec.md`，從 `agent_templates/antigravity/.agents/skills/` 移除非門禁之個人業務型技能（`google-lab-finder`、`price-comparator` 正本保留於母庫根目錄 `skills/`），避免 `rsync` 套用範本時污染其他專案並與 OpenSpec `2.x` 共用 `.agents/skills/` 混雜。
- **雙向規範同步 (`antigravity-hook-spec.md`)**：補充說明 `.agent`（單數）為向下相容 OpenSpec `1.x` 舊專案必須保留之排除項，`.agents/skills/` 為 OpenSpec `2.x` 跨工具共用技能層且不觸發 `CHANGELOG.md` 異動攔截；同步將範本與規範版本號更新為 `1.3.5`。

### v1.3.4 (2026-11-11)
- **雙向規範同步與版本號全面對齊**：將 `specs/git-commit-spec.md` (`2026-11-10` 主分支 `main`/`master` 判定更新) 同步至 `.agents/rules/git-commit-spec.md`，並統一對齊 `agent_templates/README.md`、`template-manifest.json`、`specs/antigravity-hook-spec.md` 與 `.agents/rules/antigravity-hook-spec.md` 版本號為 `1.3.4`。

### v1.3.3 (2026-11-03)
- **雙規範並存模式判斷同步 (git-commit-spec)**：依雙向規範同步原則更新 `.agents/rules/git-commit-spec.md`（與 `specs/git-commit-spec.md` 對齊，新增當專案同時存在 `specs/git-team-commit-spec.md` 時的模式判斷規則）。

### v1.3.2 (2026-09-25)
- **工作目錄無關路徑**：所有 Antigravity Hook 命令先以 `git rev-parse --show-toplevel` 取得 repository root，再執行受控 wrapper。
- **移除巢狀補丁**：禁止建立 `.agents/.agents/` wrapper 或以 `.agents/.gitignore` 隱藏相對路徑解析錯誤。
- **回歸驗證**：新增從 repository root 與 `.agents/` 兩種工作目錄解析同一 wrapper 的測試。

### v1.3.1 (2026-09-25)
- **QA 執行分級**：`check_qa_execution.py` 優先執行專案維護的 `qa_all.py`，避免 Stop Hook 未經授權觸發需要 Docker、一次性資料庫或雲端資源的外部 QA。
- **無靜默漏測**：`qa_all.py` 必須將所有 `qa_*` 腳本分類為日常或外部驗證，未分類、重複分類與檔案缺失均阻擋門禁。
- **失敗語意不變**：直接執行外部 QA 時，exit code `1`、`2` 與 timeout 仍視為失敗，不得轉成成功或自動跳過。

### v1.3.0 (2026-09-25)
- **自動實機驗證**：新增每個 clone 獨立的固定大小狀態快照，取代 Manifest 內需人工維護的 `runtime_verified`。
- **設定失效判定**：以 `.agents/hooks.json` SHA-256 比對狀態；設定變更後自動重建驗證狀態。
- **低寫入設計**：`PreToolUse` 與 `Stop` 各只記錄首次觸發，後續事件不再改寫狀態檔。
- **安全寫入**：狀態採 `600` 權限、檔案鎖與原子替換，且任何記錄失敗皆不得影響原有門禁結果。
- **分支查詢修正**：建立分支判斷只匹配非選項名稱，避免誤擋 `git branch -vv` 等唯讀查詢。

### v1.2.5 (2026-09-24)
- **Antigravity 專屬化**：將通用名稱 `hook-spec.md` 改為 `antigravity-hook-spec.md`，明確禁止 Codex 與 Claude Code 直接套用 Antigravity Hook 協定。
- **Template 來源追蹤**：新增 `template-manifest.json`，記錄範本版本、更新日期、套用規範與實機驗證狀態。
- **多工具隔離**：所有會掃描工作區的門禁腳本新增 `.codex` 排除，避免 Codex Hook 自身異動被誤判為產品程式碼。
- **命令路徑修正**：`hooks.json` 改用從專案根目錄解析的 `.agents/scripts/` 路徑。

### v1.2.4 (2026-09-19)
- **根治獨立子 Git Repo 邊界與單元測試死循環 (Nested Repo & Framework Alignment Fix)**：
  1. 修復全域 `is_in_nested_repo` 在路徑為子專案根目錄本身或含有結尾斜線時之 Off-by-one 邊界判定缺陷，自適應支援各層級包含獨立 `.git` 之獨立版本庫辨識。
  2. 修復 `check_unit_test.py` 與 `check_qa_execution.py` 於 `sub_roots` 收集受影響子專案測試目錄時未過濾獨立子 Repo 之漏洞，徹底防止外層 Stop Hook 誤將獨立子專案納入執行而引發循環阻擋。
  3. 導入單元測試「語言精準對齊」：僅在工作區或受影響子專案有實質 `.py` 檔案異動時才探索並執行 Python 單元測試，防止前端 `.ts`/`.tsx` 等異動誤觸發後端測試。
  4. 自適應支援 `pytest` 與子專案虛擬環境：執行測試時優先偵測子專案自身 `.venv` 與 `pytest`，自動注入 `PYTHONPATH` 避免內部模組導入失敗，同時相容標準 `unittest`。

### v1.2.3 (2026-09-15)
- **工具與規格目錄排除支援 (OpenSpec & .agent)**：將 OpenSpec 規格工作流目錄（`openspec`）與單數工具目錄（`.agent`）正式納入 `check_dev_spec.py`、`check_comment_style.py`、`check_qa_execution.py`、`check_unit_test.py`、`check_keepass_backup.py` 的 `EXCLUDE_DIRS` 白名單。避免撰寫 OpenSpec 規格、提案或調整工具配置時，被誤判為產品程式碼或環境配置異動而觸發驗證日誌與註解格式攔截。
- **同步規範文件**：同步更新 `specs/hook-spec.md` 與 `.agents/rules/hook-spec.md` 規則四，明訂規格與工具鏈目錄白名單排除條款。

### v1.2.2 (2026-09-12)
- **根治 Stdin 讀取阻塞 (Root Cause Fix)**：全面升級 `.agents/scripts/` 全部 7 支門禁腳本之 Context 讀取機制。針對手動於終端機直接執行或在無輸入之 Subshell / Runner 環境中執行時，因 `sys.stdin.read()` 無限等待 EOF 導致行程卡死之根本原因，引進 `select.select([sys.stdin], [], [], 0.1)` 搭配 `sys.stdin.isatty()` 雙層非阻塞感應機制。自適應支援終端機互動、背景行程與 Pipe 管線輸入，徹底根治阻塞與掛起問題。

### v1.2.1 (2026-09-12)
- **納入特定設定檔檢查支援**：`check_comment_style.py` 將 `requirements.txt` 正式納入自動檢查目標清單，與 `.gitignore`、`Makefile`、`Dockerfile` 一併落實中文大框註解規範。
- **對齊規範擴充**：全面同步 `specs/chinese-comment-style.md` 針對 `.gitignore` 與 `requirements.txt` 之三要素（目的/原因/注意）規格定義。
- **KeePassXC 文件備份區塊驗證**：`check_keepass_backup.py` 升級至 `v1.2.0`，新增自動驗證專案主說明文件（優先 `README.md`）是否具備「🔐 需要備份的檔案（不進 git）」區塊與表格，並核對所有實體現存敏感檔案是否皆已登錄。
- **中文路徑處理保護**：`check_keepass_backup.py` 於 `git check-ignore` 加入 `-c core.quotepath=false`，防止非 ASCII / 中文路徑誤判。

### v1.2.0 (2026-09-12)
- **子專案就近感知原則**：徹底移除 `EXCLUDE_DIRS` 中粗暴排除的階段目錄（`01_待實作`、`02_實作中`、`03_須建立文件_實作完成` 等），確保在實作測試階段所做的所有程式碼修改均納入開發規範門禁保護。
- **動態對齊子專案驗證日誌**：`check_dev_spec.py` 升級為按子專案動態尋找日誌，優先檢查 `<子專案目錄>/docs/deployment/validation_log.md`（若未建立則對齊根目錄），兼顧子專案獨立性與門禁規範。
- **子專案單元測試與 QA 自動尋訪**：`check_unit_test.py` 與 `check_qa_execution.py` 自動探索受影響子專案目錄下的測試與驗證腳本並執行驗收。
- **純刪除與搬移豁免**：忽略 Git 狀態為 `D` 之純刪除檔案，避免目錄重構或子專案階段搬移時觸發誤報。
- **同步規範文件**：更新 `specs/hook-spec.md` 與 `.agents/rules/hook-spec.md` 規則四為「子專案就近感知與獨立 Git 隔離原則」。

### v1.1.1 (2026-09-12)
- **修復中文路徑逸出問題**：於呼叫 `git status --porcelain` 時全面加入 `-c core.quotepath=false`，防止非 ASCII / 中文字元目錄名稱被轉為 Octal 編碼，確保路徑解析與檔案過濾正常生效。
- **同步規範文件**：更新 `specs/hook-spec.md` 與 `.agents/rules/hook-spec.md` 規則四加入路徑編碼保護規範。

### v1.1.0 (2026-08-29)
- **子 Git Repo 自動隔離**：為 `check_dev_spec.py`、`check_comment_style.py`、`check_qa_execution.py`、`check_unit_test.py` 加入 `is_in_nested_repo` 偵測，動態忽略獨立子專案的檔案變更，解決外層門禁誤攔截與死循環問題。
- **標準化版本標頭**：全腳本導入統一 Docstring 標頭、`__version__` 與 `__last_updated__` 常數。
- **CLI 版本查詢支援**：全腳本支援 `--version` / `-v` 參數，便於跨專案查驗。
- **Hook 自我維護門禁 (hook-spec)**：建立 `specs/hook-spec.md` 與 `.agents/rules/hook-spec.md`，並在 `check_dev_spec.py` 整合自動檢查，凡修改 `.agents/` 腳本或規則時，強制要求同步更新 `CHANGELOG.md`。

### v1.0.0 (2026-08-16)
- 初始化 AGY Hook 門禁體系，建立 `hooks.json` 與初始 7 支檢查腳本。
