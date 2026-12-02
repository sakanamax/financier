# OpenSpec 版本判別與 2.x 安全轉移規範

> 最後更新：2026-11-21
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

適用情境：任何引用母庫 `specs/` 與 `agent_templates/` 之專案，在搭配 OpenSpec 執行規格驅動開發（SDD）時判斷專案屬於 `1.x` 或 `2.x` 的標準依據，以及將既有 `1.x` 專案安全轉移至 `2.x`（建議 `2.1.1+`）的人工確認作業程序（SOP）。

---

## 核心原則

1. **雙層偵測（專案目錄特徵優先 × 本機 CLI 版本核對）**：
   不同專案的升級進度不同，AI **不得只看本機 `openspec --version` 就假設專案已是 `2.x`**，也不得拿 `1.x` CLI 操作已升級為 `2.x` 的專案。動手前必須同時檢查「專案目錄實體檔案」與「本機 CLI 版本」。
2. **未經人類明確同意，嚴禁擅自升級或改寫專案結構**：
   偵測到本機 CLI 與專案結構存在版本落差時，AI **絕對禁止自行執行 `openspec update` 或 `openspec init`**。必須先向人類報告偵測結果與影響細節，取得確認後才可執行。
3. **技能存放範圍預設推薦「專案內保留（Project Scope）」，但必須先與人類確認並說明細節**：
   OpenSpec `2.1+` 支援將技能放在專案內（`project`）或本機全域（`global`）。本規範以 **`skillsScope: project` 為預設推薦選項**，但 AI 每次執行初始化或升級前，都必須向人類完整說明兩種模式的差異細節並取得明確選擇。
4. **先 `--dry-run` 預覽，確認無誤再正式寫入**：
   執行版本轉移前，必須先跑 `openspec update --dry-run`，將預計新增、更新、建立 symlink 與刪除的檔案清單交由人類過目，確認不會誤傷自訂檔案或母庫門禁後，才可正式執行。

---

## OpenSpec 1.x 與 2.x 架構與語法差異對照

### 1. 目錄結構演進（消除 `.agent` 單複數分裂與多工具重複檔案）

| 比較面向 | OpenSpec 1.x（舊版架構） | OpenSpec 2.x — Project Scope（預設推薦） | OpenSpec 2.x — Global Scope（2.1+ 選用） |
| :--- | :--- | :--- | :--- |
| **技能主目錄** | 各工具分散存放：<br>• Antigravity：**`.agent/skills/`**（單數）<br>• Codex：`.codex/skills/`<br>• Claude Code：`.claude/skills/`<br>• Gemini CLI：`.gemini/skills/` | 跨工具統一集中於複數目錄：<br>**`.agents/skills/openspec-*/SKILL.md`**<br>並由 `.agents/skills/.openspec-target` 記錄啟用工具清單 | 集中於本機家目錄：<br>**`~/.agents/skills/`**（及工具專屬全域目錄），專案 Repo 內不放 `openspec-*` 技能檔 |
| **獨立目錄工具銜接** | 於 `.claude/skills/`、`.gemini/skills/` 各自產生重複實體檔案 | Antigravity、Codex 直接讀取 `.agents/skills/`；Claude Code、Gemini CLI 等自動於 `.claude/skills/openspec-*` 建立指向 `../../.agents/skills/openspec-*` 的相對 symlink | 各工具直接讀取本機全域技能目錄，專案內不建立 `.claude/skills/openspec-*` |
| **Slash Command 檔** | 產生 `.claude/commands/opsx/*.md`、`.agent/workflows/opsx-*.md`、`.gemini/commands/opsx/*.toml` | **全面廢除並自動清理**（2.0 起僅安裝 Skills，不再產生 `opsx` command 檔） | **全面廢除** |
| **專案設定鎖定** | 無 `skillsScope` 欄位 | 於 `openspec/config.yaml` 寫入 **`skillsScope: project`**，團隊成員拉取後不會被重複詢問 | `openspec/config.yaml` 不設 `skillsScope: project` |

### 2. 各 AI 工具呼叫語法對照表（`1.x` vs `2.x`）

OpenSpec `2.0` 起移除了所有 `/opsx:*` 斜線指令，改由各 AI 工具以其原生 Skill 語法呼叫。**特別注意 Codex CLI 僅辨識 `$` 前綴，不辨識 `/` 前綴**：

