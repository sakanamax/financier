# Claude Code Hook 與自動化門禁維護規範

> 規範版本：0.2.0
>
> 最後更新：2026-11-21
>
> 適用工具：Claude Code
>
> 範本來源：`agent_templates/claude-code/.claude/`
>
> 實作狀態：僅建立規範與空白範本骨架，尚未建立或啟用 Hook

## 核心原則

Claude Code Hook 必須由 Claude Code 專屬實作與測試流程建立。Antigravity 與 Codex 的檔案只能作為門禁目的與預期行為參考，不得直接複製其設定格式、matcher、輸入欄位或回傳協定。

## 預計套用規範

- `specs/chinese-comment-style.md`
- `specs/dev-spec.md`
- `specs/git-commit-spec.md`
- `specs/keepass-spec.md`
- `specs/qa-spec.md`
- `specs/todo-spec.md`
- `specs/unit-test-spec.md`

## 實作限制

1. Claude Code 專案設定預計放在 `.claude/settings.json`，Hook 程式預計放在 `.claude/hooks/`。
2. 在 Claude Code 完成官方文件核對、離線測試與實機觸發測試前，不得建立可自動執行的 `settings.json`。
3. 不得引用 `.agents/scripts/` 或 `.codex/hooks/`，避免跨工具執行期相依（註：OpenSpec `2.x` 於 `.claude/skills/` 建立指向 `../../.agents/skills/` 的共用技能相對 symlink 屬標準技能層行為，不在禁止之列；詳見 `specs/openspec-update-spec.md`）。
4. 未實作前，範本 Manifest 只須標示 `implementation_status: "planned"`，不得加入需人工維護的 `runtime_verified` Boolean。
5. 後續實作時必須採每個 clone 自動驗證：以 `.claude/settings.json` 設定雜湊，在 `.claude/runtime-state.local.json` 固定大小快照中記錄必要事件的首次實際觸發時間。
6. 本機狀態、鎖定檔與暫存檔必須由 `.claude/.gitignore` 排除；不得記錄 prompt、命令、工具輸入、Transcript 或敏感資料。
7. 後續實作時必須補齊版本、CHANGELOG、測試案例、工作區信任說明及已知限制。
