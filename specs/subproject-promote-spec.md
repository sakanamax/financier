# 子專案獨立升級規範 (Subproject Promotion Specification)

> 最後更新：2026-11-23
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

本規範定義將暫存或階段性子專案（如 `02_實作中/` 下的專案）升級為「獨立 Git 版本庫」的標準作業程序 (SOP)，確保專案自包含、門禁健全，並徹底防止外層母庫產生 Git 狀態污染與變更雜訊。

---

## 核心原則

1. **自包含原則 (Self-contained)**
   - 升級為獨立專案後，該專案必須具備自主運作所需之全部要素（包含規範庫 `specs/`、門禁系統 `.agents/`、依賴清單與環境範本）。
   - 專案未來無論被移動到任何環境或獨立推送至遠端儲存庫（GitHub/GitLab），均能獨立遵循相同規範，不依賴母庫外部資源。

2. **隔離處置原則 (Isolation)**
   - **禁止直接在母庫內部進行子專案的初次大規模 Git 初始化與提交流程**。
   - 必須透過「**移出母庫 ➔ 外部獨立處置 ➔ 搬回母庫**」的物理隔離機制，重置母庫對該子目錄的檔案索引快取，避免 IDE 原始碼控制視窗或 `git status` 湧入數十個散落的變更通知。

3. **安全防護優先 (Security First)**
   - 在執行任何 `git add` 之前，必須嚴格審查 `.gitignore`，確保 API Key、OAuth Token 快取、`.env` 與 Python 虛擬環境等敏感資訊已被妥善排除。

4. **就近感知門禁 (Local-first Gatekeeping)**
   - 依實際使用工具選用 [Antigravity Hook](antigravity-hook-spec.md)、[Codex Hook](codex-hook-spec.md) 或 [Claude Code Hook](claude-hook-spec.md) 規範；各工具範本與執行程式必須互相隔離，不得假設 Hook 協定相容。

---

## 適用情境

- **概念驗證 (POC) 成熟**：當暫存實驗性功能開發完成，決定轉為常態性、可重複維護之獨立專案時。
- **母庫狀態噪音消除**：當子專案內部產生的多份文件、日誌或程式碼導致母庫（如 `lab_temp`）出現大量未追蹤 (Untracked) 檔案警告時。
- **多團隊/多工具協作準備**：當專案準備指派給其他開發者或獨立建立 GitLab/GitHub 遠端儲存庫時。

---

## 標準作業程序 (SOP)

### 步驟一：補齊自包含規範庫 (`specs/`)
將母庫的 `specs/` 目錄完整複製至子專案根目錄下：
```bash
cp -R specs/ "<專案目錄>/specs/"
```
- **檢驗重點**：確認包含 `todo-spec.md`、`git-commit-spec.md`、`dev-spec.md` 及實際使用工具對應的 `*-hook-spec.md` 等核心規範文件。

### 步驟二：補齊就近感知門禁系統
從母庫 `agent_templates/` 選擇實際使用工具的範本，將範本內容複製至子專案根目錄。不得以萬用字元 `*` 複製，避免遺漏 `.agents/`、`.codex/` 或 `.claude/` 隱藏目錄：
```bash
rsync -a --exclude '__pycache__' \
  "agent_templates/<antigravity|codex|claude-code>/" \
  "<專案目錄>/"
```
- **檢驗重點**：確認工具原生設定目錄、`template-manifest.json` 與 Hook 程式完整，且 Manifest 的版本、更新日期、套用規範及自動驗證方式與母庫一致。執行期驗證狀態必須由每個 clone 自動產生且不得納入 Git；Claude Code 範本在尚未實作期間只可保留空白骨架，不得宣稱 Hook 已啟用。
- **OpenSpec 共存注意**：`rsync` 嚴禁加上 `--delete`，避免刪除子專案內已建立的 `.agents/skills/openspec-*` 或 `.openspec-target`；若子專案使用 OpenSpec，請一併依 [openspec-update-spec.md](openspec-update-spec.md) 確認版本與 `skillsScope` 設定。
- **母庫來源指紋與註冊表登記**：於 `<專案目錄>/specs/.upstream-sync.json` 寫入母庫名稱、當下 `HEAD` short SHA、日期與套用之範本版本（格式見母庫根目錄 `DOWNSTREAM_PROJECTS.md`），並於升級完成後將新獨立專案補登至母庫 `DOWNSTREAM_PROJECTS.md`。

### 步驟三：移出母庫進行實體隔離
將子專案目錄整體搬移至母庫外層同級目錄（如上一層的 `local_lab/`）：
```bash
mv "<專案路徑>" "../<專案名稱>"
```
- **目的**：中斷母庫 Git 檔案監視器對該子目錄所有內部檔案的追蹤，讓母庫 Git 狀態瞬間乾淨。

### 步驟四：獨立版本庫處置 (Git Init & Initial Commit)
切換至外部的獨立目錄，執行 Git 初始化與提交：
1. **初始化版本庫**：
   ```bash
   cd "../<專案名稱>"
   git init -b main
   ```
