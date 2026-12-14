# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-14

---

## 進行中

- [ ] **修復 Issue #33**：修正匯出 CSV 遇到未分類、轉帳或拆帳交易時發生 NPE 中斷導致產出空白檔案的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 補齊未分類交易 CSV 匯出單元測試與靜態回歸 QA 腳本，並通過雲端 CI 全套測試驗證（進行中）
  - [ ] 從 `upstream/master` 切出純英文分支 `fix-issue-33` 提交最小修復 PR 回 upstream

## 開源貢獻

- [ ] **處理 Issue #29**：改善特定畫面下 UI 文字顏色對比度不足不易閱讀的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 從 `upstream/master` 切出 `fix-issue-29`，盤點問題畫面對應的 layout 與 color 資源設定
  - [ ] 調整文字顏色對比度、驗證顯示效果並提交英文 PR 回 upstream

## CI/CD 與自動化

- [ ] **實機驗證與非官方測試版 APK 發布評估**：驗證雲端同步修復後的 APK，並評估建立固定簽章之個人 Fork Release 回應 Issue #25 使用者。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）備份至 KeePassXC
  - [ ] 下載固定簽章版 `untied/release/Financier.apk` 安裝至獨立測試手機，驗證 App 啟動與 Dropbox 授權備份／還原流程
  - [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性