| 工作流階段 | OpenSpec `1.x` 指令 | OpenSpec `2.x`<br>（Antigravity / Claude Code / Gemini CLI） | OpenSpec `2.x`<br>（Codex CLI） | 對應 Skill 目錄名稱 |
| :--- | :--- | :--- | :--- | :--- |
| **探索需求**（只討論不寫檔） | `/opsx:explore` | `/openspec-explore` | `$openspec-explore` | `openspec-explore` |
| **建立提案**（產出變更規格） | `/opsx:propose` | `/openspec-propose` | `$openspec-propose` | `openspec-propose` |
| **依規格實作** | `/opsx:apply` | `/openspec-apply-change` | `$openspec-apply-change` | `openspec-apply-change` |
| **中途調整變更**（2.x 新增） | — | `/openspec-update-change` | `$openspec-update-change` | `openspec-update-change` |
| **驗收核對實作** | `/opsx:verify` | `/openspec-verify-change` | `$openspec-verify-change` | `openspec-verify-change` |
| **同步主規格** | `/opsx:sync` | `/openspec-sync-specs` | `$openspec-sync-specs` | `openspec-sync-specs` |
| **結案歸檔** | `/opsx:archive` | `/openspec-archive-change` | `$openspec-archive-change` | `openspec-archive-change` |

> 其他進階工作流（`openspec-new-change`、`openspec-continue-change`、`openspec-ff-change`、`openspec-bulk-archive-change`、`openspec-onboard`）亦遵循相同前綴規則（Codex 用 `$`，其餘工具用 `/` 或直接以自然語言點名該 Skill）。

---

## 雙層版本偵測規則（引用母庫專案必做檢查）

當 AI 在任何專案準備搭配 OpenSpec 工作，或使用者詢問專案 OpenSpec 狀態時，必須先執行以下**唯讀偵測指令**收集事實：

```bash
# 1. 檢查本機 OpenSpec CLI 安裝路徑與版本
which openspec && openspec --version

# 2. 檢查專案內 OpenSpec 主目錄與設定檔
ls -la openspec 2>/dev/null || true
cat openspec/config.yaml 2>/dev/null || true

# 3. 檢查 1.x 舊版與 2.x 新版特徵（包在 sh -c 內並加 || true，避免 macOS zsh 預設 nomatch 因無匹配萬用字元直接報錯中斷整行指令）
sh -c '
  ls -ld .agent .agent/skills/openspec-* .agent/workflows/opsx-* \
         .claude/commands/opsx .gemini/commands/opsx \
         .codex/skills/openspec-* .claude/skills/openspec-* \
         .agents/skills/.openspec-target .agents/skills/openspec-* \
         "$HOME"/.agents/skills/openspec-* 2>/dev/null || true
  cat .agents/skills/.openspec-target 2>/dev/null || true
  grep -rn "generatedBy:" .agent .agents/skills .claude/skills .codex/skills .gemini/skills 2>/dev/null || true
'
```

### 偵測結果判定與 AI 強制行為矩陣

| 情境 | 專案目錄實體特徵 | 本機 CLI 版本 | AI 必須採取的標準行為 |
| :--- | :--- | :--- | :--- |
| **A. 純 1.x 專案** | 存在 `.agent/skills/openspec-*`、`commands/opsx/`、`workflows/opsx-*`，或 `SKILL.md` 標示 `generatedBy: "1.x"`（或 `"0.x"`） | `1.x` | **依 1.x 模式運作**：提示與文件範例一律使用 `/opsx:*` 語法，不主動要求升級。 |
| **B. 待轉移專案<br>（專案 1.x × CLI 2.x）** | 同上（專案仍保留 `1.x` 結構或舊指令檔） | `2.x` | **暫停並詢問人類（禁止擅自改檔）**：<br>回報偵測到的 `1.x` 路徑與本機 `2.x` CLI 版本，詢問人類：<br>1. **先維持現狀**：本次任務不改動 OpenSpec 設定，沿用專案既有檔案繼續工作。<br>2. **執行 2.x 安全轉移**：依下節「安全轉移五步 SOP」進行升級。 |
| **C. 純 2.x 專案** | 無 `opsx` 指令檔與 `.agent/` 舊技能；且符合下列任一：<br>• **Project Scope**：有 `.agents/skills/.openspec-target` 或 `config.yaml` 含 `skillsScope: project`<br>• **Global Scope**：專案有 `openspec/`，且 `~/.agents/skills/openspec-*` 已安裝 | `2.x` | **依 2.x 模式運作**：依當前工具使用 `/openspec-*` 或 `$openspec-*`（Codex），禁止再輸出已廢除的 `/opsx:*` 指令。 |
| **D. 本機 CLI 過舊<br>（專案 2.x × CLI 1.x）** | 專案已具備上述 `2.x` Project 或 Global 特徵 | `1.x` 或未安裝 | **立即攔截警告**：嚴禁執行 `1.x` 的 `openspec init` 或 `openspec update`（會因不識 `2.x` 結構而重新寫入舊版重複檔案污染專案）。提醒人類先將本機 CLI 升級至 `2.1.1+`。 |
| **E. 未使用 OpenSpec** | 專案根目錄無 `openspec/` | 任意 | 直接遵循母庫 `specs/` 與 `TODO.md` 開發規範；若人類要求新導入 OpenSpec，確認本機 CLI 為 `2.1.1+` 後依 Step 2 確認存放範圍再執行 `openspec init`。 |

