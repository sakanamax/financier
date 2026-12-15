# 母庫 `sakana_lab` Git 門禁與 Commit 規範回修計畫

本文件記錄 2026-12-14 於 `financier` 實戰中發現之 `check_git_command.py` PreToolUse 門禁繞過問題、與 `git-team-commit-spec.md` / `*-goal-spec.md` 之連動分析，以及預計回修母庫 `/Users/max/Downloads/GitLab/sakana_lab` 並同步回本專案的驗收清單。

---

## 一、問題背景與根因盤點

1. **`"decision": "ask"` 遭全域 `always-proceed` 靜默放行**：
   - 現有 Antigravity 版 `check_git_command.py`（`v1.1.2`）對「建立分支」、「`git push`」及「未見使用者 `commit` 關鍵字之 `git commit`」皆回傳 `"decision": "ask"`。
   - 在舊版 `specs/antigravity-goal-spec.md` 建議設定 `"toolPermission": "always-proceed"` 的環境下，`"ask"` 會被全域自動核准吃掉而不跳出確認提示。
2. **`&&` / `;` 串接指令觸發「提前 `return` 短路」漏洞（Antigravity 與 Codex 兩套範本皆有）**：
   - `check_git_command.py` 將「建分支（檢查 1）」與「`git push`（檢查 2）」置於最前方並直接 `return`，導致當指令以 `git add ... && git commit -m "..." && git push` 串接時，後方的「敏感檔 `git add` 硬性阻擋（檢查 3）」與「`git commit` 50/72 格式阻擋（檢查 4）」完全被跳過未執行。
3. **純 Regex 掃描整串命令之誤殺與漏抓**：
   - 直接對整條 `cmd` 執行 `re.search(r"\bgit\s+push\b", cmd)`，一方面會誤擋引號內包含 `"git push"` 文字的 `git commit -m "..."` 或 `grep` 指令，另一方面對 `git -C <dir> push` 會漏抓。
4. **單人版與團隊版 Commit 規範、Goal 規範條文落差**：
   - `specs/git-team-commit-spec.md` 已明訂「禁止用 `&&` 或 `;` 串接建分支、`git commit` 與 `git push`」及「嚴禁擅自 Force Push」，但單人版 `specs/git-commit-spec.md` 漏列這兩條，且兩份皆需明確補上「使用者回覆 `ok` 同意改檔 ≠ 授權執行 `git commit` 或 `git push`」。
   - `specs/antigravity-goal-spec.md` 第 127、138 行仍建議舊版 `always-proceed`，應對齊 `agy` CLI `v1.5.7+` 原生支援的 `agentMode: "auto"` + `toolPermission: "request-review"`（與 `claude-goal-spec.md` 之 `Auto mode` 統一）。

---

## 二、回修設計重點（兼顧日常對話、團隊模式與 `/goal` 長任務）

1. **以 `shlex` 拆解實際執行的 Git 子命令（`extract_git_invocations`）**：
   - 依 `;`、`&&`、`||`、`|`、換行切分子句並略過 `-C` / `-c` 等全域旗標，精準解析每個 Git 子命令與參數，避免引號文字誤判。
2. **硬性 `"deny"`（Codex 為 `"block"`）永遠最優先執行，絕不短路**：
   - `git add` 觸及敏感檔案（`.env`、`*key*.json`、`*credential*.json`、`*.pem`、`*.p12`、`*.pfx`、`*.keystore`、`id_rsa`、`id_ed25519`）→ 一律 `deny`。
   - `git commit` 違反 `<type>: <中文主旨>`、Subject > 50 字、結尾句號、缺少中文 Body 或 Body 單行 > 72 字 → 一律 `deny`。
   - 同一行命令以 `&&` / `;` 混用串接「建分支、`git commit`、`git push`」任兩項以上寫入操作 → 一律 `deny`（強制 AI 拆為獨立單一命令執行）。
   - 未見明確 `force` 授權卻執行 `git push --force` / `--force-with-lease` → 一律 `deny`。
3. **人工確認分流（同時相容 `git-team-commit-spec.md` 簡短回覆與 `*-goal-spec.md` 過夜執行）**：
   - **相容 `/goal` 長任務自動 commit**：掃描 `transcript.jsonl` 的 `USER_INPUT` 與 `lastUserInput`，若對話處於尚未取消的 `/goal` 或 `goal-spec`（涵蓋 `antigravity-goal-spec.md` / `codex-goal-spec.md` / `claude-goal-spec.md`，防斜線前綴剝離）模式，格式合格的單獨 `git commit` 直接 `"allow"` 放行；**但 `git push` 與建分支在 `/goal` 下仍不自動放行**。
   - **相容團隊版 `"好"` / `"2"` 互動確認**：對於單獨執行的建分支、單獨執行的 `git push`、以及非 `/goal` 且當輪無明確 `commit`/`提交` 關鍵字的 `git commit`，Antigravity 版回傳 **`"force_ask"`**（強制跳出單次確認提示框、不寫入 Always Allow 快取；在無人工互動之 headless 模式則會自動拒絕）。

---

## 三、任務清單

- [x] 於母庫 `/Users/max/Downloads/GitLab/sakana_lab` 更新規範：`specs/git-commit-spec.md`（同步鏡像 `.agents/rules/git-commit-spec.md`）、`specs/git-team-commit-spec.md` 與 `specs/antigravity-goal-spec.md`（2026-12-15 完成更新並驗證雙向鏡像 100% 一致）
- [x] 於母庫升級 Antigravity（`v1.3.7` / `check_git_command.py v1.2.0`）與 Codex（`v1.2.2` / `check_git_command.py v1.1.0`）門禁範本，同步更新 `CHANGELOG.md`、`template-manifest.json`、`*-hook-spec.md` 與 `agent_templates/README.md`，並通過 `ruff check` 與 12 項離線情境測試（2026-12-15 於母庫提交 commit `81bf78b`）
- [x] 自母庫將新版 `specs/` 與 `.agents/`（`v1.3.7`）透過不含 `--delete` 之 `rsync` 同步回 `financier`，更新 `specs/.upstream-sync.json` 與母庫 `DOWNSTREAM_PROJECTS.md`（2026-12-15 完成同步至基準 `81bf78b` 並通過全套 QA 與門禁檢查）
