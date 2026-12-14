# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-15

---

## 進行中

- [ ] **回修母庫 `sakana_lab` Git 門禁與 Commit 規範並同步回本專案**：修補 `check_git_command.py` 串接指令短路與授權攔截缺口，補齊單人／團隊 Commit 與 Goal 規範後同步回 `financier`。→ [`docs/sakana-lab-hook-fix-plan.md`](./docs/sakana-lab-hook-fix-plan.md)
  - [ ] 於母庫 `/Users/max/Downloads/GitLab/sakana_lab` 更新 `specs/git-commit-spec.md`、`specs/git-team-commit-spec.md` 與 `specs/antigravity-goal-spec.md`（進行中）
  - [ ] 於母庫升級 Antigravity（`v1.3.7`）與 Codex（`v1.2.2`）之 `check_git_command.py` 門禁範本與 `CHANGELOG.md`，通過 `ruff check` 與離線情境測試
  - [ ] 自母庫同步新版 `specs/` 與 `.agents/` 回 `financier`，更新 `specs/.upstream-sync.json` 與母庫 `DOWNSTREAM_PROJECTS.md`

## CI/CD 與自動化

- [ ] **實機驗證與非官方測試版 APK 發布評估**：驗證雲端同步修復後的 APK，並評估建立固定簽章之個人 Fork Release 回應 Issue #25 使用者。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）備份至 KeePassXC
  - [ ] 下載固定簽章版 `untied/release/Financier.apk` 安裝至獨立測試手機，驗證 App 啟動與 Dropbox 授權備份／還原流程
  - [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性
