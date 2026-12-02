# Codex Goal 長任務執行規範

> 最後更新：2026-11-21
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

> **適用工具：僅限 Codex CLI。** 本規範依賴 Codex 專屬的 `/goal`、`/permissions`（`Approve for me` / `Full Access`）、`/status` 指令；Claude Code、Gemini CLI 等其他 AI 工具沒有對應機制，不適用本規範。

適用情境：使用 Codex `/goal` 執行跨多回合、包含多個子項、需要 QA、文件更新、部署或 commit 的長任務。

---

## 核心原則

**`/goal` 負責任務持續性，不負責授權放行。**

`/goal` 只描述要完成的目標與完成條件；檔案權限、網路、部署、git、MCP 或外部系統操作仍由目前的 permissions / sandbox / approval policy 控制。

---

## 建議 Goal Prompt 格式

使用 `/goal` 時，prompt 應保持簡短，將流程細節交由本規範定義。

推薦格式：

```text
/goal 請依照 specs/codex-goal-spec.md 完成「<母項名稱>」項目
```

若目標來自 `TODO.md`，應寫得更明確：

```text
/goal 請依照 specs/codex-goal-spec.md 完成 TODO.md 中「<母項名稱>」項目
```

若只要完成某個子項：

```text
/goal 請依照 specs/codex-goal-spec.md 完成 TODO.md 中「<母項名稱>」的「<子項名稱>」子項
```

不建議在 `/goal` prompt 中重複 TODO、QA、commit、permissions、deployment 等流程細節；這些要求應維護在本規範中，避免 prompt 與規範內容漂移。

當 prompt 寫明「依照 `specs/codex-goal-spec.md`」時，AI 必須先讀取本檔，並將本檔規則視為該 goal 的執行契約。

---

## Goal 啟動規則

開始或恢復 `/goal` 時，AI 應先檢查目前狀態，不得只依賴對話記憶。

必要檢查：

1. 讀取 `TODO.md`。
2. 讀取本 goal 相關來源文件。
3. 依「Spec 選用規則」讀取本次 goal 會觸發的所有規範。
4. 若任務類型不明確，至少讀取 `specs/README.md`，再依其索引補讀相關規範。
5. 透過 `/status`、目前環境上下文或使用者提供的資訊確認 `/permissions` 狀態；若無法確認，提醒使用者先檢查 `/permissions`。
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
| `specs/codex-goal-spec.md` | 使用 `/goal` 時必讀 |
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

若同一個子項同時觸發多份規範，必須全部遵守；不得因已讀 `codex-goal-spec.md` 或 `qa-spec.md` 而略過被引用或條件式觸發的規範。

### 執行前 Permissions 檢查

使用者要求依本規範執行 `/goal` 前，AI 應透過 `/status`、目前環境上下文或使用者提供的資訊確認目前 `/permissions` 模式。

若 AI 無法確認目前模式，應提醒使用者先執行 `/permissions` 或 `/status` 檢查設定，再繼續長任務。

若目前不是 `Approve for me`：

1. AI 不得自行切換 permissions。
2. AI 應提醒使用者：本規範建議使用 `Approve for me`，可減少低風險 QA、測試與重複命令造成的中斷。
3. 若使用者選擇維持 `Ask for approval`，AI 仍可繼續執行，但應預期更多手動 approval。
4. 若使用者選擇 `Full Access`，AI 應提醒風險，尤其是含 `.env`、Secret Manager、Cloud Run、Telegram webhook 或生產資源的專案。

若目前是 `Approve for me`，AI 可直接繼續，但仍不得把 `/goal` 視為自動放行所有操作的理由。

---

## 子項開始規則

開始執行某個子項前，必須先更新 `TODO.md`。

流程：

1. 在該子項文字結尾標註 `（進行中）`。
2. 確認同一父項底下沒有其他子項仍標註 `（進行中）`。
3. 更新 `TODO.md` 頂部「最後更新」日期。
4. 再開始修改程式、文件、設定、部署或外部資源。

範例：

```markdown
- [ ] **補齊營運可觀測性與安全防護**：... → [`chatbot_architecture.md`](./docs/chatbot_architecture.md)
  - [ ] 規劃基本監控指標與告警條件（進行中）
  - [ ] 補上安全回歸測試或敏感字串掃描 QA
```

---

## 子項完成規則

每個子項完成時，必須完成以下動作：