2. **驗證 `.gitignore`**：
   確認 `.env`、`tokens/`、`__pycache__/`、`.venv/`、`.DS_Store` 已被明確排除。
3. **暫存所有納管檔案**：
   ```bash
   git add .
   ```
4. **依照 `git-commit-spec.md` 執行首次提交**：
   ```bash
   git commit -m "feat: 初始化 <專案名稱> 專案架構與規範

   - 建立專案核心程式與技術選型說明
   - 建立操作手冊與驗證日誌
   - 建立環境設定範本與忽略清單
   - 建立待辦事項追蹤清單 (TODO.md)
   - 導入自包含專案規範庫 (specs/) 與工具專屬門禁系統"
   ```

### 步驟五：搬回母庫階段分類目錄
提交完成後，將已擁有獨立 `.git` 的專案目錄完整搬回原階段目錄：
```bash
cd "<母庫根目錄>"
mv "../<專案名稱>" "<原階段目錄>/<專案名稱>"
```

### 步驟六：雙向狀態與門禁驗收
在搬回後必須執行兩項驗證：
1. **子專案內部驗證**：
   ```bash
   git -C "<原階段目錄>/<專案名稱>" status
   # 預期輸出：nothing to commit, working tree clean
   ```
2. **母庫外層驗證**：
   ```bash
   git status
   # 預期輸出：僅顯示子專案單一目錄為 Untracked，無任何零散子檔案
   ```
3. **門禁腳本自我測試**：依實際套用的工具執行對應版本與模擬輸入測試；Codex 另須進入 `/hooks` 審查及信任，Claude Code 空白骨架則不得宣稱已啟用。
   ```bash
   python3 "<原階段目錄>/<專案名稱>/.agents/scripts/check_todo_format.py" --version
   python3 "<原階段目錄>/<專案名稱>/.codex/hooks/run_stop_gates.py" --version
   ```

---

## 自動化執行腳本範本 (Promotion Script)

在母庫根目錄執行以下複合指令可一氣呵成完成升級：

```bash
SUBPROJECT="02_實作中/20260912_google_doc_mcp"
PROJECT_NAME="$(basename "$SUBPROJECT")"
PARENT_DIR="$(dirname "$(pwd)")"
TEMPLATE_NAME="antigravity" # 或 codex；claude-code 尚未實作 Hook

# 1. 補齊 specs 與工具專屬範本
cp -R specs "$SUBPROJECT/"
rsync -a --exclude '__pycache__' "agent_templates/$TEMPLATE_NAME/" "$SUBPROJECT/"

# 2. 移出隔離
mv "$SUBPROJECT" "$PARENT_DIR/$PROJECT_NAME"

# 3. 獨立 Git 處置與首次提交
(
  cd "$PARENT_DIR/$PROJECT_NAME" && \
  git init -b main && \
  git add . && \
  git commit -m "feat: 初始化 $PROJECT_NAME 專案架構與規範

- 建立專案核心架構、手冊與驗證日誌
- 導入自包含專案規範庫 (specs/) 與工具專屬門禁系統"
)

# 4. 搬回原目錄
mv "$PARENT_DIR/$PROJECT_NAME" "$SUBPROJECT"

# 5. 驗證
git -C "$SUBPROJECT" status
git status -s
```

---

## 驗收檢核清單 (Checklist)

| 檢核項目 | 標準要求 | 確認 |
| :--- | :--- | :---: |
| **自包含規範** | 子專案根目錄下有獨立的 `specs/` 目錄 | [ ] |
| **就近感知門禁** | 子專案根目錄下有選定工具的原生設定目錄、Manifest 與獨立 Hook 程式 | [ ] |
| **母庫同步留痕** | 子專案已建立 `specs/.upstream-sync.json` 指紋檔，且已登記至母庫 `DOWNSTREAM_PROJECTS.md` | [ ] |
| **敏感金鑰防護** | `.gitignore` 已正確忽略 `.env`、憑證 JSON 與 Token 快取 | [ ] |
| **獨立 Commit** | 專案擁有獨立的 `main` 分支與符合 Conventional Commit 的 Root Commit | [ ] |
| **母庫無雜訊** | 母庫 `git status` 不出現子專案內部的個別散落檔案 | [ ] |
| **門禁執行通過** | 完成離線模擬測試，並由選定工具確認載入、信任與實際觸發 | [ ] |

---

## 禁止的行為 (Anti-patterns)

```text
# 在未建立 .gitignore 前直接執行 git add .                       ← 嚴格禁止（易外洩金鑰）
# 在母庫內直接 git init 並提交，導致母庫 Git 索引混亂與檔案鎖定   ← 禁止
# 升級為獨立專案卻未複製 specs/ 與工具專屬範本，造成規範斷層    ← 禁止
# 首次提交訊息使用隨意的 "init"、"initial commit"，未依循規範    ← 禁止
# 搬回後未執行 git status 驗證雙向工作區狀態                     ← 禁止
```
