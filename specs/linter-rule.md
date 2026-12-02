# 跨專案通案防呆與實機巡檢規則庫 (General Lint & Inspection Rules)

> 最後更新：2026-11-16
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

適用情境：收錄**「跨專案可重用（通案可實施）、但依專案型態與開發環境而異（非 100% 專案皆會觸發）」**之踩雷防線、前端框架防呆與瀏覽器實機巡檢規則。

### 為什麼獨立成冊（比例原則與解耦設計）？

1. **符合比例原則，不污染核心 `qa-spec.md` 與 Hook**：
   並非所有專案都有 Web UI、Leaflet 地圖、PWA 標籤或雲端網址，且不同開發環境（例如 macOS 本機開發 vs. 公司 WSL 跨 Windows Host 開發）工具鏈條件完全不同。若將此類規則硬塞入全專案強制綁定的 `qa-spec.md` 或 Stop Hook，會造成非相關專案的檢查成本過高，甚至在隔離環境引發 AI 重試無窮迴圈（Loop）。
2. **把踩過的通案雷沉澱為可按需引用的指南**：
   將實際踩過、且未來在其他同類專案也會遇到的通案陷阱記錄於此，並附上詳細背景與環境應對方案，供開發者或 AI 透過 `@[specs/linter-rule.md]` 按需載入檢視。

---

## 規則一：Web 前端與線上部署之 Chrome DevTools 實機巡檢規範（含 WSL 跨機 Handoff 模式）

### 問題來源

2026-11-15 於 Web 專案完成功能改版並部署至 Google Cloud Run 後，初期僅以 `curl -s <URL>/api/health` 回傳 `200 OK` 及後端 `TestClient` 腳本通過即宣稱健康檢查完成。
後續改用 `chrome-devtools` MCP 實際開啟線上網址檢查時，才抓出單靠 `curl` 絕對抓不到的三個真實瀏覽器問題：
1. **Console Runtime Error**：首頁載入時因非同步地圖縮放動畫觸發 `Uncaught TypeError: Cannot read properties of undefined (reading '_leaflet_pos')`。
2. **Console Deprecation Warning**：缺少標準 `<meta name="mobile-web-app-capable" content="yes">` 標籤。
3. **實際渲染文字瑕疵**：DOM 快照中發現動態載入的文案混入簡體字「与」。

### 適用條件

當專案包含 **Web 前端介面（HTML / CSS / JS / React / Vue 等）**，且本次變更涉及前端互動邏輯修改或完成本機／雲端（如 Cloud Run）Web 服務部署時適用。純後端 API、CLI 工具或資料管線專案不適用。

### 檢查項目（必驗三要素）

凡執行瀏覽器實機巡檢，必須確認以下三項指標：
1. **Console 零錯誤（0 Console Error）**：透過 `list_console_messages` 檢查瀏覽器 Console，不得有未捕獲之 JavaScript Runtime Error（`Uncaught TypeError`、`ReferenceError` 等）或可修復之 Deprecation Warning。
2. **DOM 結構與文案快照（Accessibility / DOM Snapshot）**：透過 `take_snapshot` 確認關鍵篩選器、按鈕與動態資料已正確渲染，無空白破版或簡體字殘留。
3. **關鍵互動點擊驗證**：針對本次新增或修改之篩選器／按鈕實際觸發 `click`，確認非同步資料更新（`fetch` 完成後）畫面數量與狀態符合預期。

### 執行模式分流（防範 WSL 隔離環境產生 Loop）

由於不同開發環境對 GUI 瀏覽器與 DNS 解析之支援度不同，AI 必須先判斷目前所處環境，採行對應模式，**嚴禁在無法開啟瀏覽器的環境中盲目重試**：

#### 模式 A｜原生直連環境（macOS / Windows Native / 具備可用 `chrome-devtools` MCP）
- **環境特徵**：AI 工具清單中具備 `chrome-devtools` MCP，且執行環境可直接開啟 Chrome 並解析目標網址。
- **執行動作**：
  1. 直接呼叫 `navigate_page`（必要時加上 `ignoreCache: true` 強制無快取重整）開啟本機或線上目標網址。
  2. 呼叫 `list_console_messages` 確認 **0 Error / 0 Warning**。
  3. 呼叫 `take_snapshot` 與 `click` 驗證本次修改之 UI 元件與互動結果。

#### 模式 B｜WSL / 容器隔離環境（透過 Windows Host 共享 Markdown 進行 Handoff 交接）
- **環境特徵**：在公司或內網使用 **WSL (Windows Subsystem for Linux)** 開發時，因 WSL 內部缺乏 GUI 瀏覽器環境或受限於內網 DNS / Proxy 解析差異，WSL 內的 AI **無法直接啟動或連線 `chrome-devtools` MCP**，需交由 **Windows Host 端的 AI（如 Windows 端 Codex）** 執行瀏覽器檢查。
- **防 Loop 鐵則**：
  - 當 AI 位於 WSL 環境（例如環境變數含 `WSL_DISTRO_NAME`、`/proc/version` 含 `microsoft`，或已知專案採 WSL + Windows Host 雙端協作）時，**禁止在 WSL 內強行呼叫或反覆重試 `chrome-devtools` / Headless Browser**，避免陷入連線失敗重試迴圈。