1. 從 `TODO.md` 移除完成的子項。
2. 在來源文件將對應子項標記為 `[x]`。
3. 在來源文件補上結案說明，包含日期、做了什麼、如何驗證。
4. 若新增或改變維運流程，更新 runbook。
5. 若有部署、QA、外部驗證或重要操作，更新 `docs/deployment/validation_log.md`。
6. 執行對應 QA；若子項涉及程式、設定、部署、安全或外部整合，且沒有對應 QA，先補 QA 再執行。
7. 若新增或修改可執行程式，確認註解與區段說明符合 `specs/chinese-comment-style.md`。
8. 若新增或修改可測試邏輯，確認 unit test 符合 `specs/unit-test-spec.md`。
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
5. 對應 QA 全部通過。
6. 本 goal 觸發的條件式 specs 皆已完成對應檢查或記錄不適用原因。
7. 最後一個完成子項已 commit（有 `git-commit-spec.md` 時依其細節，否則依通用慣例）。
8. 工作樹沒有本 goal 造成的未提交變更。

若任一項缺少證據，母項不得標記完成。

---

## 中斷與恢復規則

若任務因使用者中斷、token limit、context compact、工具失敗或權限等待而中斷，恢復時：

1. 先讀 `TODO.md`。
2. 若存在 `（進行中）` 子項，從該子項恢復。
3. 若不存在 `（進行中）` 子項，從 `## 進行中` 母項的第一個未完成子項開始。
4. 檢查 `git status --short`，判斷是否有中斷前留下的未提交變更。
5. 不得只依據模型記憶判斷完成狀態。

---

## QA 規則

`/goal` 內每個子項都要遵守 `specs/qa-spec.md`。

基本要求：

1. Python 測試與 QA 必須使用專案 `.venv`。
2. 安全敏感、部署、外部整合、設定異動必須有對應 QA。
3. 涉及程式、設定、部署、安全或外部整合時，若沒有對應 QA 腳本，先補寫 QA 腳本。
4. 新增或修改 QA 腳本時，必須同時遵守 `specs/chinese-comment-style.md`。
5. 純文件子項若沒有自動化 QA，至少需記錄人工檢查方式與結果。
6. QA 結果必須寫入回報；若涉及部署或外部驗證，也要寫入 validation log。

---

## Commit 規則

`/goal` 內每個子項完成後，都必須 commit。有 `specs/git-commit-spec.md` 時依其細節；若專案缺該檔，仍須 commit，改用下列通用要求並在回報說明缺檔。

commit 前必須：

1. 檢查 `git status --short`。
2. 檢查 staged 或 working tree 變更摘要。
3. 確認不包含無關檔案。
4. 使用中文 Conventional Commit。
5. body 寫明做了什麼、為什麼、驗證結果。

未經使用者要求，不主動 `git push`。

---

## 授權與 Permissions 規則

`/goal` 不改變 permissions，也不代表自動同意所有工具操作。

執行 `/goal` 長任務前，應先使用 `/permissions` 或 `/status` 檢查目前模式。

建議搭配：

- `Ask for approval`：最高人工控制，適合高風險或不熟悉專案。
- `Approve for me`：中間方案，適合長任務；低風險操作可由自動審核處理，高風險操作仍保留可追蹤 approval。
- `Full Access`：最高自治，風險最高；不建議用於含 `.env`、Secret Manager、Cloud Run、Telegram webhook 或生產資源的專案，除非使用者明確要求。

AI 行為要求：

1. 需要 approval 時，直接發出工具層 approval request，不用額外用文字詢問一次。
2. 低風險重複 QA 可使用已核准 prefix。
3. 部署、Secret Manager、外部 webhook、gcloud、git commit、寫 `.git`、可能影響外部服務的操作，必須保留可追蹤 approval。
4. 不得為了減少 approval 而改用更寬泛或更危險的命令。

---

## 禁止事項

```
# 設定 /goal 後不讀 TODO.md 就繼續做                     ← 禁止
# 開始子項前沒有在 TODO.md 標註 `（進行中）`             ← 禁止
# 子項完成後只改 TODO.md，沒有更新來源文件               ← 禁止
# 子項完成後未跑 QA 就宣稱完成                           ← 禁止
# 新增或修改邏輯但未處理對應 unit test（有 spec 依之，無則依通用做法並記錄）  ← 禁止
# 新增可執行程式但註解未依規範（有 chinese-comment-style 依之，無則依通用做法）← 禁止
# 新增或修改敏感檔但未做備份提醒（有 keepass-spec 依之，無則依通用做法並記錄）← 禁止
# 子項完成後未 commit（缺 git-commit-spec 時仍須依通用 Conventional Commit）    ← 禁止
# 條件式情境已觸發但未處理、也未記錄缺檔或不適用原因                            ← 禁止
# 把 /goal 當成自動授權或跳過 approval 的理由             ← 禁止
# 為了避免 approval 改用 Full Access 或危險命令           ← 禁止
# 靠記憶宣稱母項完成，未做 completion audit              ← 禁止
```
