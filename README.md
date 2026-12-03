# Financier

Latest &nbsp; &nbsp; &nbsp; [![GitHub (pre-)release](https://img.shields.io/github/release/handydevcom/financier/all.svg?style=flat)](https://github.com/handydevcom/financier/releases) [![Github Releases](https://img.shields.io/github/downloads/handydevcom/financier/latest/total)](https://github.com/handydevcom/financier/releases)
Total &nbsp; &nbsp; &nbsp; &nbsp; [![Github Releases](https://img.shields.io/github/downloads/handydevcom/financier/total)](https://github.com/handydevcom/financier/releases)

## About

Financier is a fork of the great [Financisto](https://github.com/dsolonenko/financisto) app. Financisto is an open-source personal finance tracker for Android platform.

## Features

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

## License

See [License](license.txt)

---

## 🔐 需要備份的檔案（不進 git）

> 個人主線說明（完整開發導覽見 [`financier.md`](./financier.md)）：以下檔案含有簽章私鑰或敏感設定，需手動備份至 KeePassXC：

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