---

## OpenSpec 1.x → 2.x 安全轉移五步 SOP（強制人工確認）

當人類決定將既有專案從 `1.x` 升級至 `2.x` 時，AI 必須嚴格依序執行以下五個步驟，**不得跳步或合併省略人工確認**：

### Step 1：前置工作樹與自訂檔案安全盤點（唯讀）

1. **檢查 Git 工作樹乾淨度**：執行 `git status --short`。若工作樹尚有未提交的產品程式碼或無關修改，先請人類完成 commit 或暫存，確保升級變更可獨立檢視與回滾。
2. **確認 CLI 版本達標**：確認 `openspec --version` 為 **`2.1.1` 以上**（`2.1.0` 在公司內網或防火牆環境下可能因嘗試向 GitHub clone 技能而失敗；`2.1.1+` 已改為直接從本機 CLI 套件離線安裝技能）。若本機仍為 `1.x` 或 `2.1.0`，先請人類升級 CLI（例如 `npm install -g @fission-ai/openspec@latest` 或 `brew upgrade openspec`）。
3. **盤點 `.agent/` 與各工具目錄內的非官方自訂檔**：
   - 列出 `.agent/`（單數）、`.agents/`、`.claude/`、`.codex/`、`.gemini/` 底下的現有內容。
   - **特別檢查 `.agent/` 內是否有非 `openspec-*`／`opsx-*` 的手寫規則或自訂腳本**：OpenSpec `2.x` 遷移時只會搬移／清理其白名單內的官方檔案，若 `.agent/` 內有使用者自訂檔案，`.agent/` 目錄不會自動消失，需在後續步驟提醒人類決定去留。

### Step 2：向人類說明細節並確認技能存放範圍（預設推薦 Project Scope）

> **防卡死警告**：OpenSpec `2.1+` 在專案含有舊版技能且 `openspec/config.yaml` 尚未設定 `skillsScope` 時，直接於互動終端機執行 `openspec update` 會彈出選單等待方向鍵輸入，導致 AI 背景命令掛起（hang）；在非互動管線下則會跳過詢問。因此 AI **必須先在對話中向人類確認選擇**！

AI 提問時必須清楚列出以下兩個選項與完整細節，請人類確認：

