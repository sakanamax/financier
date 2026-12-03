# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-03

---

## 進行中

- [ ] **修復 Issue #7**：修正 Google Drive 每次備份皆重複建立新資料夾的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 建立開發分支修正 `DriveExtensions` 資料夾查詢與重用邏輯，補齊單元測試並通過雲端 CI 驗證（進行中）
  - [ ] 合併回個人 `master`，並從 `upstream/master` 切出純英文分支 `fix-issue-7` 提交 PR 回 upstream

## 開源貢獻

- [ ] **補強 Issue #25 Dropbox 憑證序列化**：將 Dropbox 憑證存取改為官方 `DbxCredential` JSON 序列化，消除長度閾值誤判風險。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 改用 `DbxCredential.Writer` / `Reader` 儲存與還原憑證（保留舊版長效 Token 相容），更新單元測試與 QA 腳本並通過 CI
  - [ ] 合併回個人 `master`，並從 `upstream/master` 切出純英文分支 `fix-dropbox-credential` 提交 PR 回 upstream
- [ ] **處理 Issue #29**：改善特定畫面下 UI 文字顏色對比度不足不易閱讀的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 從 `upstream/master` 切出 `fix-issue-29`，盤點問題畫面對應的 layout 與 color 資源設定
  - [ ] 調整文字顏色對比度、驗證顯示效果並提交英文 PR 回 upstream

## CI/CD 與自動化

- [ ] **實機驗證與非官方測試版 APK 發布評估**：驗證雲端同步修復後的 APK，並評估建立固定簽章之個人 Fork Release 回應 Issue #25 使用者。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 先手動匯出舊版備份檔後，於實機安裝測試 APK 驗證 App 啟動與 Dropbox 授權備份／還原流程
  - [ ] 評估配置個人固定簽章 Keystore（備份至 KeePassXC 與 GitHub Secrets）以支援後續升級免卸載與個人 GCP Google Drive OAuth
  - [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性
