# Git Commit Message 規範

> 最後更新：2026-12-15
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

本專案 commit message 使用「中文 Conventional Commit」格式。
本文件為**單人開發版**規範；若專案同時存在 `specs/git-team-commit-spec.md`（多人團隊開發版），請依下方「雙規範並存時的模式判斷」決定適用流程。

---

## 格式

```text
<type>: <中文 subject>

<中文 body>
```

範例：

```text
feat: 新增互動式帳務專案選取工具

新增 CLI，讓使用者可從目前 gcloud 帳號可見的
Billing Account 互動選取 projects。

此流程避免在命令列輸入過長的 billing account id，
並支援 dry-run、append、replace 與 YES 確認。

驗證：
- py_compile 通過
- unittest discover 通過
- QA 腳本通過
```

---

## Subject 規則

- 必須使用中文。
- 必須加上 type 前綴。
- 長度不超過 50 個字。
- 使用祈使句或描述本次變更的動作。
- 不加句號。
- 不把大量細節塞進 subject。

好的範例：

```text
feat: 新增互動式帳務專案選取工具
docs: 重寫專案入口說明文件
fix: 修正盤點輸出欄位順序
test: 補齊帳務選取工具測試
chore: 移除過時更新紀錄
```

不好的範例：

```text
update
fix bug
調整
修改文件
新增工具和文件和測試以及很多其他東西
```

---

## Body 規則

- 必須撰寫 body。
- 必須使用中文。
- 每行不超過 72 個字。
- 說明「做了什麼」與「為什麼」。
- 若有測試或驗證，需列出結果。
- 不重複 subject。
- 不寫與本次 commit 無關的背景。

建議 body 結構：

```text
說明本次變更的主要內容。

說明這樣修改的原因、風險降低點或操作影響。

驗證：
- <驗證項目一> 通過
- <驗證項目二> 通過
```

---

## Type 定義

| type | 使用時機 |
| --- | --- |
| `feat` | 新增功能或使用者可見能力 |
| `fix` | 修正錯誤、行為不符預期或防呆缺口 |
| `docs` | 僅文件變更 |
| `test` | 新增或修改測試、QA，不改產品行為 |
| `refactor` | 重構既有程式，不改外部行為 |
| `chore` | 維護性工作，例如刪檔、整理設定、調整工具 |
| `style` | 格式、註解、排版，不改行為 |
| `perf` | 效能改善 |
| `build` | 建置、依賴、打包設定 |
| `ci` | CI/CD 設定 |

---

## 多類型變更

若一次 commit 包含多種類型，type 以「主要目的」為準。

建議優先順序：

1. `feat`
2. `fix`
3. `refactor`
4. `docs`
5. `test`
6. `chore`

範例：新增功能時同時補文件與測試，使用 `feat`。

```text
feat: 新增互動式帳務專案選取工具
```

範例：只重寫 README 與 runbook，使用 `docs`。

```text
docs: 重寫 Metrics Scope 操作文件
```

---

## 50/72 原則

- subject 不超過 50 個字。
- body 每行不超過 72 個字。
- subject 與 body 中間保留一個空行。

檢查方式：

```bash
git log -1 --pretty=%B
```

---

## 禁止事項

- 不使用英文 subject。
- 不省略 body。
- 不使用模糊訊息。
- 不把多行 body 寫成單一過長段落。
- 不把測試結果寫進 subject。
- 不在 body 中加入未執行的驗證項目。

---

## 分支策略

- AI **不得自行建立新分支**。若判斷需要開新分支（例如風險較高、需隔離的變更），必須**先向使用者說明原因並取得確認**後才可建立。
- 預設直接在「目前所在分支」上 commit；不確定時，先詢問，不可自行開分支。
- 即使 AI 工具內建「在預設分支（如 `main` 或 `master`）時先開分支再 commit」的預設行為，也須先經使用者確認，不可略過此規則。
- 此規則用意是防止分支被默默開立後遭忽略或忘記合併，確保使用者隨時掌握目前在哪個分支。
- **禁止用 `&&` 或 `;` 串接 Git 寫入指令**：AI 執行建立分支（`git checkout -b` / `git switch -c`）、提交（`git commit`）與推送（`git push`）時，**必須拆分為獨立的單一命令分次執行**，嚴禁使用 `&&`、`;` 或 `||` 串在同一行命令（避免 PreToolUse Hook 門禁在攔截前段指令時跳過後續檢查，並確保每次狀態變更操作獨立受審）。
- 是否與何時 `git push` 由使用者決定；未經要求不主動 push。
- **嚴禁 Force Push**：未經使用者明確下令，AI 絕對禁止執行 `git push --force` 或 `git push --force-with-lease`。

---

## 雙規範並存時的模式判斷（單人版 vs. 團隊版）

當專案之 `specs/` 目錄同時存在 `git-commit-spec.md`（單人版）與 `git-team-commit-spec.md`（團隊版），且使用者僅說「幫我 git commit」而未明確指定引用哪一份檔案時，AI 必須依下列順序判斷：

1. **使用者已明確指定檔案或模式**：
   - 若使用者明確指定（例如「依 `git-commit-spec.md`」或「依 `git-team-commit-spec.md`」），直接依指定規範執行。
2. **使用者未指定，且目前位於非主分支之個人功能分支（如 `<人名>/<type>/<中文描述>`）**：
   - 自動套用 `specs/git-team-commit-spec.md`（團隊模式），在當前功能分支提交並於提交後追問是否合併回主分支。
3. **使用者未指定，且目前位於主分支**：
   - 主分支指遠端預設分支（`main` 或 `master`），判定方式見 `git-team-commit-spec.md` 之「主分支名稱判定」。
   - AI **不得擅自假設模式**，必須先向使用者詢問確認：
     > 「偵測到專案同時有單人與團隊 Commit 規範，且目前位於 `<主分支>` 分支。請問這次要採用：
     > 1. **單人模式**（依 `git-commit-spec.md` 直接在 `<主分支>` commit）
     > 2. **團隊模式**（依 `git-team-commit-spec.md` 建立 `<人名>/<type>/<中文描述>` 分支並 commit）？」

---

## AI 協作規則

- **同意修改方案不等於授權提交或推送**：在非 `/goal` 長任務模式下，使用者回覆 `ok`、`好` 或同意修改方案時，僅授權執行檔案修改與測試／QA 驗證；完成修改與驗證後，AI **必須先停下回報變更與驗證摘要**，待使用者明確指示提交後才可執行 `git commit`，待明確指示推送後才可執行 `git push`。

當使用者要求「請 git commit」時，若沒有另行指定格式，AI 應先依上方「雙規範並存時的模式判斷」確認模式；確定採用本單人版規範時，執行 commit 前應先：

1. 檢查 `git status --short`。
2. 檢查 staged 或 working tree 變更摘要。
3. 確認不包含明顯無關或誤加入的檔案。
4. 使用中文 Conventional Commit。
5. 依「分支策略」處理：直接在目前分支提交；需要開新分支時先與使用者確認。
6. 在回覆中提供 commit hash、subject 與驗證摘要。

若使用者明確要求不同格式或流程，以使用者當下要求為準。
