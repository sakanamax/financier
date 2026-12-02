# Cloud Sync 測試補齊計畫

本文件記錄 Google Drive / Dropbox 同步修復後需要補上的測試背景與驗收方向。

## 背景

Financier 目前的實際使用痛點集中在 Google Drive 與 Dropbox 同步。修復方向不只需要 APK 實機驗證，也需要補上可重複執行的 unit test，避免未來修改 cloud sync 流程時再次出現相同問題。

## 測試目標

- `GoogleDriveClient.kt`：覆蓋避免 0 byte 上傳的資料流與錯誤處理。
- `Dropbox.java`：覆蓋 Dropbox SDK 升級後的 PKCE 認證流程與 APP_KEY 設定。

## 待補案例

- [ ] Google Drive 上傳時，確認實際送出的內容不是空檔。
- [ ] Google Drive 上傳失敗時，確認錯誤能回傳到既有 sync 流程。
- [ ] Dropbox 認證流程使用 `startOAuth2PKCE`。
- [ ] Dropbox `APP_KEY` 不可留空。

## 驗證方式

- Unit test 依 `specs/unit-test-spec.md` 補齊正常、邊界與錯誤情境。
- 既有 shell QA `scripts/qa/qa_dropbox_auth.sh` 只作為設定檢查，不取代 unit test。
- 實機 APK 驗證仍用來確認真實 Google Drive / Dropbox 帳號與雲端檔案流程。