- **標準 Handoff 交接動作**：
  1. **WSL 端 AI**：先完成所有可在 WSL 內執行的靜態 Linter、Unit Test 與 CLI API 測試。
  2. **WSL 端 AI 寫入共享交接檔（Handoff Markdown）**：在與 Windows Host 共享之交接 Markdown 檔案中，清楚列出本次待由 Windows Host `chrome-devtools` 驗證之清單：
     - **目標網址（Target URL）**：需確認在 Windows Host 可解析與連線之 URL（注意 `localhost` port forwarding 或內網 FQDN）。
     - **互動測試步驟**：明確指定要點擊的按鈕、下拉選單或輸入流程。
     - **驗收檢查點**：要求 Windows Host Codex 執行 `list_console_messages`（確認 0 Error）、`take_snapshot` 並將結果回填至該共享 Markdown 檔案。
  3. **Windows Host 端 Codex**：讀取共享 Handoff Markdown，呼叫 Windows 端的 `chrome-devtools` MCP 完成實機巡檢，並將結果與 Console 日誌寫回共享 Markdown 完成交接閉環。

---

## 規則二：正體中文專案之簡體字混入靜態攔截規則

### 問題來源

2026-11-15 AI 在批量編寫多日路線說明與註解時，於正體中文句子中偶發混入字形相近的簡體字（最典型為將「與」寫成「与」），肉眼閱讀程式碼時極難察覺，直到渲染至前端畫面才暴露。

### 適用條件

所有要求使用正體中文（`zh-Hant` / `zh-TW`）作為 UI 介面、文件與註解語言之專案。

### 檢查規則與指令

在提交程式碼或文件前，可使用 `grep` / `rg` 快速掃描受版本控制之檔案，攔截 AI 最常誤用之高頻簡體字黑名單：

```bash
# 快速掃描程式碼與文件是否混入 AI 常見誤用簡體字（如：与、台3线、连假、纪录）
grep -rnE "(与|路线|连假|纪录|车辆|导航|设置|默认|缓存|异步|调用)" app/ routes/ docs/ specs/
```

- **正確寫法**：「與」、「路線」、「連假」、「紀錄」、「車輛」、「導航」。
- **錯誤寫法**：「与」、「路线」、「连假」、「纪录」、「车辆」、「导航」。

---

## 規則三：Leaflet 互動地圖縮放動畫非同步崩潰防呆（`_leaflet_pos` 防護）

### 問題來源

2026-11-15 在使用 Leaflet.js (`L.map`) 的單頁應用（SPA / 多階段分頁切換 UI）中，當頁面初始化同時載入預設路線預覽地圖（執行 `map.fitBounds()`）並因偵測到進行中任務而立即切換分頁（使原地圖容器變為 `display: none` 或重新呼叫 `map.remove()` 重建地圖）時，Leaflet 預設開啟的 CSS 縮放過渡動畫（`_onZoomTransitionEnd`）會在非同步回呼中嘗試讀取已被卸載之 `_mapPane._leaflet_pos`，導致瀏覽器拋出：
`Uncaught TypeError: Cannot read properties of undefined (reading '_leaflet_pos')`

### 適用條件

任何在前端使用 **Leaflet.js**，且地圖容器可能位於「可切換顯示/隱藏之 Tab 分頁（`display: none`）」、「Modal 彈窗」或「會隨篩選/非同步 API（如 OSRM）動態銷毀重建（`map.remove()`）」之 Web 專案。

### 檢查規則與標準寫法

1. **初始化地圖時關閉縮放動畫**：
   ```javascript
   // ✅ 正確：於動態分頁或可重建容器中關閉 zoomAnimation 與 fadeAnimation
   const map = window.L.map(mapEl, { zoomAnimation: false, fadeAnimation: false })
     .setView([lat, lng], 12, { animate: false });
   ```
2. **呼叫 `fitBounds` / `setView` / `invalidateSize` 時顯式傳入 `animate: false`**：
   ```javascript
   // ❌ 危險：預設 animate: true，若轉場期間容器隱藏或 map.remove() 會拋出 _leaflet_pos TypeError
   map.fitBounds(routeLayer.getBounds(), { padding: [32, 32] });

   // ✅ 正確：顯式指定 animate: false，且於非同步 fetch 回呼中確認 map._mapPane 仍存在
   if (currentMapRef === map && map._mapPane) {
     map.fitBounds(routeLayer.getBounds(), { padding: [32, 32], animate: false });
   }
   ```
3. **靜態快速檢查指令**：
   ```bash
   # 檢查前端 JS 中是否有未加 animate: false 的 fitBounds 呼叫
   grep -n "fitBounds(" app/static/app.js | grep -v "animate: false"
   ```

---

## 規則四：PWA 網頁應用程式 Meta 標籤成對與表單無障礙屬性規則

### 問題來源

2026-11-15 透過 `chrome-devtools` MCP 檢查線上頁面時，瀏覽器 Console 與 Issues 面板回報：
1. `<meta name="apple-mobile-web-app-capable" content="yes"> is deprecated. Please include <meta name="mobile-web-app-capable" content="yes">`。
2. 表單 `<input>` / `<select>` 元素缺少 `id`/`name` 或未關聯 `<label>`，產生無障礙與自動填入警告。

### 適用條件

所有支援手機「加入主畫面（PWA / Web App）」或包含表單輸入元件之 HTML 前端頁面。

### 檢查規則與標準寫法

1. **PWA 全螢幕 Meta 標籤必須成對宣告**：
   凡於 HTML `<head>` 宣告 `apple-mobile-web-app-capable` 時，必須同時並列標準 `mobile-web-app-capable`：
   ```html
   <!-- ✅ 正確：雙標籤並列，兼顧 iOS Safari 與現代 Chrome 標準 -->
   <meta name="mobile-web-app-capable" content="yes" />
   <meta name="apple-mobile-web-app-capable" content="yes" />
   ```
2. **表單欄位屬性完整性**：
   所有 `<input>`、`<select>`、`<textarea>` 應具備明確之 `id` 或 `name`，並搭配 `<label for="...">`、父層 `<label>` 包覆或 `aria-label` 說明，確保瀏覽器 DevTools Issues 面板零表單警告。
