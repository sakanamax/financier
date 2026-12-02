# Proxy Bypass / 內網連線規範

> 最後更新：2026-07-26
>
> 維護要求：新增、刪除或修改本文件的實質內容時，必須同步更新上方「最後更新」日期（格式：`YYYY-MM-DD`）。僅複製或搬移檔案而未改變內容時，不得更新日期。

適用情境：公司內網、VPN、WSL、Docker container、CLI 工具與應用程式 runtime
需要共同處理 proxy / bypass proxy / 內網 TLS 攔截的內部專案。

本規範為**跨專案共用**。各專案引用時，只記錄「本專案實際 bypass 的 host、
使用的 CA、實測結果」，不複製整份規則。

---

## 核心原則

1. **Windows 瀏覽器 / 系統 proxy bypass 設定，只能當參考來源，不能直接等同於
   WSL、Linux、container 或應用程式的 `NO_PROXY`。**
   wildcard、短 hostname、IP range 的支援度，各工具不一致。

2. **「內網站台連不上」其實有兩個獨立問題，修法完全不同——先分清楚再動手：**
   - **問題一｜Proxy 路由**：內網流量被丟去 proxy，proxy 連不到內網 → 要 *bypass*。
   - **問題二｜Proxy SSL 攔截**：proxy 用公司 CA 重簽 TLS，工具不信任該 CA → 要 *信任公司 CA*。

3. **永遠逐工具驗證。** 一個工具能連，不代表另一個能；`*.domain` 在某工具有效，
   在另一個無效。改完一定用該工具實測（見「驗證方式」）。

4. **安全優先：SSL 攔截要用「信任公司 CA」解決，不是關閉憑證驗證。**
   `--disable_ssl_validation`、`verify=False`、`-k`、`NODE_TLS_REJECT_UNAUTHORIZED=0`、
   `http.sslVerify=false` 都等於接受中間人攻擊，**只能當臨時最後手段**。

---

## 先分類：症狀 → 診斷 → 修法

| 典型錯誤訊息 | 是哪個問題 | 修法方向 |
|---|---|---|
| `CONNECT tunnel failed, response 504` | 問題一：路由 | 讓該 host 不走 proxy（`NO_PROXY` 或工具層 bypass） |
| 連線 timeout、卡住、`Failed to connect to proxy` | 問題一：路由 | 同上；並確認 proxy 位址/DNS 可解析 |
| `x509: certificate signed by unknown authority` | 問題二：SSL 攔截 | 指定公司 CA（見「問題二」） |
| `SSL: CERTIFICATE_VERIFY_FAILED`、`unable to get local issuer certificate` | 問題二：SSL 攔截 | 同上 |
| Windows 瀏覽器可連、但 WSL / container / CLI 不可連 | 多半是問題一（bypass 未帶進來） | 確認該環境的 `NO_PROXY` / 工具設定 |

快速判別：先用 `--noproxy` 直連測試（見「驗證方式」）。
- 直連**成功** → 原本是被 proxy 擋（問題一）。
- 直連仍報 `x509 / certificate` → 是 TLS 信任（問題二）。

---

## 問題一：Proxy 路由 bypass（NO_PROXY）

### NO_PROXY 建議格式

優先使用 **domain suffix**、明確 hostname、明確 IP：

```text
NO_PROXY=localhost,127.0.0.1,.example.com,intranet.example.com
no_proxy=localhost,127.0.0.1,.example.com,intranet.example.com
```

規則與雷區：

- **`*.example.com`（Windows 常見）→ 多數 Linux 工具不認，請改成 `.example.com`。**
  這是最常見的坑：清單裡明明有 `*.example.com`，內網子網域卻仍走 proxy。
- `.example.com`（前面一個點）表示「此 domain 及其子網域」，跨工具相容性最好。
- `10.*.*.*`、`172.16.*.*` 這類 IP wildcard **不一定**被支援；需 CIDR/range bypass 時，
  查明工具行為或改由程式層處理。
- 大小寫都設（`NO_PROXY` 與 `no_proxy`）；部分工具只讀其中一種。
- Python `requests` 受 `Session.trust_env` 影響是否讀取環境 proxy 設定。

### 從 Windows bypass 清單轉換

| 類型 | Windows 常見寫法 | 轉換方向 |
|---|---|---|
| localhost | `localhost`、`127.0.0.1` | 原樣保留 |
| 內網短 hostname | `server01`、`mis-test` | 先確認 WSL / container 是否可解析，否則改用 FQDN |
| domain wildcard | `*.example.com` | **改成 `.example.com`** |
| IP wildcard | `10.*.*.*`、`172.16.*.*` | 不一定支援，需依工具驗證或改用 CIDR |
| 單一內網站台 | `intranet.example.com` | 可直接放入 `NO_PROXY` |

