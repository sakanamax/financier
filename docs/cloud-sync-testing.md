# Cloud Sync 測試補齊計畫

本文件記錄 Google Drive / Dropbox 同步修復後需要補上的測試背景與驗收方向。

## 背景

Financier 目前的實際使用痛點集中在 Google Drive 與 Dropbox 同步。修復方向不只需要 APK 實機驗證，也需要補上可重複執行的 unit test，避免未來修改 cloud sync 流程時再次出現相同問題。

## 測試目標

- `GoogleDriveClient.kt`：覆蓋避免 0 byte 上傳的資料流與錯誤處理。
- `Dropbox.java`：覆蓋 Dropbox SDK 升級後的 PKCE 認證流程與 APP_KEY 設定。

## 待補案例

- [x] Google Drive 上傳時，確認實際送出的內容不是空檔。（`GoogleDriveClientTest.uploadFile_sendsNonEmptyBackupBytesToDrive_whenValidBackupFileProvided` + 0-byte 邊界測試）
- [x] Google Drive 上傳失敗時，確認錯誤能回傳到既有 sync 流程。（`GoogleDriveClientTest` 覆蓋網路 `IOException` 傳遞、未連線例外與 `createFile` 回傳 `false`）
- [x] Dropbox 認證流程使用 `startOAuth2PKCE`。（`DropboxTest` 覆蓋 `startAuth` 參數、`completeAuth` refreshToken / accessToken fallback、防誤覆寫與長短 Token 憑證分流）
- [x] Dropbox `APP_KEY` 不可留空。（`DropboxTest.appKey_isConfiguredAndNonBlank_forPkceAuthentication`）

## 驗證方式

- Unit test 依 `specs/unit-test-spec.md` 補齊正常、邊界與錯誤情境（共 12 個案例，已於 GitHub Actions run `46917639400` 與全量測試 run `47128070644` 執行 `:app:testUntiedDebugUnitTest` 全數通過）。
- 既有 shell QA `scripts/qa/qa_dropbox_auth.sh` 只作為設定檢查，不取代 unit test。
- 實機 APK 驗證仍用來確認真實 Google Drive / Dropbox 帳號與雲端檔案流程。

## 結案狀態

- 狀態：已完成結案
- 完成日期：2026-12-03
- 確認方式：GitHub Actions run `46917639400`（雲端同步專項 12 案例通過）與 run `47128070644`（升級 Robolectric `4.11.1` 後全專案 **273 個單元測試 100% 通過**）
- 結案說明：已完成 `GoogleDriveClient.kt`（5 案例）與 `Dropbox.java`（7 案例）可測試性接縫重構與三態測試覆蓋，並順手修復上游遺留之分類快取跨庫污染、空分類標題 NPE、CSV 轉帳匯出、同毫秒滾動餘額與月排程時間歸零共 6 處缺陷，納入 CI 每次自動執行守護。
