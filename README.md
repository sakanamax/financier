# Financier

Latest &nbsp; &nbsp; &nbsp; [![GitHub (pre-)release](https://img.shields.io/github/release/handydevcom/financier/all.svg?style=flat)](https://github.com/handydevcom/financier/releases) [![Github Releases](https://img.shields.io/github/downloads/handydevcom/financier/latest/total)](https://github.com/handydevcom/financier/releases)
Total &nbsp; &nbsp; &nbsp; &nbsp; [![Github Releases](https://img.shields.io/github/downloads/handydevcom/financier/total)](https://github.com/handydevcom/financier/releases)

## About

Financier is a fork of the great [Financisto](https://github.com/dsolonenko/financisto) app. Financisto is an open-source personal finance tracker for Android platform.

### Features

- Multiple accounts, multiple currencies
- Home currency and exchange rates
- Transfers with downloadable rates
- Scheduled & recurring transactions
- Split transactions
- Hierarchical categories with custom attributes
- Recurring budgets
- Projects and payees
- Filtering and reporting
- Cloud backup (Dropbox, Google Drive)
- Automatic daily backups
- QIF/CSV import/export

### License

See [License](license.txt)

---

## 🎯 開發與學習導覽：雙軌開發策略 (Dual-Track Development)

本倉庫為上游 [`handydevcom/financier`](https://github.com/handydevcom/financier) 的個人學習與維護 Fork。為兼顧「深入學習改造」與「向上游開源專案回饋貢獻」，本專案採用雙軌分支管理策略：

### 1. 個人學習主線（`master` 分支）
作為個人學習、日常實測與自動化驗證的主線，不受上游分支結構約束，包含：
- **程式碼與文件中文化**：將關鍵邏輯與技術文件整理為正體中文，便於長期複習與維護。
- **現代化測試與 CI/CD 基礎建設**：導入 Robolectric / JUnit 全量單元測試、靜態回歸 QA 腳本（`scripts/qa/`）與 GitHub Actions 自動打包簽章流程。
- **技術文件與營運手冊**：建立維護規範（`specs/`）與部署驗證手冊（`docs/deployment/`）。

> ⚠️ **注意**：個人 `master` 分支絕不直接向上游發送 Pull Request。

### 2. 開源貢獻分支（Upstream PR Branches）
當修復可回饋至官方倉庫的 Bug 或通用改善時，遵循兩階段驗證與純淨分流流程：
1. 先於個人開發分支或 `master` 完成修復、補齊單元測試並通過 GitHub Actions 全套測試驗證。
2. 抓取官方最新狀態（`git fetch upstream master`），透過獨立 `git worktree` 從乾淨的 `upstream/master` 切出修復分支（如 `fix-issue-7`）。
3. 在該分支內**嚴格遵守上游開發慣例**（100% 純英文註解與 Commit Message，不混入個人 CI、QA 腳本或規範目錄）。
4. 僅將該乾淨分支發送 Pull Request 回官方 `handydevcom/financier`。

### 3. 實際使用者驗證流程（Unofficial Test Builds）
本專案除學習 Android 開發外，亦支援日常記帳與雲端同步（Google Drive / Dropbox）實測：
1. 修復同步或介面問題後，由 GitHub Actions 執行全量單元測試並自動產出 APK（含固定簽章版 `untied/release/Financier.apk`）。
2. 下載 APK 於獨立測試裝置驗證實際行為。
3. 若修復效果穩定，可視需求於個人 Fork 建立 GitHub Release 提供非官方測試版 APK（須明確標註非官方版本、提醒先備份資料並說明簽章差異）。
4. 驗證穩定後整理最小純英文分支送 PR 回 upstream。

---

## 🛠 常見開發指令與工作流 (Workflow)

**同步官方最新進度至個人學習主線：**
為保持提交歷史線性乾淨，使用 Rebase 同步上游更新：
```bash
git checkout master
git pull --rebase upstream master
```
*(若歷史分歧，同步後可使用 `git push --force-with-lease origin master` 更新個人 Fork)*

**執行本機靜態回歸 QA 檢查：**
```bash
for s in scripts/qa/*.sh; do sh "$s"; done
```

---

## 📂 目錄架構概觀 (Architecture & Directory Structure)

- `README.md` — 專案主入口、雙軌開發策略與敏感檔案備份清單。
- `TODO.md` — 唯一待辦入口（僅列未完成項目）。
- `specs/` — 專案開發、測試、QA、TODO、Git Commit 與資安規範（含 `.upstream-sync.json` 同步指紋）。
- `docs/deployment/` — 建置部署手冊（`runbook.md`）與驗證紀錄（`validation_log.md`）。
- `docs/github-actions-setup.md` — GitHub Actions APK 打包、固定簽章與 Firebase Test Lab 評估文件。
- `docs/cloud-sync-testing.md` — 雲端同步（Google Drive / Dropbox）單元測試架構說明。
- `docs/upstream-issues-backlog.md` — 回饋官方開源倉庫各 Issue 之根因分析與 PR 結案紀錄。
- `scripts/qa/` — 可重複執行的 POSIX Shell 靜態回歸 QA 腳本。
- `app/src/` — Android App 原始碼與單元測試主目錄。

---

## 📝 待辦事項清單 (Roadmap)

> 本專案所有待辦事項與進度追蹤統一由 [`TODO.md`](./TODO.md) 管理。

---

## 🔐 需要備份的檔案（不進 git）

> 以下檔案含有簽章私鑰或敏感設定，已由 `.gitignore` 排除，需手動備份至 KeePassXC：

| 檔案 | 內容 | KeePassXC 備份方式 |
|------|------|-------------------|
| `Keys/Signing.keystore` | 個人固定簽章金鑰庫（PKCS#12，別名 `financier-personal`） | 附件（Entry → 進階 → 附件上傳完整檔案；建議標題：`financier/Keys/Signing.keystore`） |
| `Keys/financier.properties` | `storeFile`、`keyAlias`、`storePassword`、`keyPassword` | 備註欄（直接貼完整文字）；`storePassword` / `keyPassword` 額外設為自訂保護欄位（建議標題：`financier/Keys/financier.properties`） |

**附註（已在 `.gitignore` 排除、目前尚未建立，未來建立後需補備份之檔案）：**
- `fastlane/.env.default` / `fastlane/fastlane_key.json`：Fastlane 環境設定與 Google Play 服務帳號金鑰（建立後分別以「備註欄」與「附件」備份；建議標題：`financier/fastlane/<檔名>`）。
- `_prepare_dropbox_keys.sh` / `.env`：本機金鑰注入腳本或環境變數（建立後以「備註欄」備份；建議標題：`financier/<檔名>`）。

> 💡 **KeePassXC 三種存放方式說明**：
>
> | 存放方式 | 適用情境 | 操作位置 |
> |---------|---------|---------|
> | **備註欄**（貼文字） | `.env`、`*.properties` 等純文字檔，換裝置時整份複製還原 | Entry → 備註 |
> | **自訂保護欄位** | 常需單獨複製的值，如 API token、Keystore 密碼 | Entry → 進階 → 自訂欄位（勾選「保護此欄位」） |
> | **附件**（上傳檔案） | 需要完整還原的二進位檔，如 `.keystore`、JSON 金鑰 | Entry → 進階 → 附件 |
>
> 建議操作流程：
> 1. 為每個敏感檔建立一個 Entry，標題即為 `financier/<相對路徑>`。
> 2. 將完整純文字內容貼入「備註欄」（二進位檔改傳「附件」），作為換裝置時的完整還原來源。
> 3. 將常需單獨複製的密鑰額外設定在「自訂保護欄位」。
> 4. 換裝置時，從備註欄或附件還原至本機對應路徑即可。
