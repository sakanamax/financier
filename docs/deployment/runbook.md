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
- `Build Debug APK` step 會接著執行 `./gradlew assembleUntiedDebug`。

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
```

預期結果：
- QA 通過，確認 workflow 仍在 `master` 與 `feature/**` push 時觸發，使用 JDK 17、執行 `testUntiedDebugUnitTest` 與 `assembleUntiedDebug`，並上傳 artifact `financier-debug-apks`。
- QA 通過，確認 Dropbox 採用 `startOAuth2PKCE`、`APP_KEY` 未留白，且使用 `DbxCredential.Writer` / `Reader` JSON 序列化憑證（無長度猜測邏輯）。
- QA 通過，確認 Google Drive 資料夾查詢正確讀取 `getAppFolder().files` 並排除 `trashed = false` 垃圾桶資料夾。

下載 Actions artifact：

```bash
gh run download <run-id> --name financier-debug-apks
```

預期結果：
- 下載到包含 debug APK 的 artifact 目錄。
- 目前 artifact 解壓後的 APK 路徑為 `untied/debug/Financier.apk`。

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

注意：本專案目前採雲端建置 `untiedDebug` 測試包，工作區內**尚無任何已建立之實體敏感檔案**（完整清單同步維護於根目錄 `README.md`）。

| 檔案 | 內容 | KeePassXC 備份方式 |
|------|------|-------------------|
| *(目前尚無已建立之實體敏感檔案)* | — | — |

附註（已在 `.gitignore` 排除，未來若需要建置正式簽章版或啟用雲端憑證，建立後需立即備份至 KeePassXC）：
- `Keys/financier.properties`（備註欄 + 自訂保護欄位，Entry：`financier/Keys/financier.properties`）
- `Keys/Signing.keystore`（附件上傳，Entry：`financier/Keys/Signing.keystore`）
- `fastlane/.env.default`、`fastlane/fastlane_key.json`（備註欄／附件，Entry：`financier/fastlane/<檔名>`）
- `_prepare_dropbox_keys.sh`、`.env`（備註欄，Entry：`financier/<檔名>`）
