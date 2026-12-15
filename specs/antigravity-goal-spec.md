# Google Antigravity (AGY) Goal 長任務執行規範

> 最後更新：2026-12-15
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

> **適用工具：僅限 Google Antigravity (AGY) CLI / Antigravity 2.0 / IDE。** 本規範依賴 Antigravity 專屬的 `/goal` 任務持續性引擎、Reactive Wakeup 事件循環、Subagent 分工體系（`self` / `research`）、Background Task 管理（`manage_task`）與 Tool Approval 機制；Codex CLI、Claude Code 等其他 AI 工具之指令與模式名稱不同，請改用各自對應的規範（Codex 見 `specs/codex-goal-spec.md`，Claude 見 `specs/claude-goal-spec.md`）。

適用情境：使用 Antigravity `/goal` 執行跨多回合、包含多個子項、需要 QA、文件更新、部署或 commit 的長任務。

---

## 核心原則

**`/goal` 負責任務持續性，不負責授權放行。**

`/goal` 只描述要完成的目標與完成條件；檔案讀寫權限、Shell 指令、雲端部署、Git 提交、MCP 呼叫或外部系統操作仍由 Antigravity 目前的 Tool Approval / Settings 政策控制。

在 Antigravity 架構下，`/goal` 會啟動連續自主推理迴圈，於每個 turn 自我評估目標達成度，未完成則自動推進下一回合，直到完成條件被完整滿足。

---

## 建議 Goal Prompt 格式

使用 `/goal` 時，prompt 應保持簡短，將流程細節交由本規範定義。

推薦格式：

```text
/goal 請依照 specs/antigravity-goal-spec.md 完成「<母項名稱>」項目
```

若目標來自 `TODO.md`，應寫得更明確：

```text
/goal 請依照 specs/antigravity-goal-spec.md 完成 TODO.md 中「<母項名稱>」項目
```

若只要完成某個子項：

```text
/goal 請依照 specs/antigravity-goal-spec.md 完成 TODO.md 中「<母項名稱>」的「<子項名稱>」子項
```

不建議在 `/goal` prompt 中重複 TODO、QA、commit、permissions、deployment 等流程細節；這些要求應維護在本規範中，避免 prompt 與規範內容漂移。

當 prompt 寫明「依照 `specs/antigravity-goal-spec.md`」時，AI 必須先讀取本檔，並將本檔規則視為該 goal 的執行契約。

---

## Goal 啟動規則

開始或恢復 `/goal` 時，AI 應先檢查目前狀態，不得只依賴對話記憶。

必要檢查：

1. 讀取 `TODO.md`。
2. 讀取本 goal 相關來源文件（如 `docs/chatbot_architecture.md`）。
3. 依「Spec 選用規則」讀取本次 goal 會觸發的所有規範。
4. 若任務類型不明確，至少讀取 `specs/README.md`，再依其索引補讀相關規範。
5. 檢視目前環境上下文與設定（可透過 `/config` 或設定檔檢視 Tool Approval 模式）。
6. 執行 `git status --short`，確認是否有未提交變更。
7. 若已有 `（進行中）` 子項，優先恢復該子項。
8. 若沒有 `（進行中）` 子項，從 `TODO.md` 中 `## 進行中` 母項的第一個未完成子項開始。

### Spec 選用規則

`/goal` 不應只讀單一規範。開始或恢復 goal 時，AI 必須依任務內容選用下列規範。

下列檔名是本範本預期的規範檔。本範本會被複製到不同專案，各專案的 `specs/` 內容未必一致，因此引用採「檔案是加強、規則是本體」原則：

- **規則本體無條件成立**：commit、QA、TODO 追蹤、文件更新等核心紀律不因缺檔而免除。
- **預設必讀者**：專案有對應檔時依該檔細節；若專案缺檔，退回通用做法（例如缺 `git-commit-spec.md` 時仍須 commit，改用中文 Conventional Commit 通用慣例），並在回報中說明缺檔與採用的替代做法。
- **條件式必讀者**：情境未觸發即可略過，不需說明；情境已觸發但專案缺檔，依通用做法處理並在回報記錄。

**預設必讀：**

| 規範 | 觸發情境 |
| --- | --- |
| `specs/antigravity-goal-spec.md` | 使用 Antigravity `/goal` 時必讀 |
| `specs/todo-spec.md` | 任務來自或會更新 `TODO.md` 時必讀 |
| `specs/qa-spec.md` | 需要 QA、測試、驗證或新增 QA 腳本時必讀 |
| `specs/git-commit-spec.md` | 子項完成後需要 commit 時必讀 |
| `specs/dev-spec.md` | 涉及 env、部署、建置、runbook、validation log 或外部驗證時必讀 |