### Windows 原始 Proxy Bypass 清單（參考來源）

記錄日期：2026-05-18。

用途：保留 Windows 瀏覽器「不要為開頭下列位址使用 Proxy」的原始來源清單，
供整理 `NO_PROXY` 時參考。

注意：
- 此清單為 Windows 格式（分號 `;` 分隔），**不應整串貼進** Linux / Docker `NO_PROXY`。
- 實際應依工具支援度，把 `*.domain`、IP wildcard、短 hostname 轉成可驗證的候選值。
- 此清單會隨公司網路、VPN、proxy、內部服務變動；複製到其他專案時保留記錄日期，
  並定期與目前 Windows 設定比對。

```text
172.19.*.*;10.*.*.*;172.16.*.*;172.17.*.*;172.18.*.*;172.20.*.*;172.27.*.*;172.30.*.*;172.22.*.*;172.23.*.*;172.29.*.*;*.aps2.net;*.aps3.net;gis.*;content.tcc.net.tw;ebweb.tcc.net.tw;et.tcc.net.tw;funheart.tcc.net.tw;hank1.*;hank.*;*.myfone.com.tw;www.tccdata.com.tw;ccweb-tpweb;tcs2ccweb;tcsex01;tat-tttsdb;tcc;*.tcs.com.tw;*.pcdc.com.tw;*.pcsdc.com.tw;web.tat.com.tw;www.tat.com.tw;*.taiwanmobile.com;joysound.vas.tcc.net.tw;*.tpest.tfn;tid.ttn.net;m.match.net.tw;cnmtest.apsvr.tcc;erp.ttn.com.tw;csr.ttn.com.tw;*.tpest.tfn;*.taiwanmobiletest.com;uatfspos.tcc.net.tw;testposrpt.tcc.net.tw;ocuat.scms.tcc.net.tw;posrpt.tcc.net.tw;login.noc.ttn.net;trus.tcc.net.tw;stagenterprise.mplusapp.com;webinar-gcp.mpluscloud.com;boinet.myvideo.net.tw;*.mplusmeeting.com;*.playback.live-video.net;d3erkt5u12ynpl.cloudfront.net;sdmpstage.catch.net.tw;sdmp.catch.net.tw;*.tstartel.com;*.vibo.corp;crmui.tstartel.com;webinar-stage.mpluscloud.com;app.scms.tcc.net.tw;mfa.mplusapp.com
```

> 範例：上列 `*.taiwanmobile.com` 在 `git push` 內網 Bitbucket（`*.taiwanmobile.com`
> 子網域）時不生效，導致 `CONNECT tunnel failed 504`。轉成 `.taiwanmobile.com`
> 即可，或用下節 git 的 per-host 設定。

---

## 問題二：Proxy SSL 攔截（信任公司 CA）

公司 proxy（如 `fwgate.<corp>:8080`）會用內部 CA 重簽 TLS。工具預設不信任該 CA，
就會報 `x509: certificate signed by unknown authority`。

**正確做法：把公司 CA 憑證加入該工具的信任來源**（CA 檔通常是一個 `.crt`/`.pem`，
向 IT 索取或從瀏覽器匯出）。各工具見下方一覽表的「指定自訂 CA」欄。

**最後手段（不建議）：關閉憑證驗證。** 等於接受中間人攻擊。只有在臨時、
明知風險、且無法取得 CA 時短暫使用，事後務必改回信任 CA。

---

## 各工具設定一覽（路由 bypass + CA 信任）

| 工具 | 設定 proxy | 對單一 host bypass | 指定自訂 CA（建議） | 關閉驗證（最後手段） |
|---|---|---|---|---|
| **環境變數** | `HTTP_PROXY` / `HTTPS_PROXY` | `NO_PROXY=.example.com`（含小寫） | `SSL_CERT_FILE`、`REQUESTS_CA_BUNDLE` | —（請勿用環境變數全域關驗證） |
| **curl** | `--proxy`、env | `--noproxy example.com`、`NO_PROXY` | `--cacert ca.crt`、`CURL_CA_BUNDLE` | `-k` / `--insecure` |
| **git** | `http.proxy`、env | `git config http.https://host/.proxy ""` | `http.sslCAInfo /path/ca.crt` | `http.sslVerify false` |
| **Python requests** | env（受 `trust_env`） | `NO_PROXY`、或 `proxies={}` + `trust_env=False` | `REQUESTS_CA_BUNDLE`、`verify="ca.crt"` | `verify=False` |
| **gcloud / bq** | `gcloud config set proxy/*`、env | `NO_PROXY` | `gcloud config set core/custom_ca_certs_file ca.crt`、`REQUESTS_CA_BUNDLE` | `bq --disable_ssl_validation` |
| **Node.js** | `HTTPS_PROXY`、agent | `NO_PROXY` | `NODE_EXTRA_CA_CERTS=/path/ca.crt` | `NODE_TLS_REJECT_UNAUTHORIZED=0` |
| **Docker daemon / build** | daemon proxy、`--build-arg` | daemon `noProxy` | 把 CA 放進 image 信任庫 | — |

