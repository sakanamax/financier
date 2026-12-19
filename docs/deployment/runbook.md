# Runbook

本文件記錄專案中可重複執行的操作步驟與部署流程，確保任何人（或未來的自己）都能重現相同環境。

## 1. 環境準備
注意：本專案採雲端打包策略，本機不要求安裝 Android Studio 或 Android SDK。GitHub Actions 會在 Ubuntu runner 上準備 JDK 17 並執行 Gradle。

前置條件：
- GitHub fork 已設定為 `origin`。
- 目前工作分支為 `master` 或符合 workflow trigger 的 `feature/**` 分支。
- `.github/workflows/android-build.yml` 已存在。

確認分支與遠端：

```bash
git branch --show-current
git remote -v
```

預期結果：
- 分支顯示 `master`（或開發中的 `feature/<name>`）。
- `origin` 指向個人 fork，例如 `git@github.com:sakanamax/financier.git`。

## 2. 服務部署 / 打包 (APK)
推送分支以觸發 GitHub Actions：

```bash
git push origin master
```
（若在功能分支開發，改推 `git push origin feature/<name>`）

預期結果：
- GitHub Actions 產生一筆新的 workflow run。
- Workflow 名稱為 `Android CI (Auto Build APK)`。
- `Run All Unit Tests` step 會透過 Robolectric 4.11.1（SDK 34）執行全專案 `./gradlew testUntiedDebugUnitTest`（包含雲端同步與歷史單元測試）。
- `Build Debug APK` step 會執行 `./gradlew assembleUntiedDebug`。
- `Build Signed Release APK` step 在偵測到 GitHub Secrets（`SIGNING_KEYSTORE_BASE64` 等）時，會自動建置個人固定簽章版 `./gradlew assembleUntiedRelease` 並清除暫存金鑰目錄。

使用 GitHub CLI 查看最近的 workflow run：

```bash
gh run list --branch master --limit 5
```

預期結果：
- 可以看到最新 run 的狀態。
- 成功時狀態應為 `completed` 且 conclusion 為 `success`。

檢查 workflow 設定與雲端同步靜態防護契約是否符合預期：

```bash
scripts/qa/qa_github_actions_apk_workflow.sh
scripts/qa/qa_dropbox_auth.sh
scripts/qa/qa_google_drive_folder_reuse.sh
scripts/qa/qa_csv_export_category_guard.sh
scripts/qa/qa_ui_text_contrast_issue29.sh
scripts/qa/qa_unassigned_category_attribute_issue19.sh
```

預期結果：
- QA 通過，確認 workflow 仍在 `master` 與 `feature/**` push 時觸發，使用 JDK 17、執行 `testUntiedDebugUnitTest` 與 `assembleUntiedDebug`，並上傳 artifact `financier-debug-apks`。
- QA 通過，確認 Dropbox 採用 `startOAuth2PKCE`、`APP_KEY` 未留白，且使用 `DbxCredential.Writer` / `Reader` JSON 序列化憑證（無長度猜測邏輯）。
- QA 通過，確認 Google Drive 資料夾查詢正確讀取 `getAppFolder().files` 並排除 `trashed = false` 垃圾桶資料夾。
- QA 通過，確認 CSV 匯出具備分類空值防呆且 `allCategoriesMap` 涵蓋 `NO_CATEGORY` 與 `SPLIT_CATEGORY`。
- QA 通過，確認全專案 Toast 統一經由 `UiUtils.makeToast` 隔離日夜系統主題，且淺色底畫面皆明確指定高對比深色字體。
- QA 通過，確認 `DatabaseAdapter.kt` 與 `CategorySelector.kt` 具備未指派分類清單屬性（SQLite `NULL` / `null`）讀寫雙向防呆及對應回歸測試。

下載 Actions artifact：

```bash
gh run download <run-id> --name financier-debug-apks
```

