# 上游開源貢獻待辦背景 (Upstream Issues Backlog)

本文件記錄計畫回饋至官方倉庫 `handydevcom/financier` 的問題背景、分支原則與驗證子項。

## 開發與分支原則

依 [`financier.md`](../financier.md) 的雙軌開發策略，處理以下項目時必須：
1. 先同步 `upstream/master` 最新乾淨節點，並從 `upstream/master` 切出獨立修復分支（避免混入個人 `master` 的中文註解、`.agents/` 門禁或個人 CI）。
2. 在貢獻分支內維持全英文註解與英文 commit message，符合上游開源專案慣例。
3. 修復完成並通過測試後，將最小變更送 PR 回 `handydevcom/financier`。

---

## Issue #7：Google Drive 每次備份皆建立新資料夾

### 背景
使用者回報執行 Google Drive 雲端備份時，系統未正確重用既有備份資料夾，導致每次備份都在雲端硬碟產生重複的同名資料夾。

### 任務清單
- [ ] 從 `upstream/master` 切出 `fix-issue-7`，盤點 `GoogleDriveClient` 查詢目標資料夾條件並重現問題
- [ ] 修正資料夾查詢與重用邏輯，補齊單元測試並提交英文 PR 回 upstream

---

## Issue #29：UI 文字顏色不易閱讀

### 背景
部分畫面在特定主題／背景底色下，文字與背景對比度不足，影響日常記帳閱讀體驗。

### 任務清單
- [ ] 從 `upstream/master` 切出 `fix-issue-29`，盤點回報畫面對應的 layout 與 color 資源設定
- [ ] 調整文字與背景顏色對比度、截圖驗證顯示效果，並提交英文 PR 回 upstream
