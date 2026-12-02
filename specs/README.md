# 專案規範與說明文件 (Specifications)

> 最後更新：2026-11-23
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

本目錄 (`specs/`) 用於統一存放專案的各式開發規範、準則與說明文件，以確保開發與維護時有一致的標準可循。

## 🔄 下游專案同步與母庫登記規則（AI 必讀）

若本專案為 `sakana_lab` 母庫（或你正以 `sakana_lab` 為上游來源將 `specs/` 同步至其他專案），AI 工具執行同步時**必須遵守以下雙向留痕規定**（完整協定與 JSON 欄位定義詳見母庫根目錄 `../DOWNSTREAM_PROJECTS.md`）：

1. **寫入下游指紋檔**：於**目標專案**建立或更新 `<目標專案>/specs/.upstream-sync.json`，記錄 `upstream_repo`（`"sakana_lab"`）、母庫當下 `upstream_commit`（short SHA）、`synced_at`（`YYYY-MM-DD`）及 `synced_components`（**嚴禁**在 `sakana_lab/specs/` 母庫自身建立此指紋檔）。
2. **回寫母庫註冊表**：若本機可存取 `sakana_lab/DOWNSTREAM_PROJECTS.md`，必須同步新增或更新該目標專案的登記列；若在跨環境／無母庫目錄的機器上同步，完成後必須主動提醒人類回母庫補登。
3. **保護下游專案自訂檔**：同步 `specs/` 時禁止使用 `rsync --delete` 誤刪目標專案額外新增的專屬規範文件。

## 📄 包含文件

* **[chinese-comment-style.md](./chinese-comment-style.md)**：中文註解風格指南。規範程式碼中撰寫中文註解時的格式與語氣。
* **[confluence-sync.md](./confluence-sync.md)**：Confluence 自動化寫入規範。規範 AI 將口述筆記整理後透過 API 寫入 Confluence 的認證、端點與不留暫存腳本的原則。
* **[dev-spec.md](./dev-spec.md)**：開發規範。涵蓋開發流程、env 檔與範例檔對齊、本機內容保留及部署文件更新標準。
* **[git-commit-spec.md](./git-commit-spec.md)**：Git Commit Message 規範（單人開發版）。定義中文 Conventional Commit、50/72 原則與 body 撰寫要求。
* **[git-team-commit-spec.md](./git-team-commit-spec.md)**：Git Commit Message 與團隊協作規範（多人開發版）。定義 2～4 人團隊之 `<人名>/<type>/<中文描述>` 短命分支、Commit 後主動追問合併與本地 AI Review 四步安全合併 SOP。
* **[language-linter-spec.md](./language-linter-spec.md)**：程式語言 Linter 工具鏈規範。定義各程式語言（Python、JS/TS、Shell 等）標準 Linter 選型、虛擬環境隔離與靜態檢查執行原則。
* **[linter-rule.md](./linter-rule.md)**：跨專案通案防呆與實機巡檢規則庫。收錄通案可實施但非全專案強制綁定之踩雷規則（含 Chrome DevTools 原生與 WSL 跨 Windows Host Handoff 巡檢模式、簡體字攔截、Leaflet 縮放防呆與 PWA 標籤規範）。
* **[antigravity-goal-spec.md](./antigravity-goal-spec.md)**：Google Antigravity (AGY) Goal 長任務執行規範（僅限 Google Antigravity）。定義 Antigravity `/goal` 長任務的啟動、子項追蹤、QA、commit 與恢復流程。
* **[claude-goal-spec.md](./claude-goal-spec.md)**：Claude Code Goal 長任務執行規範（僅限 Claude Code）。定義 Claude Code `/goal` 長任務的啟動、子項追蹤、QA、commit 與恢復流程。
* **[codex-goal-spec.md](./codex-goal-spec.md)**：Codex Goal 長任務執行規範（僅限 Codex CLI）。定義 Codex `/goal` 長任務的啟動、子項追蹤、QA、commit 與恢復流程。
* **[antigravity-hook-spec.md](./antigravity-hook-spec.md)**：Antigravity Hook 與自動化門禁維護規範，對應 `.agents/` 範本。
* **[codex-hook-spec.md](./codex-hook-spec.md)**：Codex Hook 與自動化門禁維護規範，對應 `.codex/` 範本與信任流程。
* **[claude-hook-spec.md](./claude-hook-spec.md)**：Claude Code Hook 規範骨架；目前尚未建立可執行 Hook。
* **[keepass-spec.md](./keepass-spec.md)**：KeePassXC 備份規範。說明含有敏感設定、密鑰或不進 git 檔案的備份原則。
* **[openspec-update-spec.md](./openspec-update-spec.md)**：OpenSpec 版本判別與 2.x 安全轉移規範。定義 1.x 與 2.x 雙層偵測、各工具呼叫語法對照、Project/Global 範圍確認及人工審核 `--dry-run` 五步升級 SOP。
* **[presentation-spec.md](./presentation-spec.md)**：簡報與展示規範。針對成果展示或專案相關簡報格式的準則。
* **[proxy-bypass-spec.md](./proxy-bypass-spec.md)**：Proxy Bypass / 內網連線規範。涵蓋內網、VPN、WSL、Docker 等環境下的 proxy 處理與 CA 信任設定。
* **[qa-spec.md](./qa-spec.md)**：測試與品管 (QA) 規範。定義 QA 觸發條件、腳本結構、env 設定異動驗證及 exit code 契約等品質管控要求。
* **[requirement-interview.md](./requirement-interview.md)**：需求訪談規範。定義 PM 與開發者協作提出需求時，由 AI 先查證、分角色提問並產出需求簡報再交接給規格工具的流程。
* **[subproject-promote-spec.md](./subproject-promote-spec.md)**：子專案獨立升級規範。規範子專案升級為獨立 Git 版本庫時的自包含要素、移出隔離、git init 處置與防母庫污染流程。
* **[todo-spec.md](./todo-spec.md)**：待辦事項規範。說明如何撰寫與管理專案中的 TODO 及任務追蹤項目。
* **[unit-test-spec.md](./unit-test-spec.md)**：Unit Test 規範。規範新增或修改邏輯單元時，同步撰寫與維護單元測試的原則。
* **[writing-style-spec.md](./writing-style-spec.md)**：寫作風格規範。針對 AI 工具協作撰寫部落格文章，模仿個人筆記風格的指南。

---
*保持規範文件的更新與落實，有助於提升專案的長期維護性！*
