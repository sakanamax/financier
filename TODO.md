# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-14

---

## 進行中

- [ ] **處理 Issue #29**：改善特定畫面下 UI 文字顏色對比度不足不易閱讀的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 修正日間模式 Toast 白字淺底與淺米白對話框（Filter / Calculator / Recur）漏改深色字問題，補齊對比度單元測試與 QA 並通過 CI（進行中）
  - [ ] 從 `upstream/master` 切出純英文分支 `fix-issue-29` 提交 PR 回 upstream

## CI/CD 與自動化

- [ ] **實機驗證與非官方測試版 APK 發布評估**：驗證雲端同步修復後的 APK，並評估建立固定簽章之個人 Fork Release 回應 Issue #25 使用者。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）備份至 KeePassXC
  - [ ] 下載固定簽章版 `untied/release/Financier.apk` 安裝至獨立測試手機，驗證 App 啟動與 Dropbox 授權備份／還原流程
  - [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性