git 重點補充（最常被忽略、且與 env `NO_PROXY` 是兩套）：

```bash
# 對「內網 git 主機」停用 proxy（per-host，最穩；可設 --global 讓所有 repo 適用）
git config --global "http.https://git.example.com/.proxy" ""

# 信任公司 CA（解 x509）
git config --global "http.https://git.example.com/.sslCAInfo" /home/me/CorpRootCA.crt
```

> git 雖然也讀 env 的 `http_proxy` / `no_proxy`（透過 libcurl），但 `no_proxy` 用
> `*.domain` 時同樣可能不生效；per-host 的 `http.<url>.proxy=""` 是最可靠的覆蓋。

---

## 驗證方式

判別問題一 / 問題二，並確認修好：

```bash
# A. 直連（繞所有 proxy）測試——成功代表原本是被 proxy 擋（問題一）
curl --noproxy '*' -I --max-time 10 https://internal.example.com

# B. 只對該 host bypass
curl --noproxy internal.example.com -I --max-time 10 https://internal.example.com

# C. 清掉 shell proxy 後測（排除 env 影響）
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u all_proxy \
  curl -I --max-time 10 https://internal.example.com

# D. 驗 CA 是否被信任（問題二）；成功代表 CA 已正確指定
curl --cacert /path/CorpRootCA.crt -I --max-time 10 https://internal.example.com
```

git 驗證（不會跳密碼提示、也不洩漏憑證）：

```bash
# 暫時關 proxy 測單次連線（不改設定）
git -c http.proxy= ls-remote https://git.example.com/team/repo.git

# 確認認證快取/設定可用：成功且不跳提示即正常
GIT_TERMINAL_PROMPT=0 git ls-remote origin HEAD
```

Python requests 忽略環境 proxy / 指定 CA：

```python
import requests

with requests.Session() as session:
    session.trust_env = False                  # 忽略環境 proxy
    r = session.get("https://internal.example.com",
                    verify="/path/CorpRootCA.crt", timeout=10)
    print(r.status_code)
```

---

## WSL 與 Docker 注意事項

- Windows 瀏覽器可連，**不代表** WSL shell、Docker daemon 或 container 可連。
- Container **不會**自動繼承瀏覽器/host 的 proxy bypass；要透過 `--env`、`--env-file`
  或部署腳本明確帶入 `HTTP_PROXY` / `NO_PROXY`，CA 則放進 image 信任庫。
- Docker bridge subnet 不應與公司內網、VPN route 或 proxy IP 網段衝突。
- WSL 內 DNS 與 Windows host DNS 可能不同；內網短 hostname 在 WSL 不一定可解析。

常用檢查：

```bash
ip route
ip route get <proxy-ip-or-internal-service-ip>
getent hosts <internal-host>
env | sort | rg -i 'proxy|no_proxy'
docker network inspect bridge
docker run --rm --env-file .env.container alpine env
```

---

## .env 範例

Container / VM 專案可在 `.env.container.example` 或 `.env.vm.example` 提供非敏感範例：

```text
HTTP_PROXY=http://proxy.example.com:8080
HTTPS_PROXY=http://proxy.example.com:8080
NO_PROXY=localhost,127.0.0.1,.example.com,internal.example.com
no_proxy=localhost,127.0.0.1,.example.com,internal.example.com
# 若需信任公司 CA：
REQUESTS_CA_BUNDLE=/etc/ssl/certs/CorpRootCA.crt
SSL_CERT_FILE=/etc/ssl/certs/CorpRootCA.crt
```

帳密處理：
- 不要把帳密寫進範本。
- 真實值只放 `.env` / 密碼管理工具。
- 不要把含帳密的 proxy URL、cookie、token、session 寫進 repo、log 或文件。

---

## 文件維護建議

專案引用本規範時，在專案文件中另外記錄（不複製整份規則）：

- 本專案實際需要 bypass 的 host / domain，以及用 problem-一 還是 problem-二 解決。
- 公司 CA 憑證的路徑與來源。
- 是否需要 container 內直連內網站台、Docker bridge subnet 是否避開內網/​proxy route。
- 在 Windows / WSL / container 各環境的實測連線結果與日期。

---

## 安全原則

- **優先信任公司 CA，不要關閉憑證驗證**；關閉驗證僅限臨時最後手段，事後復原。
- 不保存 proxy 帳密、瀏覽器 cookie、session、token。
- 不保存完整 request / response header。
- 不保存含個資或內部敏感資訊的截圖。
- Windows proxy bypass 清單集中記錄一份即可，不必全文散落到多份專案文件。
