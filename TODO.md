# Financier — 待辦事項

> 僅列未完成項目。結案時從此處刪除該行，並在對應文件標記 `[x]`。
> 最後更新：2026-12-02

---

## CI/CD 與自動化

- [ ] **設定 GitHub Actions 自動打包 APK**：建立可下載 APK 的測試發布流程，用來驗證 Google Drive / Dropbox 同步修復，並在需要時提供給 Issue #25 使用者測試。→ [`docs/github-actions-setup.md`](./docs/github-actions-setup.md)
  - [ ] 安裝並實機驗證 `untied/debug/Financier.apk`，確認 App 啟動、Google Drive 同步與 Dropbox 同步
  - [ ] 評估是否將驗證過的 APK 發布到個人 fork 的 GitHub Release，並清楚標示為 unofficial test build
  - [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性

## 技術債 (Tech Debt)

- [ ] **補齊雲端同步功能的 Unit Test**：針對 `GoogleDriveClient.kt` 與 `Dropbox.java` 的修復，補寫能重現 0 byte 上傳及 PKCE 驗證的測試案例。→ [`docs/cloud-sync-testing.md`](./docs/cloud-sync-testing.md)
  - [ ] 為 `GoogleDriveClient.kt` 補寫防空檔（0 byte）上傳與上傳失敗錯誤回傳的單元測試
  - [ ] 為 `Dropbox.java` 補寫 `startOAuth2PKCE` 認證流程與 `APP_KEY` 非空驗證的單元測試

## 開源貢獻

- [ ] **修復 Issue #7**：修正 Google Drive 每次備份皆重複建立新資料夾的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 從 `upstream/master` 切出 `fix-issue-7`，盤點 `GoogleDriveClient` 資料夾查詢條件並重現問題
  - [ ] 修正資料夾重用邏輯、補齊測試並提交英文 PR 回 upstream
- [ ] **處理 Issue #29**：改善特定畫面下 UI 文字顏色對比度不足不易閱讀的問題。→ [`docs/upstream-issues-backlog.md`](./docs/upstream-issues-backlog.md)
  - [ ] 從 `upstream/master` 切出 `fix-issue-29`，盤點問題畫面對應的 layout 與 color 資源設定
  - [ ] 調整文字顏色對比度、驗證顯示效果並提交英文 PR 回 upstream