```text
準備將本專案升級至 OpenSpec 2.x（CLI 版本：<x.y.z>）。
偵測到專案現有 1.x 路徑：<列出實際偵測到的路徑，如 .agent/skills/、.claude/commands/opsx/ 等>。

請確認本專案在 OpenSpec 2.x 的 Skills 存放方式：

A. 保留於專案內 — Project Scope（預設推薦）
   - 做法：在 `openspec/config.yaml` 寫入 `skillsScope: project`，將技能統一集中於專案 `.agents/skills/openspec-*`（記錄於 `.agents/skills/.openspec-target`），並自動清理 `.agent/` 與 `commands/opsx/` 舊檔。
   - 多工具處理：Antigravity 與 Codex 直接共用讀取 `.agents/skills/`；若有啟用 Claude Code / Gemini CLI，會自動在 `.claude/skills/` 建立指向 `../../.agents/skills/` 的相對 symlink。
   - 適用原因：技能隨 Git 版控走，團隊協作（2～4 人專案）或換電腦 pull 下來即可直接使用且版本一致。
   - 注意事項：若團隊有 Windows / WSL 雙端協作，Windows 端 Git 建議開啟 `git config core.symlinks true`（若未開啟，檢出後跑一次 `openspec update` 亦會自動轉為實體複本修復）。

B. 切換為本機全域共用 — Global Scope
   - 做法：將 `openspec-*` 技能安裝於本機家目錄（`~/.agents/skills/` 等），並將重複的技能檔從專案 Git 儲存庫中移除；專案內僅保留 `openspec/` 規格與變更目錄。
   - 適用原因：專案 Git 最乾淨，不會在每個子專案重複 commit 十幾個技能檔；適合純個人開發專案。
   - 注意事項：若為多人協作專案，每位團隊成員本機都必須自行升級 OpenSpec `2.1+` 並安裝全域技能。

請問要採用 A（預設專案內保留）還是 B（本機全域共用）？確認後我會先跑 `--dry-run` 預覽變更清單給你過目，不會直接改檔。
```

### Step 3：執行 `--dry-run` 預覽並交由人類複核

依人類在 Step 2 的選擇進行預覽：

1. 執行唯讀預覽：
   ```bash
   openspec update --dry-run
   ```
   - **若輸出出現 `Note: Legacy OpenSpec artifacts were found`**：可再補跑一次唯讀 `openspec update --dry-run --force` 查明額外列出的舊檔位置，區分是「本專案內舊檔（如早期 `0.x`/`1.x` 的 `AGENTS.md` 標記檔）」還是「**本機家目錄全域舊檔（如 `~/.codex/prompts/opsx-*.md`）**」。
2. AI 檢視 `--dry-run` 輸出並向人類回報四項重點：
   - **預計新增／更新／建立 symlink 的路徑**（如 `.agents/skills/openspec-*`、`.agents/skills/.openspec-target`、`.claude/skills/openspec-*`）。
   - **預計刪除的專案內 1.x 舊版路徑**（如 `.agent/skills/openspec-*`、`.agent/workflows/opsx-*.md`、`.claude/commands/opsx/*.md`、`.codex/skills/openspec-*`），並向人類說明：OpenSpec `2.x` 為避免新舊同名技能與廢棄指令並存衝突，會一併移除「未曾手動修改過的 `1.x` 官方原檔」（若有手動修改過則會自動保留不刪）。
   - **安全隔離確認**：明確核對母庫門禁與自訂資產（如 `.agents/hooks.json`、`.agents/scripts/`、`.agents/rules/`、`.agents/CHANGELOG.md`、`.codex/hooks/` 及非 `openspec-*` 的自訂技能）**不在刪除或覆寫清單中**。
   - **本機全域舊檔與 `.openspec-target` 連鎖影響提醒**：
     - 若偵測到 `~/.codex/prompts/opsx-*.md` 等家目錄舊檔，預設標準執行（不加 `--force`）只會更新本專案並保留家目錄舊檔，避免影響本機其他尚未升級至 `2.x` 的舊專案。
     - 若加 `--force` 一併清理家目錄舊檔，OpenSpec 會將家目錄曾設定過的工具一併寫入本專案 `.agents/skills/.openspec-target`（例如曾有 `~/.codex/prompts/` 會補入 `codex`；若曾有 `~/.claude/` 舊檔則可能額外建立 `.claude/skills/` symlink），必須在 `--dry-run --force` 預覽時先向人類點明。
3. **明確詢問刪除與寫入授權**：
   > 「請確認：是否同意新增上述 `.agents/skills/`（`2.x` 技能），並**一併移除上述專案內 `1.x` 舊版路徑**？（目前僅為 `--dry-run` 預覽，尚未改動任何檔案；確認同意後才會進入 Step 4 正式執行）」

### Step 4：正式執行轉移（非互動安全落地）

取得人類對 `--dry-run` 清單的同意後：

