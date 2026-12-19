# 上游開源貢獻待辦背景 (Upstream Issues Backlog)

本文件記錄計畫回饋至官方倉庫 `handydevcom/financier` 的問題背景、分支原則與驗證子項。

## 開發與分支原則

依 [`README.md`](../README.md) 的雙軌開發策略，由於 `upstream/master` 尚未導入 GitHub Actions 與升版後的 Robolectric 4.11.1（直接在 `upstream/master` 執行測試會在 JDK 17 崩潰），處理以下項目時採兩階段驗證與回饋流程：
1. **第一階段（個人分支完整測試驗證）**：先從個人 `master` 切出 `feature/*` 開發分支完成修復與單元測試，推上個人 GitHub Actions 確保全套單元測試（273+ 項）綠燈後合併回個人 `master`。
2. **第二階段（上游純淨英文 PR）**：同步 `upstream/master` 最新乾淨節點並切出獨立修復分支（避免混入個人 `master` 的中文註解、`.agents/` 門禁或個人 CI），維持全英文註解與英文 commit message，將最小變更送 PR 回 `handydevcom/financier`。

---

## Issue #7：Google Drive 每次備份皆建立新資料夾

### 背景與根因盤點
使用者於 [handydevcom/financier#7](https://github.com/handydevcom/financier/issues/7) 回報執行 Google Drive 雲端備份時，系統未正確重用既有備份資料夾，導致每次備份都在雲端硬碟產生重複的同名資料夾。

經程式碼檢視（`app/src/googleplay/java/com/handydev/financier/googledrive/DriveExtensions.kt`），確認共有三處缺陷：
1. `fetchOrCreateAppFolder()` 第 45 行寫為 `for (folder in folderList)`，誤對繼承自 `GenericJson` (`AbstractMap`) 的 `FileList` 進行迭代而非 `folderList.files`，導致元素實際型別為 `Map.Entry`、`(folder as? File)` 永遠為 `null`，進而每次都判定資料夾不存在並呼叫 `files().create()`。
2. 同函式第 63 行在命中既有資料夾時回傳 `folderList.getFirst().id`（即 `files[0].id`），若雲端存在多個資料夾且目標不在第 0 筆時會取錯資料夾 ID，應直接回傳實際比對命中的資料夾 `id`。
3. `getAppFolder()` 查詢條件 `mimeType = 'application/vnd.google-apps.folder'` 未加上 `and trashed = false`，若使用者曾將舊備份資料夾丟入垃圾桶，會誤將垃圾桶內的資料夾當作有效目標。

### 任務清單
- [x] 建立開發分支修正 `DriveExtensions` 資料夾查詢與重用邏輯，補齊單元測試並通過雲端 CI 驗證（2026-12-03 於 `feature/fix-issue-7` 通過 GitHub Actions Run `47137720882`，全套 277 項單元測試 100% 通過）
- [x] 合併回個人 `master`，並從 `upstream/master` 切出純英文分支 `fix-issue-7` 提交 PR 回 upstream（2026-12-03 已快轉合併回個人 `master`，並自 `upstream/master` 送出純英文 PR [#35](https://github.com/handydevcom/financier/pull/35) 結案）

---

## Issue #25 補強：Dropbox 憑證 `DbxCredential` JSON 序列化修正

### 背景與根因盤點
於 [handydevcom/financier#25](https://github.com/handydevcom/financier/issues/25#issuecomment-4647146594) 中，原回報者 `Fernando-Roberto` 因官方合併 PR #34 後未發布新版 Release，留言詢問是否能提供 `.apk` 安裝檔。

在準備實機驗證與提供測試 APK 前，重新檢視 `app/src/main/java/com/handydev/financier/export/dropbox/Dropbox.java` 發現一項潛在風險：
- 現有 `buildCredentialFromToken(String token)` 以 `token.length() < 50` 區分 PKCE Refresh Token 與舊版長效 Access Token。
- 然而 Dropbox 官方規範指出 `refresh_token` 為不固定長度的不透明字串（實務上常為 64 字元以上）；一旦 `refresh_token` 長度 ≥ 50，將誤判進入舊版分支（將 `refresh_token` 誤填為 `accessToken` 且 `refreshToken` 為 `null`），導致呼叫 API 時拋出 `InvalidAccessTokenException`。
- **正統修復方案**：改用 Dropbox SDK 內建之 `DbxCredential.Writer.writeToString(credential)` 將完整憑證（含 `access_token`、`expires_at`、`refresh_token`、`app_key`）序列化為 JSON 字串存入 `SharedPreferences`；讀取時若為 JSON（以 `{` 開頭並由 `DbxCredential.Reader.readFully()` 解析）則完整還原支援自動換票之 `DbxCredential`，僅在非 JSON 字串時才 fallback 為舊版長效 Access Token，徹底消除長度猜測。

### 任務清單
- [x] 改用 `DbxCredential.Writer` / `Reader` 儲存與還原憑證（保留舊版長效 Token 相容），更新單元測試與 QA 腳本並通過 CI（2026-12-03 於 `feature/fix-dropbox-credential` 通過 GitHub Actions Run `47140933086`，全套 278 項單元測試一次通過）
- [x] 合併回個人 `master`，並從 `upstream/master` 切出純英文分支 `fix-dropbox-credential` 提交 PR 回 upstream（2026-12-03 已快轉合併回個人 `master`，並自 `upstream/master` 送出純英文 PR [#36](https://github.com/handydevcom/financier/pull/36) 結案）

---

## Issue #33：匯出 CSV 產出空白檔案 (Empty CSV export)

### 背景與根因盤點
使用者於 [handydevcom/financier#33](https://github.com/handydevcom/financier/issues/33) 回報執行 CSV 匯出時，無論先刪除舊檔或重新設定日期區間，產出的 `.csv` 檔案皆為空白。

經追蹤 `Export.java`、`ImportExportAsyncTask.java`、`CsvExport.java`、`DatabaseAdapter.kt` 與 `CategoryTree.kt`，確認完整故障鏈如下：
1. 上游於 `1bc1ea5` 將 `DatabaseAdapter` 與 `CategoryTree` 轉寫為 Kotlin 時，`DatabaseAdapter.allCategoriesMap` 僅回傳 `allCategoriesTree.asMap()`，漏掉系統內建的 `NO_CATEGORY`（`id = 0`，所有轉帳與未指定分類交易預設值）與 `SPLIT_CATEGORY`（`id = -1`，拆帳主交易）；同時 `CategoryTree.createFromCache` 直接改寫全域快取節點且將孫分類誤掛於根分類下，破壞父分類路徑。
2. 當使用者匯出範圍內包含任何一筆「未分類交易」、「轉帳」或「拆帳」時，`CsvExport.getCategoryById(id)` 內 `categoriesMap.get(id)` 回傳 `null`，下一行 `if (category.id == 0)` 立即拋出 `NullPointerException`（發生在 `Export.export()` 已建立空檔案、但 64KB `BufferedWriter` 尚未寫入完整內容之時）。
3. `ImportExportAsyncTask.onPostExecute()` 第 123 行寫有 `if (result instanceof Exception) return;`，對非 `ImportExportException` 的一般例外靜默吞掉而不顯示錯誤對話框，導致使用者端只看到進度視窗關閉並留下一份空白 `.csv` 檔案。

### 任務清單
- [x] 補齊未分類交易 CSV 匯出單元測試與靜態回歸 QA 腳本，並通過雲端 CI 全套測試驗證（2026-12-14 通過 GitHub Actions Run `49306101890`，全套 279 項單元測試 100% 通過）
- [x] 從 `upstream/master` 切出純英文分支 `fix-issue-33` 提交最小修復 PR 回 upstream（2026-12-14 自 `upstream/master` 送出純英文 PR [#37](https://github.com/handydevcom/financier/pull/37) 結案）

---

## Issue #29：UI 文字顏色不易閱讀 (Toast texts unreadable)

### 背景與根因盤點
使用者於 [handydevcom/financier#29](https://github.com/handydevcom/financier/issues/29) 回報「`Toast texts unreadable. Some texts with white font on light background are totally unreadable. I believe the thaming of the app must be reviewed.`」。

經全面稽核主題與淺色背景 Layout，確認共有四處「深色主題預設白字落入淺色底圖」的病灶：
1. **系統 Toast 白字淺底**：全域 `AppTheme` 繼承深色 `Theme.AppCompat.NoActionBar`（`textColorPrimary` 為白色）。在 Android 9+（API 28+）日間淺色模式下，系統 Toast 底圖為淺灰白色，直接傳入深色主題 `Activity` Context 呼叫 `Toast.makeText` 會導致 Toast 文字套用純白色。
2. **淺米白篩選對話框（`BlotterFilterActivity` / `ReportFilterActivity`，底色 `#ffe7d5`）**：`ActivityLayout.addFilterNode(..., darkUI = true)` 僅將標題 `R.id.label` 設為深棕色 `@color/main_text_color`（`#7e442e`），遺漏值欄位 `R.id.data`（如 `"No filter"`）與 `R.id.autocomplete_filter` 輸入框。
3. **計算機頂部算式列（`calculator.xml`，底色 `#fff6f1`）**：顯示數字 `R.id.result` 設有黑字 `#000000`，但上方運算子 `R.id.op` 漏設 `android:textColor` 而繼承純白字體。
4. **預算週期子面板（`recur_every_x_day.xml`、`recur_exactly_n_times.xml`、`recur_semi_monthly.xml`、`recur_weekly.xml`，外層 `recur.xml` 底色 `#ffe7d5`）**：子 Layout 內的 `TextView`、`EditText` 與星期 `CheckBox` 皆漏設 `@color/main_text_color`。

### 任務清單
- [x] 修正日間模式 Toast 白字淺底與淺米白對話框（Filter / Calculator / Recur）漏改深色字問題，補齊對比度單元測試與 QA 並通過 CI（2026-12-14 通過 GitHub Actions Run `49314933454`，全套 283 項單元測試含 Robolectric WCAG AA 對比度測試 100% 通過）
- [x] 從 `upstream/master` 切出純英文分支 `fix-issue-29` 提交 PR 回 upstream（2026-12-14 自 `upstream/master` 建立 commit `121dd87` 並送出純英文 PR [#38](https://github.com/handydevcom/financier/pull/38) 結案）

---

## Issue #19：編輯含未指派清單屬性之交易時閃退 (App crashes when trying to edit a transaction with an unassigned category list-attribute)

### 背景與根因盤點
使用者於 [handydevcom/financier#19](https://github.com/handydevcom/financier/issues/19) 回報：建立帶有清單屬性（List attribute）的新分類後，新增一筆交易並指派該分類但「不設定該清單屬性」直接儲存，接著點擊該筆交易進入編輯畫面時 App 立即崩潰閃退。

經追蹤 `AttributeView.java`、`CategorySelector.kt`、`AbstractTransactionActivity.java`、`SplitTransactionActivity.java` 與 `DatabaseAdapter.kt`，確認完整故障鏈如下：
1. **未指派清單屬性產出 `null` 並寫入 SQLite `NULL`**：`AttributeView.java` 中 `ListAttributeView.selectedIndex` 預設為 `-1`，若未選取任何選項且無匹配預設值，`value()` 回傳 `null`（其餘 `TextAttributeView`、`NumberAttributeView`、`CheckBoxAttributeView` 皆回傳非空字串）。`CategorySelector.attributes` 未過濾 `ta.value == null` 即一併送入 `DatabaseAdapter.insertAttributes`，在 `transaction_attribute` 資料表寫入 `value IS NULL` 之紀錄。
2. **Kotlin 轉寫引發非空 `Map<Long, String>` 寫入崩潰（主閃退點）**：上游於 `2a26732` 將 `DatabaseAdapter` 由 Java 轉寫為 Kotlin 時，`getAllAttributesForTransaction(transactionId)` 宣告回傳 `Map<Long, String>`（非空 Value 型別），內部執行 `val value = c.getString(TransactionAttributeColumns.Indicies.VALUE)` 後直接指派 `attributes[attributeId] = value`。當讀取到 SQLite `NULL` 時 `c.getString()` 回傳 `null`，觸發 Kotlin 非空斷言拋出 `NullPointerException`（`getSystemAttributesForTransaction` 亦有相同隱患）。
3. **拆帳子交易 `Map<Long, String>` 潛在空值風險**：Java 端 `SplitTransactionActivity.getAttributes()` 會將 `(ta.attributeId, ta.value)` 放入 `HashMap<Long, String>`，若帶入 `null` 值交由 Kotlin `DatabaseAdapter.insertAttributes(transactionId, categoryAttributes)` 以 `for ((key, value) in categoryAttributes)` 解構，同樣存在非空型別契約衝突與寫入 `NULL` 列問題。

### 任務清單
- [x] 於 `feature/fix-issue-19` 實作 `DatabaseAdapter.kt` 讀寫雙向空值防呆與 `CategorySelector.kt` 未指派屬性過濾，補齊 AAA Robolectric 單元測試與靜態回歸 QA 腳本並通過雲端 GitHub Actions 全套測試驗證（2026-12-19 由 Remote Agent 完成實作並通過 GitHub Actions Run `50478170007`，全套 287 項單元測試 100% 通過）
- [x] 待檢視確認後合併回個人 `master`，並視指示自 `upstream/master` 切出純英文分支提交 PR 回 upstream（2026-12-19 已快轉合併回個人 `master`，並自 `upstream/master` 建立純英文分支 `fix-issue-19` commit `62fa0a2` 送出 PR [#39](https://github.com/handydevcom/financier/pull/39) 結案）