**條件式必讀：**

| 規範 | 觸發情境 |
| --- | --- |
| `specs/unit-test-spec.md` | 新增函式、修改邏輯、修 bug、調整 parser/formatter/transformer 或新增 endpoint |
| `specs/chinese-comment-style.md` | 新增或修改 Python、Shell、Makefile、YAML、部署腳本或任何可執行程式 |
| `specs/keepass-spec.md` | 新增或修改 `.env`、secret、API token、憑證、金鑰、`.gitignore` 敏感排除項 |
| `specs/proxy-bypass-spec.md` | 處理 proxy、VPN、內網、Docker/WSL 連線、TLS CA、`NO_PROXY` 或 CLI 網路問題 |
| `specs/confluence-sync.md` | 寫入、更新或同步 Confluence 頁面、儀表板或內容 |
| `specs/presentation-spec.md` | 製作簡報、週報、成果報告、PDF/PPTX、傳單或視覺展示檔 |
| `specs/writing-style-spec.md` | 撰寫部落格文章、個人筆記風格文章或 Blogger HTML |
| `specs/openspec-update-spec.md` | 專案含 `openspec/`、`.agent/` 或涉及 OpenSpec 規格工作流與版本轉移 |

若同一個子項同時觸發多份規範，必須全部遵守；不得因已讀 `antigravity-goal-spec.md` 或 `qa-spec.md` 而略過被引用或條件式觸發的規範。

## 執行前 Permission 與模式設定指南（Antigravity CLI 專屬）

使用 Antigravity CLI 執行 `/goal` 長任務前，應依據任務性質與安全層級選擇最適模式與設定：

### 1. CLI 啟動旗標與模式選項

在終端機啟動 `agy` 時，可透過以下旗標預先配置執行模式：

| 旗標 / 參數 | 說明 | 適用情境與風險 |
| :--- | :--- | :--- |
| **`--mode=auto`** | 自動接受工作區檔案建立與編輯，預設於終端機沙盒執行命令並自動放行安全可逆之建置／測試／QA 指令，但仍攔截不可逆高風險操作與 Hook `ask` / `force_ask` 確認（`v1.3.5+` macOS/Linux、`v1.4.4+` Windows 支援，`v1.5.7+` 預設模式）。 | **最推薦搭配 `/goal`**。效果等同 Claude Code `Auto mode` 與 Codex `Approve for me`，兼顧 0 中斷開發與安全防線。 |
| **`--mode=accept-edits`** | 自動接受檔案建立與編輯操作，但保留所有 Shell 指令人工審核。 | **適合需逐條審核命令時**。減少改檔提示，但每個測試或 QA 命令仍會暫停詢問。 |
| **`--effort high`** | 設定推理強度為最高（`low` \| `medium` \| `high`）。 | **強烈推薦搭配 `/goal`**。長任務需要跨檔案深度推理、嚴謹邊界思考與自我稽核。 |
| **`--dangerously-skip-permissions`** | 自動放行所有工具權限請求（對應 `toolPermission: "always-proceed"`），完全跳過一般詢問（且會覆蓋 `auto` 模式）。 | **極高風險**。僅建議在隔離容器或無機敏資源之沙盒環境使用；本專案含 `.env`、Secret Manager 與 Cloud Run 部署，**常態開發嚴禁使用**！ |
| **`--sandbox`** | 啟用終端機沙盒限制，隔離檔案系統與網路存取（`auto` 模式已自動啟用）。 | 適合執行不信任的外部腳本或高風險實驗。 |

### 2. TUI 互動介面快捷鍵與設定 (`Shift + Tab` 與 `/config`)

若已在 `agy` 交談介面中，無需重啟 CLI，可透過以下方式即時切換：

1. **快捷鍵 `Shift + Tab`（即時切換模式）**：
   - 按下 **`Shift + Tab`** 可在交談介面直接循環切換 Agent 執行模式（`default` → `accept-edits` → `auto` → `plan` → `default`）：
     - **`default`（預設互動模式）**：檔案編輯與 Shell 命令皆需審核。
     - **`accept-edits`（自動接受編輯模式）**：狀態列顯示 `accept-edits`，工作區檔案建立與修改自動放行，但終端機命令仍需審核。
     - **`auto`（自動安全分流模式）**：狀態列顯示 `auto`。工作區改檔與安全可逆的測試、編譯、QA 命令皆自動放行不中斷，不可逆高風險操作與 Hook 確認仍會暫停詢問。
     - **`plan`（規劃模式）**：先唯讀分析與規劃步驟，確認後再動手寫程式。
   - 👉 **跑 `/goal` 時的快捷操作**：按下 `Shift + Tab` 切換至 **`auto`** 模式！