- **若人類選擇 A（Project Scope，預設）**：
  1. 先檢查 `openspec/config.yaml`：
     - 若檔案已存在：在不破壞既有 `schema`、`context`、`rules` 與手寫註解的前提下，補上 `skillsScope: project`。
     - 若檔案不存在：建立 `openspec/config.yaml`，寫入：
       ```yaml
       schema: spec-driven
       skillsScope: project
       ```
  2. **非互動安全執行（`< /dev/null` 防 PTY 卡死與防誤刪全域舊檔）**：
     部分 AI 工具（如 Antigravity CLI）在虛擬終端機（PTY）下執行命令時 `isTTY` 為真，若本機存有 `~/.codex/prompts/opsx-*.md` 等舊檔，直接執行 `openspec update` 會彈出互動詢問而卡住。因此預設應關閉標準輸入執行：
     ```bash
     # 標準執行（推薦）：僅轉移與清理本專案內檔案，保留 ~/.codex/prompts/ 等全域舊檔且不彈出互動選單
     openspec update < /dev/null
     ```
     *(僅當人類在 Step 3 明確指示要一併清除全域舊檔或舊版 Legacy 標記時，才改執行 `openspec update --force < /dev/null`。)*
  3. **檢查本機 Profile 是否遺漏 `2.x` 新增的核心技能 `openspec-update-change`**：
     從 `1.x` 首次升級上來的機器，OpenSpec 會將既有工作流自動轉為 `custom` profile，因而可能印出提示：`Your custom profile is missing 1 core workflow: update. Run 'openspec config profile core' to use the core set.`
     遇到此提示時，應詢問人類是否執行 `openspec config profile core && openspec update < /dev/null`，補齊 `2.x` 新增的 `openspec-update-change` 核心技能（本機只需切換一次，後續升級其他專案即自動套用完整 `core` 集合）。

- **若人類選擇 B（Global Scope）**：
  1. 若 `openspec/config.yaml` 先前曾設定 `skillsScope: project`，先移除該行。
  2. 依專案原本啟用的工具清單（可由 Step 1 偵測結果取得，如 `antigravity,codex,claude`）執行全域技能安裝與專案清理，或請人類於終端機執行互動切換：
     ```bash
     openspec init --scope global --tools <工具清單>
     ```

- **差異檔案保護處置（`Left N file(s) ... that differ`）**：
  OpenSpec `2.x` 若偵測到舊目錄（如 `.agent/` 或 `.claude/commands/opsx/`）中的檔案曾被使用者手動修改過，會刻意保留原檔不刪除並印出提示。遇到此訊息時，AI **嚴禁直接 `rm -rf` 刪除**，必須用 `diff` 比對新舊檔案差異並交由人類決定保留或移除。

### Step 5：遷移後驗收與雙向門禁自檢

轉移執行完畢後，AI 必須完成以下四項驗收並回報結果：

1. **舊版目錄清理確認**：
   - 確認 `commands/opsx/`、`workflows/opsx-*.md` 已清除。
   - 檢查單數 `.agent/` 目錄是否已自動移除；若 `.agent/` 仍存在，列出內部剩餘的非 OpenSpec 檔案，詢問人類是否要手動搬移至 `.agents/`。
2. **既有規格驗證（強制加 `--all --no-interactive` 防卡死）**：
   - 若專案 `openspec/specs/` 或 `openspec/changes/` 下已有規格文件，**必須加上 `--all --no-interactive`**（若省略目標參數，CLI 在 PTY 環境下會彈出 `? What would you like to validate?` 互動選單導致掛起）：
     ```bash
     openspec validate --all --no-interactive
     ```
     確認現有規格結構全數通過驗證。
   - *(補充說明：若額外加上 `--strict` 執行 `openspec validate --all --strict --no-interactive`，早期 `1.x` 歸檔自動產生的 `## Purpose: TBD - created by archiving change...` 佔位文字會被標為嚴格警告，此屬既有歷史內容而非 `2.x` 遷移損壞，可依需求再補寫 Purpose。)*
3. **母庫 Hook 門禁完好性驗證**（依專案實際安裝的範本執行）：
   ```bash
   # Antigravity 專案
   python3 .agents/scripts/check_todo_format.py --version

   # Codex 專案
   python3 .codex/hooks/run_stop_gates.py --version
   ```
