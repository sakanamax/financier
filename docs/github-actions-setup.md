# GitHub Actions 自動打包設定

## 背景與目的
目前 `financier` 的開發者需要在本地使用 Android Studio 或 Gradle 進行 APK 打包。為了避免本地開發環境設定的麻煩，我們將導入 GitHub Actions，實現雲端自動編譯。這讓每次推送到 GitHub 時都能自動產出最新的 APK，方便隨時安裝與測試。

本任務的實際目的，是支援 Financier 使用者視角的 cloud sync 修復驗證。專案負責人目前實際使用 Financier，且 Google Drive / Dropbox 同步問題會影響日常使用；因此需要先能產出可安裝 APK，在自己的裝置上驗證修復結果。若修復對 upstream Issue #25 的其他使用者也有幫助，可在個人 fork 提供明確標示的 unofficial test build，讓願意承擔風險的使用者協助測試。

### 核心架構決策：全雲端化 Android 開發 (Zero-Local-Environment)
因 Android 開發在專案負責人的整體工作比例中極低，為避免安裝龐大的 Android Studio 佔用本機硬碟與記憶體，本專案確立「**全雲端化 Android 開發**」的核心策略：
1. **程式碼編輯**：以輕量級本機編輯器（如 VS Code）或雲端 IDE 取代 Android Studio。
2. **編譯與打包**：完全依賴 GitHub Actions 的 Ubuntu 虛擬機進行 Gradle `assembleUntiedDebug` 編譯，本機不需安裝 Android SDK。
3. **測試與驗證**：搭配 GCP Credits，自動將打包完成的 APK 介接至 **Firebase Test Lab**，利用雲端實體機/虛擬機進行自動化 Robo 測試與除錯。

## 限制與前提
- 專案為 Android 應用程式，使用 Gradle 進行編譯。
- 需要確保 GitHub 提供的 Runner（虛擬機）能順利執行 `gradlew`。
- 目前目標為輸出 `untiedDebug` 版本（`assembleUntiedDebug`），若未來需要輸出 Release 版，需另外考慮 Keystore 的憑證安全管理。
- 由個人 fork 產出的 APK 不是官方版本，不得在 issue 或文件中暗示為官方 release。
- Debug APK 或個人簽章 APK 可能無法直接覆蓋官方安裝版本；測試者可能需要先卸載官方 App，這可能影響本機資料，因此必須先備份。

## 發布與驗證決策

### Actions Artifact
GitHub Actions artifact 是第一階段產物，主要用途是專案負責人自行下載並驗證同步修復。它適合開發者測試，但不適合作為長期提供給一般使用者的下載入口，因為 artifact 入口不直覺且可能有保存期限。

### GitHub Release
若 APK 經過基本驗證後需要提供給 upstream Issue #25 的其他使用者，應改放在個人 fork 的 GitHub Release。Release 說明必須包含：

- 這是 unofficial test build，不是官方 Financier release。
- 安裝前必須先從 Financier 匯出或備份資料。
- 由於 APK 簽章可能與官方版本不同，可能無法直接覆蓋安裝。
- 若需要先卸載官方版本，使用者必須自行確認資料已備份。
- 測試目標是 Google Drive / Dropbox 同步修復，不代表其他功能已完整驗證。

### Upstream PR
對外提供測試 APK 不取代 upstream PR。測試結果穩定後，仍需從乾淨 upstream 切出最小修復分支，避免混入個人 GitHub Actions、中文文件或其他個人化基礎建設。

### Firebase Test Lab
Firebase Test Lab 是進階驗證選項，適合在 GitHub Actions 成功產出 APK 後執行 Robo Test，確認 APK 能在雲端 Android 裝置安裝、啟動，並經過基本 UI 探索而不明顯 crash。

目前決策：
- 第一階段不直接串接 Firebase Test Lab，先以 Actions artifact + 實機驗證為主。
- Firebase Test Lab 的定位是 cloud smoke test，不取代專案負責人的實機 Google Drive / Dropbox 同步驗證。
- 若要驗證真實 cloud sync，仍需處理測試帳號、OAuth、雲端檔案狀態與資料備份風險；這不適合一開始交給 Robo Test 自動處理。
- 待 APK 實機驗證可用後，再評估是否新增 GitHub Actions step 執行 `gcloud firebase test android run --type robo`。