預期結果：
- 下載到包含 APK 的 artifact 目錄。
- 解壓後包含兩個安裝包：
  - `untied/release/Financier.apk`：**推薦安裝**，由個人固定 Keystore 簽章，日後更新可直接覆蓋安裝免卸載（公開憑證 SHA-1：`14:9F:D9:9B:A0:32:12:D6:F7:CB:1C:4D:F9:92:CD:44:84:63:03:45`）。
  - `untied/debug/Financier.apk`：臨時 Debug 簽章測試包。

範例：

```bash
gh run download 27146328437 --name financier-debug-apks
find . -name '*.apk' -type f
```

注意：Actions artifact 主要供自己測試。若要提供給 upstream Issue #25 的其他使用者，應建立個人 fork 的 GitHub Release，並標示為 unofficial test build。

## 3. 驗證步驟
檢查 APK 檔案是否存在：

```bash
find . -name '*.apk' -type f
```

預期結果：
- 至少列出一個 APK 檔案。
- 目前 workflow 只建置 `untiedDebug`，預期應看到 `untied/debug/Financier.apk`。

安裝前注意事項：
- 個人 fork 產出的 APK 不是官方版本。
- 安裝前必須先從 Financier 匯出或備份資料。
- Debug APK 或個人簽章 APK 可能無法直接覆蓋官方版本。
- 若需要先卸載官方 App，必須先確認資料已備份，避免本機資料遺失。

驗證重點：
- App 可啟動。
- Google Drive / Dropbox 同步修復路徑可被測試。
- 若測試結果可用，再評估建立 GitHub Release 供 Issue #25 使用者自行下載。

## 4. Firebase Test Lab（進階，尚未串接）
注意：Firebase Test Lab 目前只作為進階 smoke test 評估項目，不取代實機 Google Drive / Dropbox 同步驗證。

前置條件：
- 已有可下載 APK，例如 `untied/debug/Financier.apk`。
- 已建立並設定 Firebase / Google Cloud 專案。
- 本機或 CI 已安裝 `gcloud` CLI，且具備 Firebase Test Lab 權限。

確認可用裝置：

```bash
gcloud firebase test android models list
```

預期結果：
- 可以看到 Test Lab 支援的 Android device model 清單。

執行 Robo Test 的概念指令：

```bash
gcloud firebase test android run \
  --type robo \
  --app untied/debug/Financier.apk \
  --device model=Pixel2,version=30,locale=en,orientation=portrait \
  --timeout 5m
```

預期結果：
- Firebase Test Lab 會安裝 APK 並執行 Robo Test。
- 測試結果可在 Firebase / Google Cloud 介面查看。

限制：
- Robo Test 適合確認 App 可安裝、可啟動、基本 UI 探索不 crash。
- Robo Test 不保證能完成 Google Drive / Dropbox OAuth 或真實同步流程。
- 若要測 cloud sync，仍應先在自己的實機上驗證，再考慮撰寫 instrumentation tests 或測試帳號流程。

## 5. 🔐 需要備份的檔案（不進 git）

以下實體檔案含有簽章私鑰或敏感密碼設定，已由 `.gitignore` 排除，必須手動備份至本機 KeePassXC（完整說明同步維護於根目錄 `README.md`）：

| 檔案 | 內容 | KeePassXC 備份方式 |
|------|------|-------------------|
| `Keys/Signing.keystore` | 個人固定簽章金鑰庫（PKCS#12，別名 `financier-personal`） | 附件上傳（Entry：`financier/Keys/Signing.keystore`） |
| `Keys/financier.properties` | `storeFile`、`keyAlias`、`storePassword`、`keyPassword` | 備註欄貼完整文字 + 密碼設自訂保護欄位（Entry：`financier/Keys/financier.properties`） |

附註（已在 `.gitignore` 排除、目前尚未建立，未來若建立需立即補備份至 KeePassXC）：
- `fastlane/.env.default`、`fastlane/fastlane_key.json`（備註欄／附件，Entry：`financier/fastlane/<檔名>`）
- `_prepare_dropbox_keys.sh`、`.env`（備註欄，Entry：`financier/<檔名>`）
