# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-19

---

## 進行中

- [ ] **實機驗證與非官方測試版 APK 發布評估**：驗證雲端同步修復後的 APK，並評估建立固定簽章之個人 Fork Release 回應 Issue #25 使用者。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）備份至 KeePassXC（進行中）
  - [ ] 下載固定簽章版 `untied/release/Financier.apk` 安裝至獨立測試手機，驗證 App 啟動與 Dropbox 授權備份／還原流程
  - [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性

## 開源貢獻 (Upstream Issues)

- [ ] **修復上游 Issue #19 未指派分類清單屬性交易編輯閃退**：完成個人分支讀寫防呆修復、Robolectric 測試與雲端 CI 驗證後待檢視確認。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 於 `feature/fix-issue-19` 完成修復、單元測試與 QA 腳本並通過個人倉庫 GitHub Actions 全套單元測試
  - [ ] 待檢視確認後決定合併回個人 `master` 與整理純英文分支回饋 upstream