## 任務清單
- [x] 建立 `.github/workflows/android-build.yml` 檔案與觸發條件（Trigger）
- [x] 設定 Ubuntu 執行環境與 Java JDK 17
- [x] 設定 Gradle 快取並給予 `gradlew` 執行權限
- [x] 執行 `assembleUntiedDebug` 指令進行打包
- [x] 使用 `upload-artifact` 將 APK 產出物上傳到 GitHub 提供下載
- [x] 將變更推送至 GitHub，並在 Actions 頁面驗證編譯成功、產出 APK 檔
- [x] 配置個人固定簽章 Keystore（備份至 GitHub Secrets 並串接 `assembleUntiedRelease`）以支援後續升級免卸載與個人 GCP Google Drive OAuth（2026-12-04 透過 GitHub Actions Run `47144895193` 驗證產出 `untied/release/Financier.apk`，`keytool -printcert` 核對 SHA-1 指紋 `14:9F:D9:9B:A0:32:12:D6:F7:CB:1C:4D:F9:92:CD:44:84:63:03:45` 一致）
- [ ] 將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）手動備份至 KeePassXC
- [ ] 下載固定簽章版 `untied/release/Financier.apk` 安裝至獨立測試手機，驗證 App 啟動與 Dropbox 授權備份／還原流程
- [ ] 評估將驗證過的 APK 發布至個人 fork 的 GitHub Release（附非官方聲明、備份警告與 Google Drive 限制說明）並回覆 Issue #25
- [ ] （進階）評估串接 Firebase Test Lab，自動執行 Robo 測試以驗證 APK 穩定性

## 實作細節紀錄
- 2026-06-08：確認本任務不是單純 Android CI 練習，而是為了支援 cloud sync 修復的實機驗證與 unofficial test build 發布流程。
- Actions artifact 用於自己下載測試；若要提供給 Issue #25 使用者，應建立個人 fork 的 GitHub Release，並清楚標示風險。
- 2026-06-08：首次使用 `assembleDebug` 會先建置 `fdroidDebug`，但該 flavor 解析不到 `com.mtramin:rxfingerprint:2.2.1` 與 `com.mlsdev.rximagepicker:library:2.1.5`。因目前目標是產出可自用測試 cloud sync 的 APK，先改為只建置 `untiedDebug`，避免被非目標 flavor 阻塞。
- 2026-06-08：`assembleUntiedDebug` 仍解析不到上述兩個舊依賴。確認 Verve JFrog Maven repository 仍提供 `com.mtramin:rxfingerprint:2.2.1` 與 `com.mlsdev.rximagepicker:library:2.1.5`，因此新增 `https://verve.jfrog.io/artifactory/verve-gradle-release/` 作為 legacy dependency repository。
- 2026-06-08：新增 legacy repository 後，dependency 解析階段已通過，但 build 失敗於 `:app:checkUntiedDebugDuplicateClasses`。原因是 `com.google.common.util.concurrent.ListenableFuture` 同時存在於 `com.google.guava:guava:20.0` 與 `com.google.guava:listenablefuture:1.0`；因此全域排除 `com.google.guava:listenablefuture`，保留既有 Guava。
- 2026-06-08：duplicate class 修正後，build 進一步失敗於 `:app:kaptUntiedDebugKotlin`，原因是 `untied` flavor 沒有讀取 `Export`、`ImportExportAsyncTask` 與 Google Drive 相關來源。因 `untied` 目標是自用 cloud sync 測試 APK，因此讓 `untied` source set 讀取 `src/googleplay/java` 與 `src/googleplay/res`。
- 2026-06-08：source set 修正後，build 進一步失敗於 `:app:compileUntiedDebugKotlin`。問題集中在 AndroidX Preference API 的 non-null override 簽名與 Fragment nullable context/dialog 使用；已做 Kotlin 相容性修正。
- 2026-06-08：run `27146328437` 成功完成 `Build Debug APK` 與 `Upload Debug APK Artifact`，並確認 artifact `financier-debug-apks` 可下載。本地解壓後 APK 路徑為 `untied/debug/Financier.apk`。
- 2026-06-08：下一個未完成驗證是安裝 `untied/debug/Financier.apk` 到實機，先確認 App 可啟動，再測 Google Drive / Dropbox 同步；安裝前必須先備份 Financier 資料。
- 2026-06-08：確認 Firebase Test Lab 暫列進階待辦。短期不直接串接，避免把 OAuth/cloud sync 實測誤判為 Robo Test 能完全覆蓋；若導入，先以可安裝、可啟動、不 crash 的 smoke test 為目標。
- 2026-12-03：盤點 OAuth 與 APK 簽章機制差異：Dropbox OAuth2 PKCE 不綁定 APK 簽章 SHA-1，自編譯 APK 可直接使用（但須先完成 `Dropbox.java` 之 `DbxCredential` JSON 序列化補強）；Google Drive Android OAuth 則強制綁定 `com.handydev.financier` 與簽章 SHA-1，需配置個人固定 Keystore（備份於 KeePassXC 與 GitHub Secrets）並在個人 GCP 專案註冊 OAuth Client ID 方可自用；若要對 Issue #25（`#issuecomment-4647146594`）提供非官方 APK，亦建議使用固定簽章避免測試者日後更新需反覆卸載。

## 結案狀態
- 狀態：部分完成；Actions artifact 已可產出，尚待實機驗證與 Release 決策
- 完成日期：尚未完成
- 結案說明：GitHub Actions 已可建置並上傳 `untiedDebug` APK；下一步是安裝到實機驗證 Google Drive / Dropbox 同步修復。