4. **變更清單檢視、Commit 確認與重載提醒**：
   - 執行 `git status --short` 列出完整異動檔案。
   - 依專案適用的 Commit 規範（[git-commit-spec.md](./git-commit-spec.md) 或 [git-team-commit-spec.md](./git-team-commit-spec.md)）詢問人類是否提交本次 OpenSpec `2.x` 升級變更（建議獨立一筆 `chore: 升級專案 OpenSpec 配置至 2.x`）。
   - **提醒重載視窗／Session**：提醒人類完成升級後重新啟動 IDE 或重開 AI CLI Session，讓工具的技能索引從舊的 `.agent/skills/` 切換載入至新的 `.agents/skills/`。

---

## 與母庫 `specs/` 及 `agent_templates/` 的相容性規範

1. **Hook `EXCLUDE_DIRS` 必須同時保留 `.agent` 與 `.agents`**：
   - `.agents` 涵蓋 Antigravity 門禁與 OpenSpec `2.x` 跨工具共用技能目錄。
   - `.agent`（單數）必須持續保留於母庫所有門禁腳本（Antigravity 與 Codex）的 `EXCLUDE_DIRS` 中，確保尚未升級至 `2.x` 的舊專案在透過 `rsync` 更新母庫 Hook 時，不會將 `1.x` 的 `.agent/` 誤判為產品程式碼。
2. **跨工具共用 `.agents/skills/` 與門禁隔離原則不衝突**：
   - 母庫規定的「三套工具隔離原則」是指 **Hook 設定檔與門禁執行程式互不相依**（`.agents/hooks.json` + `.agents/scripts/`、`.codex/hooks.json` + `.codex/hooks/`、`.claude/settings.json` + `.claude/hooks/` 嚴格分離）。
   - OpenSpec `2.x`（Project Scope）在 Codex 或 Claude Code 專案中建立 `.agents/skills/openspec-*`（及 `.claude/skills/openspec-*` 相對 symlink），屬於業界標準的跨工具共用技能層，完全合法且不影響各工具獨立門禁運作。
3. **母庫範本套用（`rsync`）與 OpenSpec 技能共存安全**：
   - 母庫 `agent_templates/antigravity/` 僅存放門禁與規則（`hooks.json`、`scripts/`、`rules/`、`CHANGELOG.md`、`template-manifest.json`），不夾帶個人業務型 Skills。
   - 依 [agent_templates/README.md](../agent_templates/README.md) 使用 `rsync -a --exclude '__pycache__'`（**禁止加 `--delete`**）更新專案門禁時，不會刪除或覆蓋目標專案內既有的 `.agents/skills/openspec-*` 與 `.openspec-target`。
4. **`openspec/config.yaml` 豁免程式碼門禁**：
   - `openspec/` 位於所有 Stop Hook 的 `EXCLUDE_DIRS` 白名單內，因此新增或修改 `openspec/config.yaml` 不會觸發 `chinese-comment-style.md` 的大框註解攔截，也不會觸發 `dev-spec.md` 的 `validation_log.md` 更新要求；`.agents/skills/` 異動亦不會觸發 `.agents/CHANGELOG.md` 更新攔截。

---

## 禁止事項

```text
# 只看本機 openspec --version 就假設舊專案已是 2.x              ← 禁止
# 未經人類同意，AI 擅自執行 openspec update 或 openspec init     ← 禁止
# 未先說明 Project / Global 細節與確認選擇就直接執行升級         ← 禁止
# 略過 openspec update --dry-run 預覽直接改寫專案目錄            ← 禁止
# 在未設定 skillsScope 或未加 < /dev/null 時背景執行互動式 update ← 禁止
# 執行 openspec validate 時漏加 --all --no-interactive 導致卡死  ← 禁止
# 未經人類確認就加 --force 誤刪全域舊檔或擴充無關工具連結       ← 禁止
# 在 Codex CLI 中提示使用者輸入 /openspec-*（Codex 僅認 $ 前綴） ← 禁止
# 在 2.x 專案中繼續提示已移除的 /opsx:* 指令                     ← 禁止
# 拿 1.x CLI 對已升級為 2.x 的專案執行 openspec update           ← 禁止
# 擅自 rm -rf 被 OpenSpec 標記為內容有差異而保留的舊檔案         ← 禁止
# 從母庫 Hook 腳本 EXCLUDE_DIRS 移除 .agent 破壞 1.x 舊專案相容  ← 禁止
# 使用 rsync --delete 套用母庫範本導致刪光專案內的 openspec 技能 ← 禁止
```