2. **`/config` 指令（工具權限政策確認）**：
   - 輸入 **`/config`** 開啟互動面板，確認 **Tool Permission**（`toolPermission`）維持為 **`request-review`**（或 `proceed-in-sandbox`），並將 **Agent Mode** 選為 **`auto`**。
   - ⚠️ **注意**：請勿將 `Tool Permission` 設為 `always-proceed`！因為 `always-proceed` 優先權高於 `auto` 模式，會直接覆蓋 `auto` 的安全評估並自動吞掉 PreToolUse Hook 的 `"ask"` 確認提示。
3. **Tool Approval 的單次與區間授權機制**：
   - 若環境不支援終端機沙盒而退回 `accept-edits` 模式，當首次提示執行 `./scripts/qa/*.sh` 或 `pytest` 時，可選擇允許該安全前綴命令，而高風險的雲端部署、`git push` 或刪除動作依然保留審核提示。

### 3. 建議最佳無人值守操作 SOP

執行 `/goal` 長任務時，最推薦的流暢操作流程：

1. 透過 `/config` 確認 **Tool Permission** 為 **`request-review`**（避免 `always-proceed` 覆蓋安全防線）。
2. 啟動 CLI：`agy --mode=auto --effort high`（若已在交談介面中，按 **`Shift + Tab`** 切換至 **`auto`** 模式）。
3. 輸入 Goal 指令啟動長任務：
   ```text
   /goal 請依照 specs/antigravity-goal-spec.md 完成 TODO.md 中「<母項名稱>」項目
   ```
   👉 **在 `auto` + `request-review` 配合下，程式碼修改、QA 驗證與子項 `git commit` 全程 0 中斷，而未授權的 `git push`、建分支、雲端部署與資安邊界依然受到 PreToolUse Hook 與沙盒完整保護！**

---



## 子項開始規則

開始執行某個子項前，必須先更新 `TODO.md`。

流程：

1. 先向使用者簡要說明該子項之設計思路與規劃步驟。
2. 在該子項文字結尾標註 `（進行中）`。
3. 確認同一父項底下沒有其他子項仍標註 `（進行中）`。
4. 更新 `TODO.md` 頂部「最後更新」日期。
5. 再開始修改程式、文件、設定、部署或外部資源。

範例：

```markdown
- [ ] **建立 local RAG 索引與搜尋工具**：... → [`chatbot_architecture.md`](./docs/chatbot_architecture.md)
  - [ ] 實作本機檔案掃描器，套用 include/exclude 與敏感檔排除規則（進行中）
  - [ ] 實作文件切塊與向量化流程
```

---

## 子項完成規則

每個子項完成時，必須完成以下動作：

1. 從 `TODO.md` 移除完成的子項。
2. 在來源文件（如 `docs/chatbot_architecture.md`）將對應子項標記為 `[x]`。
3. 在來源文件補上結案說明，包含日期、做了什麼、如何驗證。
4. 若新增或改變維運流程，更新 runbook。
5. 若有部署、QA、外部驗證或重要操作，更新 `docs/deployment/validation_log.md`。
6. 執行對應 QA；若子項涉及程式、設定、部署、安全或外部整合，且沒有對應 QA，先補 QA 再執行。
7. 若新增或修改可執行程式，確認註解與區段說明符合 `specs/chinese-comment-style.md`。
8. 若新增或修改可測試邏輯，確認 unit test 符合 `specs/unit-test-spec.md`（AAA 模式）。
9. 若新增或修改敏感檔、secret 或 `.gitignore` 敏感排除項，確認備份提醒與文件符合 `specs/keepass-spec.md`。
10. commit 本次變更；有 `specs/git-commit-spec.md` 時依其細節，否則用中文 Conventional Commit 通用慣例並在回報說明缺檔。

若完成的是母項底下最後一個子項，應同時從 `TODO.md` 移除整個母項，並更新 `TODO.md` 頂部「最後更新」日期。
純文件子項若沒有自動化 QA，至少需在來源文件結案說明中記錄人工檢查方式與結果。

不得只完成程式碼或文件其中一部分就宣稱子項完成。

---

## 母項完成規則

母項完成前，必須做 completion audit。

檢查項目：

1. `TODO.md` 不再列出該母項。
2. 來源文件中該母項與所有子項皆已標記 `[x]`。
3. runbook 已包含後續可重複操作或排查步驟。
4. validation log 已記錄完成該母項所需的 QA、部署或驗證結果，且符合 `specs/dev-spec.md` 的日期排序規則。
5. 全套對應 QA 與 pytest 單元測試 100% 通過。
6. 本 goal 觸發的條件式 specs 皆已完成對應檢查或記錄不適用原因。
7. 最後一個完成子項已 commit（符合 `git-commit-spec.md` 規範）。
8. 工作樹（Working Tree）完全乾淨，沒有本 goal 造成的未提交變更。

