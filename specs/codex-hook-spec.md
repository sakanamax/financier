# Codex Hook 與自動化門禁維護規範

> 規範版本：1.2.1
>
> 最後更新：2026-11-22
>
> 適用工具：Codex CLI／Codex 本機工作區
>
> 離線驗證工具版本：`codex-cli 0.156.1`
>
> 範本來源：`agent_templates/codex/.codex/`
>
> 實作狀態：已建立並通過離線測試；複製至專案後仍須由使用者審查、信任並執行實機觸發測試

## 核心原則

**只參考 Antigravity 門禁的目的，不共用 Hook 設定、執行程式或輸入輸出協定。**

Codex 專案 Hook 必須放在 `.codex/hooks.json`，執行程式放在 `.codex/hooks/`。不得引用 `.agents/scripts/` 或 `.claude/hooks/`，確保其中一套工具的改版不會連帶破壞其他工具（註：OpenSpec `2.x` 將跨工具共用技能集中於 `.agents/skills/` 供 Codex 讀取，屬標準技能層架構，不違反門禁執行程式隔離原則；詳見 `specs/openspec-update-spec.md`）。

## 套用規範

- `specs/chinese-comment-style.md`
- `specs/dev-spec.md`
- `specs/git-commit-spec.md`
- `specs/keepass-spec.md`
- `specs/qa-spec.md`
- `specs/todo-spec.md`
- `specs/unit-test-spec.md`

## 設定與協定

1. 設定檔使用 `.codex/hooks.json`。
2. Shell 指令的 `PreToolUse` matcher 使用 `Bash`。
3. Hook 從 stdin JSON 的 `tool_name`、`tool_input.command`、`cwd` 與 `transcript_path` 讀取事件資料。
4. `PreToolUse` 阻擋使用 `{"decision":"block","reason":"..."}`；放行時 exit code 為 0 且不輸出內容。
5. `Stop` 要求 Codex 繼續修正時使用 `{"decision":"block","reason":"..."}`；放行時輸出空 JSON 物件 `{}`。
6. 必須檢查 `stop_hook_active`，避免相同失敗造成無限延續。
7. Repo 內命令必須從 Git 根目錄解析 `.codex/hooks/` 路徑，避免從子目錄啟動時失效。

## 授權差異

Codex `PreToolUse` 目前不得依賴 `permissionDecision: "ask"`。需要人工授權的建立分支與 `git push` 指令，Codex Hook 採取阻擋並要求使用者改由終端機執行；不得把 Antigravity 的 `decision: "ask"` 原樣複製到 Codex。

格式正確的 `git commit` 可由 Hook 放行，但是否允許提交仍必須遵守 `specs/git-commit-spec.md` 與目前 Codex permissions／sandbox，不得將 Hook 放行視為使用者授權。

## QA Stop 門禁分級

1. 專案或子專案存在 `scripts/qa/qa_all.py` 時，`check_qa_execution.py` 必須只執行該日常完整入口。
2. `qa_all.py` 必須依 `qa-spec.md` 驗證所有 `qa_*` 腳本已完整分類，Hook 不可以單純忽略清單代替防漏檢查。
3. 只有在 `qa_all.py` 不存在時，Hook 才可回退為逐支執行 QA。
4. Hook 必須保留 exit code `1`、`2` 與 timeout 失敗語意，不得將前置條件不足轉成成功。

## 版本與同步要求

1. 每支 `.codex/hooks/*.py` 必須宣告 `__version__`、`__last_updated__` 與 `__spec_ref__`。
2. 修改 Hook 邏輯時，必須同步更新 `.codex/CHANGELOG.md` 與 `.codex/template-manifest.json`。
3. `template-manifest.json` 必須記錄範本版本、最後更新、實作狀態、套用規範及每個 clone 的自動驗證方式。
4. 本規範與 Codex Hook 僅在功能語意上對齊其他工具，不要求檔案內容相同。

## 啟用與驗證

1. 複製 `.codex/` 後，先執行 Python 語法檢查與模擬 stdin 測試。
2. 在 Codex 中使用 `/hooks` 檢查 Hook 來源與完整命令。
3. 使用者必須自行審查並信任目前 Hook 定義；範本不得攜帶或偽造本機信任狀態。
4. 至少驗證安全 Bash 放行、敏感檔案 `git add` 阻擋、不合法 commit 阻擋，以及未完成 QA 時 Stop 延續。
5. Manifest 不得使用需人工維護的 `runtime_verified` Boolean；應宣告 `automatic_per_clone` 驗證模式、狀態檔、設定檔與必要事件。
6. 所有 Hook 必須經 `run_with_runtime_state.py` 透明轉送，並以目前 `.codex/hooks.json` 的 SHA-256 判定本機驗證狀態是否有效。
7. `.codex/runtime-state.local.json` 對 `PreToolUse` 與 `Stop` 各只記錄首次實際觸發時間，不得保存 prompt、命令、工具輸入或 Transcript。
8. 狀態檔、鎖定檔與暫存檔必須由 `.codex/.gitignore` 排除並以 `600` 權限建立；寫入採檔案鎖與原子替換，失敗不得影響門禁。
9. 離線模擬測試必須設定 `AGENT_HOOK_RUNTIME_STATE_DISABLE=1`，避免把人工測試誤記為 Codex 實機觸發。
