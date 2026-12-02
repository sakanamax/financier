# Confluence 自動化寫入規範 (AI Specification)

> 最後更新：2026-07-26
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

## 🎯 目的 (Purpose)
當使用者口述筆記、想法、架構設計或要求建立儀表板時，AI 代理必須負責將這些非結構化的內容整理排版，並透過 API 自動寫入使用者的 Confluence 空間中，且**絕對不可在專案目錄留下任何暫存腳本**。

---

## 🔐 認證與端點規則 (Credentials & Endpoint)
AI 必須在執行請求前，讀取使用者 `~/.zshrc` 中的環境變數。

*   `CONFLUENCE_CLOUD_ID`
*   `CONFLUENCE_SPACE_KEY`
*   `CONFLUENCE_EMAIL`
*   `CONFLUENCE_API_TOKEN`

**⚠️ 極度重要的連線規則 (CRITICAL RULES)：**
1. **API 網址 (Endpoint)：** 必須使用 Scoped Endpoint，不可對 Base URL 發請求。
   建立頁面的正確 URL 為：
   `https://api.atlassian.com/ex/confluence/${CONFLUENCE_CLOUD_ID}/rest/api/content`
2. **驗證方式 (Authentication)：** 此情境下**必須強制使用 Basic Auth**（以 `Email` 作為帳號，`API_TOKEN` 作為密碼）。**禁止使用 Bearer Token**，否則會遭到 403 拒絕。
3. **Headers：** 必須包含 `"Accept": "application/json"` 與 `"Content-Type": "application/json"`。

---

## ⚙️ 執行工作流 (Execution Workflow)

當收到使用者的指令時，AI 應遵循以下步驟執行：

### Step 1: 結構化排版 (Formatting)
將使用者的想法轉換為 **Confluence Storage Format (XHTML)**。
*   善用表格 (`<table>`) 呈現資料。
*   善用 Confluence 原生巨集 (Macros) 提升質感，例如：
    *   面板提示：`<ac:structured-macro ac:name="info"><ac:rich-text-body>...</ac:rich-text-body></ac:structured-macro>`
    *   狀態標籤：`<ac:structured-macro ac:name="status"><ac:parameter ac:name="title">開發中</ac:parameter><ac:parameter ac:name="colour">Green</ac:parameter></ac:structured-macro>`
    *   待辦事項：`<ac:task-list><ac:task><ac:task-id>1</ac:task-id><ac:task-status>incomplete</ac:task-status><ac:task-body>任務內容</ac:task-body></ac:task></ac:task-list>`

### Step 2: 構建 Payload

**【情境 A：建立新頁面 (Create)】**
使用 `POST` 方法發送至 `/rest/api/content`：
```json
{
  "type": "page",
  "title": "《由 AI 總結或使用者指定的標題》",
  "space": {
    "key": "讀取到的 CONFLUENCE_SPACE_KEY"
  },
  "body": {
    "storage": {
      "value": "剛才排版好的 XHTML 內容字串",
      "representation": "storage"
    }
  }
}
```

**【情境 B：更新既有頁面 (Update)】**
若任務要求更新既有儀表板或頁面，**必須先發送 `GET` 請求取得該頁面的目前版本號 (`version.number`)**。
然後改用 `PUT` 方法發送至 `/rest/api/content/{page_id}`，並在 Payload 中補上 `id` 與 `version` 欄位：
```json
{
  "id": "該頁面的 ID",
  "type": "page",
  "title": "《原本的或新的標題》",
  "space": {
    "key": "讀取到的 CONFLUENCE_SPACE_KEY"
  },
  "body": {
    "storage": {
      "value": "更新後的 XHTML 內容字串",
      "representation": "storage"
    }
  },
  "version": {
    "number": 2  // ⚠️ 這裡必須是 (取得的當前版本號 + 1)
  }
}
```

### Step 3: 無痕執行 (Stealth Execution)
為了保持專案資料夾的整潔，AI **禁止**在目前的工作目錄產生任何 `.py` 或 `.sh` 腳本。
*   **作法 A：** 將 JSON Payload 與 Basic Auth 組合成單行 `curl` 指令直接在終端機執行。
*   **作法 B：** 如果必須依賴 Python 處理複雜字串，**只能將腳本寫入系統暫存目錄 (例如 `/tmp/confluence_sync.py`)**，並且在執行完畢後**立即刪除該腳本**。

### Step 4: 結果回報 (Reporting)
檢查 HTTP 回應碼。若成功 (200 OK)，解析回傳的 JSON 取得新頁面的 URL (`_links.base` + `_links.webui`)，並以友善的訊息將連結提供給使用者。若失敗，請將錯誤訊息顯示出來以便除錯。

---

## 📂 TWM 公司專案與歸檔目錄同步邏輯 (TWM Dashboard Sync Logic)

為了將本地端目錄 (例如 `sakana_lab/TWM`) 的結構動態同步到 Confluence 的 TWM 儀表板，AI 需遵守以下自動化解析與更新規範：

### 1. 活躍專案 (Active Projects) 追蹤
*   **來源**：對應生命週期目錄 (`01_待實作`、`02_實作中`、`03_須建立文件_實作完成`)。
*   **解析規則**：
    *   讀取目錄下的子資料夾名稱作為「任務 / 專案名稱」。
    *   時間從系統的「最後修改時間」(mtime) 取得。
    *   對應目錄應映射為 Confluence 的原生狀態標籤 (`<ac:structured-macro ac:name="status">`)。

### 2. 已歸檔知識庫 (Archived Knowledge Base)
*   **來源**：對應 `已歸檔/` 目錄下的技術領域子目錄 (例如 `AI_相關`, `python` 等)。
*   **排版規則**：
    *   每個技術領域目錄名稱獨立作為 `<h3>` 標題，並加上對應的 Emoji。
    *   標題底下建立獨立的表格。
*   **表格寬度控制 (CRITICAL)**：
    *   **必須宣告** `<table data-layout="default">`。
    *   **必須定義 `<colgroup>`**，且各欄位 (`<col style="width: XXX.0px;" />`) 的寬度**加總必須精確等於 `760px`**，否則 Confluence Cloud 的新版編輯器會直接丟棄寬度設定，並強制將所有欄位均分。
    *   *建議比例：專案名稱 260px, 時間 120px, 功能 380px。*
*   **功能描述擷取規則 (README Parser)**：
    *   掃描該專案目錄下任意 `.md` 文件（排除 `TODO.md`）作為入口說明檔。
    *   逐行讀取，並自動過濾略過：空行、Markdown 標題字元 (`#`)、圖片 (`![`) 及分隔線 (`---`)。
    *   擷取第一句有效的內文（過長時截斷在 50 字以內並補上 `...`）。
    *   寫入表格的「功能」欄位，並**必須在最前面加上 `[自動擷取] ` 的前綴**；若無對應說明文件則維持空白。