若任一項缺少證據，母項不得標記完成。

---

## 中斷與恢復規則

若任務因使用者中斷、token limit、context compact、工具失敗或伺服器重啟而中斷，恢復時：

1. 先讀 `TODO.md`。
2. 若存在 `（進行中）` 子項，從該子項恢復。
3. 若不存在 `（進行中）` 子項，從 `## 進行中` 母項的第一個未完成子項開始。
4. 檢查 `git status --short`，判斷是否有中斷前留下的未提交變更。
5. 必要時可查閱 Antigravity 對話軌跡日誌：
   `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl`
   以找回中斷前的歷史脈絡與命令執行結果。
6. 不得只依據模型記憶判斷完成狀態。

---

## Antigravity 專屬特性整合原則

在使用 Antigravity CLI 執行 `/goal` 時，應充分運用其專屬架構特性：

### 1. Reactive Wakeup（事件驅動甦醒，嚴禁輪詢）
- 當啟動需要時間執行的後台命令（如長時間建置、測試或容器部署）時，系統會自動在後台完成時發出通知並甦醒代理人。
- **嚴禁使用 `while true; sleep` 或自建 polling 迴圈**等待狀態；發起指令後直接結束目前 turn，靜待系統 Reactive Wakeup。

### 2. Subagent 分工協同
- 針對龐大且獨立的子任務，可使用 `invoke_subagent` 委派：
  - **`research` agent**：唯讀模式探索外部文件或掃描龐大代碼庫，避免海量搜尋結果擠占主上下文（Context Window）。
  - **`self` agent**：在隔離工作空間執行獨立的程式碼驗證。
- 主代理人必須負責最終的審核、合併、測試與 Git Commit，不得未經驗收直接交付 Subagent 未驗證產物。

---

## QA 規則

`/goal` 內每個子項都要遵守 `specs/qa-spec.md`。

基本要求：

1. Python 測試與 QA 必須使用專案 `.venv`。
2. 安全敏感、部署、外部整合、設定異動必須有對應 QA。
3. 涉及程式、設定、部署、安全或外部整合時，若沒有對應 QA 腳本，先補寫 QA 腳本。
4. 新增或修改 QA 腳本時，必須同時遵守 `specs/chinese-comment-style.md`。
5. 嚴格落實 Exit Code 契約：`0` 代表成功、`1` 代表驗證失敗、`2` 代表前置條件缺失。
6. 純文件子項若沒有自動化 QA，至少需記錄人工檢查方式與結果。
7. QA 結果必須寫入回報；若涉及部署或外部驗證，也要寫入 validation log。

---

## Commit 規則

`/goal` 內每個子項完成後，都必須 commit。有 `specs/git-commit-spec.md` 時依其細節；若專案缺該檔，仍須 commit，改用下列通用要求並在回報說明缺檔。

commit 前必須：

1. 檢查 `git status --short`。
2. 檢查 `git diff --check`（確保零空白與格式異常）。
3. 確認不包含無關檔案（如 `.DS_Store`、暫存檔或機敏設定）。
4. 使用中文 Conventional Commit。
5. body 寫明做了什麼、為什麼、驗證結果。

未經使用者要求，不主動 `git push`。

---

## 禁止事項

```
# 設定 /goal 後不讀 TODO.md 就繼續做                     ← 禁止
# 開始子項前沒有在 TODO.md 標註 `（進行中）`             ← 禁止
# 未經說明或確認即直接修改重要設定或線上服務             ← 禁止
# 子項完成後只改 TODO.md，沒有更新來源文件               ← 禁止
# 子項完成後未跑 QA 就宣稱完成                           ← 禁止
# 新增或修改邏輯但未處理對應 unit test（有 spec 依之，無則依通用做法並記錄）  ← 禁止
# 新增可執行程式但註解未依規範（有 chinese-comment-style 依之，無則依通用做法）← 禁止
# 新增或修改敏感檔但未做備份提醒（有 keepass-spec 依之，無則依通用做法並記錄）← 禁止
# 子項完成後未 commit（缺 git-commit-spec 時仍須依通用 Conventional Commit）    ← 禁止
# 條件式情境已觸發但未處理、也未記錄缺檔或不適用原因                            ← 禁止
# 把 /goal 當成自動授權或跳過安全審核的理由              ← 禁止
# 靠記憶宣稱母項完成，未做 completion audit              ← 禁止
# 在背景任務執行時寫迴圈 polling 或主動 sleep            ← 禁止
```
