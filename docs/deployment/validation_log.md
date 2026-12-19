# Validation Log

記錄每次部署、建置與驗證的操作結果與問題處置。

## 2026-06-07：專案初始化與 Git 流程重整

環境：本地開發環境 (macOS)
目的：將本地修復的程式碼 (Cloud sync bugs) 合併回主線，並建立 AI 協作規範檔案結構。
操作：
- 將原專案的 origin 更改為 upstream，並綁定使用者的 GitHub Fork 作為新的 origin。
- 完成 `fix-cloud-sync-bugs` 分支合併至 `master`。
- 根據 `todo-spec.md` 建立 `TODO.md`，並加入 GitHub Actions 待辦。
- 根據 `dev-spec.md` 建立 `validation_log.md` 與 `runbook.md`，完成規範導入。
結果：
- Git 狀態乾淨，`master` 已同步至遠端 `origin`。
- 所有規範文件目錄結構皆已就緒。
問題：無
處置：無
後續：準備開新分支進行 GitHub Actions 的 CI/CD 建置任務。

## 2026-06-08：確認 unofficial APK 驗證與發布決策

環境：本地文件整理（macOS）
目的：釐清 GitHub Actions 打包 APK 的實際用途，避免誤解為單純 Android CI 練習。
操作：
- 讀取 `TODO.md`、`financier.md` 與 `docs/github-actions-setup.md`。
- 確認專案負責人實際使用 Financier，且 Google Drive / Dropbox 同步問題需要先打包 APK 自行驗證。
- 將 Actions artifact、個人 fork GitHub Release、upstream PR 的分工寫入文件。
結果：
- `financier.md` 新增 unofficial test build 驗證流程。
- `docs/github-actions-setup.md` 補上 cloud sync 修復驗證、Issue #25 測試 APK 與風險標示決策。
- `TODO.md` 的 GitHub Actions 待辦改寫為「建立可下載 APK 的測試發布流程」。
問題：尚未實際推送 workflow，也尚未在 GitHub Actions 驗證 APK 產出。
處置：先完成決策文件化；待 workflow 推送並成功後，再補實際驗證紀錄。
後續：推送 `feature/github-actions`，確認 Actions artifact，必要時建立個人 fork 的 unofficial GitHub Release。

## 2026-06-08：GitHub Actions APK 打包首次驗證失敗

環境：GitHub Actions `ubuntu-latest` runner；本地使用 GitHub REST API 與瀏覽器觀察
目的：推送 `feature/github-actions`，確認 GitHub Actions 是否能成功執行 debug APK 打包並產出 APK artifact。
操作：
- 將本地 `feature/github-actions` rebase 到遠端同名分支後推送到 `origin`。
- 觸發 workflow：`Android CI (Auto Build APK)`。
- 透過 GitHub REST API 查詢 run `27143667309` 狀態。
- 透過瀏覽器打開 job 頁面觀察 job 與 annotations。
結果：
- push 成功，遠端分支更新到 commit `41a97df`。
- workflow run 已觸發，網址：`https://github.com/sakanamax/financier/actions/runs/27143667309`。
- job `Build APK` 失敗；成功的 steps 包含 checkout、JDK 17 setup、`chmod +x gradlew`。
- 失敗 step 為 `Build Debug APK`，`Upload Debug APK Artifact` 被 skipped，因此本次沒有 APK artifact。
問題：
- 未登入 GitHub 的瀏覽器與未授權的 GitHub REST API 只能看到 annotation，無法讀取完整 Gradle log。
- 本機 `gh auth status` 顯示 token invalid，暫時無法用 `gh run view --log` 取得詳細錯誤。
- GitHub annotation 顯示 `Build Debug APK` 以 exit code 1 結束；另有 Node.js 20 deprecation warning，但該 warning 不是目前失敗原因。
- 重新登入 `gh` 後取得完整 log，確認失敗原因是 `assembleDebug` 嘗試建置 `fdroidDebug`，但 `:app:fdroidDebugCompileClasspath` 找不到 `com.mtramin:rxfingerprint:2.2.1` 與 `com.mlsdev.rximagepicker:library:2.1.5`。
處置：
- 暫不標記 GitHub Actions 打包任務完成。
- 將 workflow 的 Gradle 指令從 `./gradlew assembleDebug` 改為 `./gradlew assembleUntiedDebug`，先產出符合自用 cloud sync 驗證目標的 APK，避免被非目標 `fdroid` flavor 阻塞。
後續：由使用者決定提交時機；提交並推送後重新觀察下一次 GitHub Actions run 是否成功產出 artifact。

## 2026-06-08：GitHub Actions `untiedDebug` 打包第二次驗證失敗

環境：GitHub Actions `ubuntu-latest` runner；本地使用 `gh run view --log-failed` 觀察
目的：確認改用 `assembleUntiedDebug` 後，是否能避開 `fdroidDebug` flavor 並產出 APK artifact。
操作：
- 提交 `ci: build untied debug APK`，將 workflow 指令改為 `./gradlew assembleUntiedDebug`。
- 推送到 `origin/feature/github-actions`，觸發 run `27144396298`。
- 使用 `gh run view 27144396298 --log-failed` 讀取失敗 log。
結果：
- workflow 成功進入 `untiedDebug` variant。
- job 仍在 `Build Debug APK` step 失敗，因此沒有 APK artifact。
問題：
- `:app:untiedDebugCompileClasspath` 找不到 `com.mtramin:rxfingerprint:2.2.1` 與 `com.mlsdev.rximagepicker:library:2.1.5`。
- 直接檢查 Maven Central 與 JCenter redirect 後，確認這兩個座標目前無法從既有 repository 解析。
處置：
- 確認 Verve JFrog Maven repository 仍提供上述兩個 legacy artifacts。
- 在 root 與 app Gradle repositories 加入 `https://verve.jfrog.io/artifactory/verve-gradle-release/`。
後續：提交 repository 修正並推送，觀察第三次 GitHub Actions run 是否成功產出 `untiedDebug` APK artifact。

## 2026-06-08：GitHub Actions legacy dependency 修正後第三次驗證失敗

環境：GitHub Actions `ubuntu-latest` runner；本地使用 `gh run watch` 與 `gh run view --log-failed` 觀察
目的：確認新增 Verve JFrog Maven repository 後，legacy dependencies 是否能解析並完成 `untiedDebug` APK 打包。
操作：
- 提交 `ci: add legacy dependency repository`，將 Verve JFrog Maven repository 加入 root 與 app Gradle repositories。
- 推送到 `origin/feature/github-actions`，觸發 run `27145248343`。
- 使用 `gh run watch 27145248343 --exit-status` 觀察 job 狀態。
- 使用 `gh run view 27145248343 --log-failed` 讀取失敗 log。
結果：
- `:app:dataBindingMergeDependencyArtifactsUntiedDebug` 已通過，代表 `com.mtramin:rxfingerprint:2.2.1` 與 `com.mlsdev.rximagepicker:library:2.1.5` 已可解析。
- job 繼續執行到 `:app:checkUntiedDebugDuplicateClasses` 才失敗，因此本次仍沒有 APK artifact。
問題：
- `com.google.common.util.concurrent.ListenableFuture` 同時存在於 `com.google.guava:guava:20.0` 與 `com.google.guava:listenablefuture:1.0`。
- 這是舊 Google API client 與 AndroidX dependency transitives 混用時常見的 duplicate class 問題。
處置：
- 在 app Gradle configuration 中全域排除 `com.google.guava:listenablefuture`，保留既有 `guava:20.0`。
後續：提交 duplicate class 修正並推送，觀察下一次 GitHub Actions run 是否成功產出 `untiedDebug` APK artifact。

## 2026-06-08：GitHub Actions duplicate class 修正後第四次驗證失敗

環境：GitHub Actions `ubuntu-latest` runner；本地使用 `gh run watch` 與 `gh run view --log-failed` 觀察
目的：確認排除 `com.google.guava:listenablefuture` 後，`untiedDebug` 是否能完成編譯與打包。
操作：
- 提交 `ci: exclude duplicate listenablefuture dependency`。
- 推送到 `origin/feature/github-actions`，觸發 run `27145642735`。
- 使用 `gh run watch 27145642735 --exit-status` 觀察 job 狀態。
- 使用 `gh run view 27145642735 --log-failed` 讀取失敗 log。
結果：
- `:app:checkUntiedDebugDuplicateClasses` 已通過，代表 duplicate class 問題已解除。
- job 繼續執行到 `:app:kaptUntiedDebugKotlin` 才失敗，因此本次仍沒有 APK artifact。
問題：
- `untied` flavor 找不到 `Export` 與 `ImportExportAsyncTask`。
- 檢查 source sets 後確認 `untied` 只有 `AndroidManifest.xml`，但 Google Drive / export 相關實作位於 `src/googleplay/java` 與 `src/googleplay/res`。
處置：
- 讓 `untied` source set 讀取 `src/googleplay/java` 與 `src/googleplay/res`，但保留 `untied` 自己的 manifest。
後續：提交 source set 修正並推送，觀察下一次 GitHub Actions run 是否成功產出 `untiedDebug` APK artifact。

## 2026-06-08：GitHub Actions source set 修正後第五次驗證失敗

環境：GitHub Actions `ubuntu-latest` runner；本地使用 `gh run list` 與 `gh run view --log-failed` 觀察
目的：確認 `untied` 讀取 `googleplay` source set 後，是否能完成 Kotlin 編譯與 APK 打包。
操作：
- 提交 `ci: include googleplay sources in untied build`。
- 推送到 `origin/feature/github-actions`，觸發 run `27146001174`。
- `gh run watch` 期間 GitHub annotations API 回傳 HTTP 500，因此改用 `gh run list` 輪詢狀態。
- 使用 `gh run view 27146001174 --log-failed` 讀取失敗 log。
結果：
- `:app:kaptUntiedDebugKotlin` 已通過，代表 `untied` source set 已能讀取 Google Play / Google Drive 相關來源。
- job 繼續執行到 `:app:compileUntiedDebugKotlin` 才失敗，因此本次仍沒有 APK artifact。
問題：
- `PreferencesActivity.kt` 的 `onDisplayPreferenceDialog`、`onPreferenceStartScreen` 簽名與目前 AndroidX Preference API 的 non-null 型別不一致。
- `PreferencesActivity.kt` 仍將 nullable `context` 傳入需要 non-null `Context` 的 API。
- `MenuListFragment.kt` 直接呼叫 nullable dialog 的 `show()`。
處置：
- 將相關 override 簽名改為 non-null。
- 將 Fragment `context` 呼叫改為 `requireContext()`。
- 將 nullable dialog 呼叫改為 safe call。
後續：提交 Kotlin 相容性修正並推送，觀察下一次 GitHub Actions run 是否成功產出 `untiedDebug` APK artifact。

## 2026-06-08：GitHub Actions 第六次驗證成功產出 APK

環境：GitHub Actions `ubuntu-latest` runner；本地使用 `gh run watch` 與 `gh run download` 觀察
目的：確認 Kotlin 相容性修正後，`untiedDebug` 是否能完成打包並上傳 APK artifact。
操作：
- 提交 `ci: fix untied Kotlin compile errors`。
- 推送到 `origin/feature/github-actions`，觸發 run `27146328437`。
- 使用 `gh run watch 27146328437 --exit-status` 觀察 job 狀態。
- 使用 `gh run download 27146328437 --name financier-debug-apks` 下載 artifact。
- 使用 `find . -name '*.apk' -type f` 確認 APK 檔案。
結果：
- run `27146328437` 成功完成，網址：`https://github.com/sakanamax/financier/actions/runs/27146328437`。
- `Build Debug APK` step 成功執行 `./gradlew assembleUntiedDebug`。
- `Upload Debug APK Artifact` step 成功上傳 artifact。
- 本地確認 APK 路徑：`untied/debug/Financier.apk`。
問題：
- Actions 顯示 Node.js 20 deprecation warning，來源是 `actions/checkout@v4`、`actions/setup-java@v4`、`actions/upload-artifact@v4`。目前不影響 build，但未來 GitHub runner 預設 Node 版本變更時需要追蹤 action 更新。
處置：
- 將 GitHub Actions 打包與 artifact 驗證項目標記完成。
後續：
- 安裝 `untied/debug/Financier.apk` 到測試裝置前，先備份 Financier 資料。
- 實機驗證 Google Drive / Dropbox 同步修復。
- 驗證可用後，再評估是否建立個人 fork 的 unofficial GitHub Release。

## 2026-06-08：文件規範一致性檢查與補齊

環境：本地文件與 QA 腳本檢查（macOS）
目的：確認 `financier.md`、`TODO.md`、`specs/`、deployment docs 與 GitHub Actions / APK / Firebase Test Lab 決策一致，並符合 `dev-spec.md`、`todo-spec.md`、`qa-spec.md` 的要求。
操作：
- 讀取 `financier.md`、`TODO.md`、`specs/README.md`、`specs/todo-spec.md`、`specs/dev-spec.md`、`specs/qa-spec.md`、`docs/github-actions-setup.md`、`docs/deployment/runbook.md` 與 `docs/deployment/validation_log.md`。
- 交叉搜尋 Firebase Test Lab、Robo Test、unofficial release、APK artifact、QA 與 `assembleUntiedDebug` 相關內容。
- 補齊 `specs/README.md` 漏列的規範文件。
- 更新 `financier.md` 的目錄概觀，反映目前已存在的 `specs/`、`docs/deployment/`、`docs/github-actions-setup.md`、`scripts/qa/` 與 `app/src/`。
- 在 `docs/github-actions-setup.md` 補上 Firebase Test Lab 的定位與限制。
- 在 `docs/deployment/runbook.md` 補上 Firebase Test Lab 概念指令與 GitHub Actions workflow QA 指令。
- 新增 `scripts/qa/qa_github_actions_apk_workflow.sh`，檢查 workflow 的 APK artifact 契約。
- 將既有 `scripts/qa/qa_dropbox_auth.sh` 的 `source` 改為 POSIX `.`，符合 `#!/bin/sh`。
- 執行 `scripts/qa/qa_github_actions_apk_workflow.sh` 與 `scripts/qa/qa_dropbox_auth.sh`。
結果：
- `TODO.md` 仍只列未完成項目；GitHub Actions 已完成子項維持 `[x]`，Release 與 Firebase Test Lab 仍維持待辦。
- `docs/github-actions-setup.md` 已明確說明 Firebase Test Lab 是進階 cloud smoke test，不取代實機 Google Drive / Dropbox 同步驗證。
- `docs/deployment/runbook.md` 已包含 APK artifact 下載、workflow QA、Firebase Test Lab 概念指令與預期結果。
- QA 通過：`scripts/qa/qa_github_actions_apk_workflow.sh`。
- QA 通過：`scripts/qa/qa_dropbox_auth.sh`。
問題：
- 原本 `specs/README.md` 未列出 `keepass-spec.md`、`unit-test-spec.md`、`writing-style-spec.md`。
- 原本 Firebase Test Lab 只在 TODO 與一句架構決策中出現，缺少來源文件中的限制與實作邊界。
- 原本 GitHub Actions workflow 變動沒有專門 QA 腳本可重複檢查。
處置：
- 補齊上述文件與 QA 腳本。
後續：
- 待 APK 實機驗證後，決定是否建立個人 fork 的 unofficial GitHub Release。
- 若要導入 Firebase Test Lab，先以 Robo Test smoke test 為目標，再評估是否需要測試帳號或 instrumentation tests。

## 2026-12-02：分支歷史 Rebase 對齊主線與 GitHub Actions 驗證

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` runner
目的：將 `feature/github-actions` rebase 到已對齊 `upstream/master` 的本地 `master`，消除重複 commits 並保留雙邊待辦，確認重整後雲端 APK 打包依然正常。
操作：
- 整理未提交文件（`TODO.md`、`financier.md`、`docs/github-actions-setup.md`、`docs/cloud-sync-testing.md`）並建立本地 commit。
- 執行 `git rebase master`，自動略過兩筆重複 cherry-pick commits（`404df8b`、`14b7172`），手動合併 `TODO.md` 與 `financier.md` 衝突，保留 `master` 上的開源貢獻待辦（Issue #7、Issue #29）。
- 執行 `scripts/qa/qa_dropbox_auth.sh` 與 `scripts/qa/qa_github_actions_apk_workflow.sh` 確認 QA 全數通過。
- 使用 `git push --force-with-lease origin feature/github-actions` 推送 commit `b7f57e3`，觸發並監看 GitHub Actions run `46905454600`。
結果：
- 分支歷史已線性對齊 `upstream/master` -> `master` -> `feature/github-actions`，未來合併回 `master` 可直接 fast-forward。
- QA 腳本 `qa_dropbox_auth.sh` 與 `qa_github_actions_apk_workflow.sh` 皆以 exit code 0 通過。
- GitHub Actions run `46905454600`（`https://github.com/sakanamax/financier/actions/runs/46905454600`）歷時 2m47s 成功完成 `Build APK` 並上傳 artifact。
問題：
- Actions annotations 提醒 `actions/checkout@v4`、`actions/setup-java@v4`、`actions/upload-artifact@v4` 的 Node.js 20 棄用與 `setup-java@v5` 升級建議（目前已自動在 Node.js 24 執行，不影響打包結果）。
處置：
- 維持現有穩定 workflow，後續調整 CI 時再視需求一併升級 action 版本與評估 `paths-ignore`。
後續：
- 實機安裝驗證 `untied/debug/Financier.apk`（啟動、Google Drive 與 Dropbox 同步）。
- 依 `docs/cloud-sync-testing.md` 補齊雲端同步 Unit Test。

## 2026-12-02：快轉合併 GitHub Actions 至 `master` 並清理分支

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` runner
目的：將已完成驗證的 `feature/github-actions` 基礎建設快轉合併回個人主線 `master`，清理已完成分支，並驗證 `master` 主線觸發雲端打包正常。
操作：
- 執行 `git checkout master && git merge --ff-only feature/github-actions` 完成無衝突快轉合併。
- 執行 `git branch -d feature/github-actions` 與 `git push origin --delete feature/github-actions` 移除本地與遠端舊分支。
- 更新 `TODO.md`（移除 `[Branch: feature/github-actions]` 標記）與 `docs/deployment/runbook.md`（將預設工作分支與查詢指令更新為 `master`）。
- 執行 `scripts/qa/qa_dropbox_auth.sh` 與 `scripts/qa/qa_github_actions_apk_workflow.sh` 驗證通過。
- 推送 commit `a085dd8` 至 `origin/master`，觸發並監看 `master` 分支首次 GitHub Actions run `46907282358`。
結果：
- 本地與遠端 `feature/github-actions` 已刪除，所有 CI workflow、QA 腳本與規範文件皆已併入 `master`。
- `master` 分支首次 GitHub Actions run `46907282358`（`https://github.com/sakanamax/financier/actions/runs/46907282358`）歷時 3m24s 成功完成 `Build APK` 並上傳 `financier-debug-apks` artifact。
問題：無
處置：無
後續：
- 實機安裝驗證 `untied/debug/Financier.apk`（啟動、Google Drive 與 Dropbox 同步）。
- 從最新 `master` 切分支補齊雲端同步 Unit Test。

## 2026-12-02：自母庫 `sakana_lab` 同步最新 `specs/` 與 Antigravity `1.3.6` 門禁

環境：本地開發環境（macOS）
目的：消除 `financier` 與母庫 `/Users/max/Downloads/GitLab/sakana_lab`（HEAD `35268bc`）之間自 2026-06-07 以來的規範落差，並導入 Antigravity Stop / PreToolUse 自動化門禁與下游雙向同步指紋機制。
操作：
- 使用不含 `--delete` 的 `rsync` 自 `sakana_lab` 同步全部 25 份 `specs/` 規範與 `agent_templates/antigravity/`（`.agents/` v1.3.6）。
- 依母庫 `DOWNSTREAM_PROJECTS.md` 雙向登記協定，建立 `specs/.upstream-sync.json`（基準 commit `35268bc`、日期 `2026-12-02`、hooks `antigravity: 1.3.6`）。
- 依新版 `todo-spec.md` 為 `TODO.md` 剩餘三個父項補拆具體子項目，並建立來源文件 `docs/upstream-issues-backlog.md`。
- 以 `AGENT_HOOK_RUNTIME_STATE_DISABLE=1` 離線模擬測試 `.agents/scripts/` 全數 Stop 門禁腳本，並執行 `scripts/qa/` 下既有 QA 腳本。
- 回寫登記 `financier`（`../../Github/financier`）至母庫 `DOWNSTREAM_PROJECTS.md`。
結果：
- `specs/` 已由舊版 9 份升級至母庫最新 25 份，並具備 `.upstream-sync.json` 追蹤指紋。
- `.agents/` 自動化門禁（v1.3.6）全部通過離線驗證，`TODO.md` 已完全符合新版子項拆分規範。
- 專案 QA `qa_dropbox_auth.sh` 與 `qa_github_actions_apk_workflow.sh` 皆通過。
問題：
- 原本 `TODO.md` 有三個父項未拆分子項目，首次執行 `check_todo_format.py` 被正確攔截。
處置：
- 補齊三個父項的可驗證子項目，並將上游開源貢獻背景獨立整理至 `docs/upstream-issues-backlog.md`。
後續：
- 依 `git-commit-spec.md` 提交同步變更。
- 後續開發將由 `.agents/` 自動化門禁守護。

## 2026-12-02：全專案 `specs/` 合規體檢與靜態設定補強

環境：本地開發環境（macOS）
目的：針對全專案既有設定檔與腳本進行 `specs/` 合規掃描，補齊 `.gitignore`、GitHub Actions 工作流、QA 腳本之中文區段註解，以及 KeePassXC 敏感檔案備份說明區段。
操作：
- 依 `specs/chinese-comment-style.md` 重整 `.gitignore`（分為敏感憑證、建置產物、開發工具與 `.venv/` 三大語義區塊，補齊目的／原因／注意說明）。
- 依 `specs/chinese-comment-style.md` 為 `.github/workflows/android-build.yml` 與 `scripts/qa/*.sh` 補齊 `# ===...===` 標頭與 `# ── 步驟 ──` 區段標記。
- 依 `specs/keepass-spec.md` 於 `README.md` 與 `docs/deployment/runbook.md` 新增「🔐 需要備份的檔案（不進 git）」區段，確認目前無實體敏感檔，並將 `.gitignore` 排除之簽章與憑證檔列為「建立後需備份」附註。
- 執行全倉 `check_comment_style.py` 掃描、`sh -n` 語法檢查、簡體字黑名單掃描、6 支 Stop Hooks 與專案 QA 腳本。
結果：
- `.gitignore`、`android-build.yml` 與 `scripts/qa/*.sh` 全數通過 `check_comment_style.py` 結構檢查。
- `README.md` 與 `runbook.md` 已具備標準 KeePassXC 備份區段，未來建立敏感檔時可由 `check_keepass_backup.py` 自動核對。
- Shell 語法檢查（`sh -n`）、QA 腳本與 6 支 Stop Hooks 全數通過。
問題：無
處置：無
後續：
- 實機安裝驗證 `untied/debug/Financier.apk`。
- 依 `TODO.md` 推進雲端同步 Unit Test 補齊。

## 2026-12-02：補寫雲端同步單元測試並串接 GitHub Actions 執行

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` runner
目的：針對 `GoogleDriveClient.kt`（防 0-byte 空檔上傳與錯誤回傳）與 `Dropbox.java`（`APP_KEY` 非空、PKCE 啟動與憑證分流）進行最小可測試性接縫重構並補齊 AAA 三態單元測試，透過雲端 CI 執行驗收。
操作：
- 建立 `feature/cloud-sync-unit-tests` 分支，並依 `todo-spec.md` 將任務移至 `TODO.md` 的 `## 進行中`。
- 為 `GoogleDriveClient.kt` 新增 `internal` 測試建構子接縫，建立 `GoogleDriveClientTest.kt`（5 個案例：正常非空位元組攔截、0-byte 邊界、缺少連線回傳 `false`、網路 `IOException` 傳遞、未連線拋出例外）。
- 為 `Dropbox.java` 抽出套件可見接縫介面與 `buildCredentialFromToken` 純函式，建立 `DropboxTest.java`（7 個案例：`APP_KEY` 非空、`startOAuth2PKCE` 參數、refreshToken / accessToken 儲存與 fallback、未啟動授權防誤寫、長短 Token 分流、未授權拋出 `ImportExportException`）。
- 在 `app/build.gradle` 掛載 `testUntied` 讀取 `src/testGoogleplay/java`，於 `.github/workflows/android-build.yml` 新增 `Run Cloud Sync Unit Tests` 步驟，並同步更新 `qa_github_actions_apk_workflow.sh`。
結果：
- 本機 QA 腳本（`qa_dropbox_auth.sh`、`qa_github_actions_apk_workflow.sh`）與 6 支 Stop Hooks 全數通過。
- 首次推送觸發 run `46916859712`：`:app:compileUntiedDebugUnitTestKotlin`（`GoogleDriveClientTest.kt`）與 `DropboxTest.java` 皆無編譯錯誤，但因既有舊測試失敗於 `:app:compileUntiedDebugUnitTestJavaWithJavac`。
問題：
- 上游先前將 `CategoryEntity` 轉寫為 Kotlin 時，`fun addChild(category: T, uniqueOnly: Boolean = true)` 漏加 `@JvmOverloads`，導致舊 Java 測試 `CategoryTreeTest.java` 找不到單參數 `addChild(Category)`（6 個編譯錯誤）。
- 舊測試 `LegacyDatabaseRestoreTest.java` 引用未隨 JUnit 4 附帶的 `org.hamcrest.Matchers.is`（6 個編譯錯誤）。
處置：
- 於 `CategoryEntity.kt` 的 `addChild` 補上 `@JvmOverloads`。
- 將 `LegacyDatabaseRestoreTest.java` 的 `org.hamcrest.Matchers.is` 改為 JUnit 4 內建 `hamcrest-core` 提供的 `org.hamcrest.CoreMatchers.is`。
- 提交 commit `6d76823` 並重新推送，觸發 GitHub Actions run `46917639400`（`https://github.com/sakanamax/financier/actions/runs/46917639400`），`:app:testUntiedDebugUnitTest`（`GoogleDriveClientTest` 5 案例 + `DropboxTest` 7 案例）與 `:app:assembleUntiedDebug` 全數通過（歷時 3m3s）。
後續：待確認是否進一步升級 Robolectric 執行全專案歷史測試，或結案合併回 `master`。

## 2026-12-03：升級 Robolectric 4.11.1 並喚醒全專案歷史單元測試

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` runner
目的：升級 Robolectric 以支援 SDK 34 與 JDK 17，修復歷史 JUnit 3/4 轉型遺留缺陷，於 CI 執行全量 `./gradlew testUntiedDebugUnitTest`。
操作：
- 於 `app/build.gradle` 將 `org.robolectric:robolectric` 從 `4.6.1` 升級至 `4.11.1`，並設定單元測試 `maxHeapSize = "2g"`。
- 新增 `app/src/test/resources/robolectric.properties`（指定 `application=android.app.Application` 與 `sdk=34`），避開 `FinancierApp` 在空 `ACRA_URI` 下初始化崩潰問題。
- 於 `AbstractDbTest.java` 新增 `final @Before initDbTest()` 與 `final @After cleanupDbTest()`，解決 28 個子類別覆寫 `setUp()` 未標註 `@Before` 遭 JUnit 4 遮蔽而不執行初始化的問題。
- 為 5 支遺漏 `@Test` 標註的舊測試（`AutoBackupSchedulerTest`、`RecurrenceComparatorTest`、`TransactionTitleUtilsTest`、`RecurrenceTest`、`RecurrencePerformanceTest`）補上 `@Test`。
- 將 `.github/workflows/android-build.yml` 測試指令擴大為全量 `./gradlew testUntiedDebugUnitTest`。
結果：
- 本機 QA 腳本與 6 支 Stop Hooks 全數通過。
- GitHub Actions run `47122709709`（`https://github.com/sakanamax/financier/actions/runs/47122709709`）成功啟動 Robolectric 4.11.1（SDK 34）跑完全套 **273 個單元測試：253 個通過（92.7%，含新增之 12 個雲端同步測試與備份還原測試）、20 個失敗**。
問題：
- 喚醒舊測試後抓出上游先前將 Java 改寫為 Kotlin 時遺留的真實程式缺陷與測試污染：
  1. `CategoriesCache` 為全域靜態快取且 `db.open()` 未清空，造成跨測試分類資料污染（影響 `QifExportTest` 10 例、`CategoryReport*` 2 例、`CsvImportTest` 1 例）；另 `DatabaseAdapter.kt:629` 誤寫 `it.id >= category.left`（影響 `CategoriesTest`、`DatabaseAdapterTest`）。
  2. `TransactionTitleUtils.kt` 將 `category` 標為 non-null `String`，Java 傳入 `null` 時拋出 NPE（1 例）。
  3. `CsvExportTest` 轉帳匯出 NPE（2 例）、`RunningBalanceTest` 同毫秒排序（1 例）、`RecurrenceTest` 時區差異（1 例）。
處置：
- 針對上述 20 個失敗案例進行根因修復：
  1. 於 `CategoriesCache.kt` 記錄 `SQLiteDatabase` 實例雜湊並提供 `clear()`，於 `DatabaseAdapter.open()` / `close()` 自動清空，消除跨資料庫分類快取污染。
  2. 重寫 `CategoryTree.createFromCache`，改為複製獨立節點並依 `left` 建立 nested-set 階層，不再誤讀全域清單或直接改動快取物件；同時修正 `DatabaseAdapter.kt:629` 子樹過濾條件為 `it.left >= category.left`，並於 `moveCategory` 後強制刷新快取、於 `allCategoriesMap` 補齊 `NO_CATEGORY` 與 `SPLIT_CATEGORY`。
  3. 修正 `DatabaseAdapter` 內 `running_balance` 同毫秒交易的前後筆判定條件（加入 `datetime = ? and transaction_id < / > ?`）。
  4. 將 `TransactionTitleUtils.kt` 的 `category` 參數改為可空 `String?`，並於 `CsvExport.getCategoryById` 補上 `category == null` 防呆。
  5. 修正 `RecurrenceIteratorFactory.java` 在 `YEARLY` / `MONTHLY` 搭配 `BYSETPOS` 回推月初時誤將時分秒歸零為 `00:00:00` 的問題，保留原始排程時間。
- 提交 commit `6667ea3` 並推送，觸發 GitHub Actions run `47128070644`（`https://github.com/sakanamax/financier/actions/runs/47128070644`）：**全專案 273 個單元測試（含 12 個雲端同步測試與 261 個歷史測試）100% 全數通過**，並順利產出上傳 `untiedDebug` APK（總耗時 4m30s，其中單元測試執行僅約 30 秒）。
後續：待專案負責人確認結案後，依 `todo-spec.md` 從 `TODO.md` 移除雲端同步單元測試項目、補上來源文件結案說明，並快轉合併回 `master` 刪除分支。

## 2026-12-03：雲端同步單元測試結案並快轉合併回 `master`

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` runner
目的：將已完成驗證的 `feature/cloud-sync-unit-tests`（273 個單元測試全綠）依規範結案，快轉合併回個人主線 `master` 並清理已完成分支。
操作：
- 依 `specs/todo-spec.md` 從 `TODO.md` 移除已結案之「補齊雲端同步功能的 Unit Test」項目並更新日期為 `2026-12-03`。
- 於來源文件 `docs/cloud-sync-testing.md` 補上結案狀態與驗證說明。
- 執行 `scripts/qa/` 與 6 支 Stop Hooks 驗證通過後提交結案紀錄。
- 執行 `git checkout master && git merge --ff-only feature/cloud-sync-unit-tests`，刪除本地與遠端 `feature/cloud-sync-unit-tests` 分支，並推送 `origin/master`。
結果：
- 個人主線 `master` 現已內建完整 273 個單元測試與自動打包 CI 守護，本地與遠端分支維持乾淨。
問題：
- 合併推送 `master` 後，run `47129511927` 偶發失敗 1 例（`RunningBalanceTest.should_update_running_balance_for_two_accounts_when_updating_transfer_split:198`）：因 `TransactionBuilder` 未顯式設定時間時預設取 `System.currentTimeMillis()`，在高速雲端 runner 上 `t3` 與 `t5` 偶爾落入同一毫秒，導致更新 `t3` 重插 split 子交易的新 `_id` 大於 `t5._id` 而改變同毫秒排序。
處置：
- 於測試輔助類別 `TransactionBuilder` 為未指定時間的預設 `dateTime` 加上單調遞增毫秒保護（顯式呼叫 `.dateTime(...)` 的同毫秒測試不受影響），消除高速 CPU 下的時間競爭 Flaky Test。
後續：
- 實機安裝驗證 `untied/debug/Financier.apk`（啟動、Google Drive 與 Dropbox 同步）。
- 視需求從 `upstream/master` 切分支處理開源貢獻待辦（Issue #7、Issue #29，以及本次發現之上游 Kotlin 缺陷）。

## 2026-12-03：修復 Issue #7 Google Drive 重複建立備份資料夾並補齊測試

環境：本地開發環境（macOS，分支 `feature/fix-issue-7`）與 GitHub Actions `ubuntu-latest` 待驗證
目的：修復上游 Issue #7（每次執行 Google Drive 備份皆重複建立同名新資料夾），並補齊單元測試與靜態 QA 腳本防止回歸。
操作：
- 從 `master` 建立開發分支 `feature/fix-issue-7`。
- 修改 `app/src/googleplay/java/com/handydev/financier/googledrive/DriveExtensions.kt`：將 `fetchOrCreateAppFolder()` 原本誤對 `FileList`（`GenericJson` Map）迴圈與誤取 `folderList.getFirst().id` 的寫法，改為 `getAppFolder().files?.firstOrNull { it.name == folderName }?.id`；並於 `getAppFolder()` 查詢條件補上 `and trashed = false`。
- 新增 `app/src/testGoogleplay/java/com/handydev/main/googledrive/DriveExtensionsTest.kt`（4 個 AAA 測試案例：命中非首筆同名資料夾重用與垃圾桶過濾驗證、無同名資料夾時建立、空 JSON 無 `files` 陣列防 NPE 邊界、網路 `IOException` 傳遞）。
- 新增 `scripts/qa/qa_google_drive_folder_reuse.sh` 並同步更新 `docs/deployment/runbook.md`。
- 執行全套 `scripts/qa/*.sh` 與 `.agents/scripts/` 6 支自動化門禁腳本驗證。
結果：
- 本機 `qa_dropbox_auth.sh`、`qa_github_actions_apk_workflow.sh` 與 `qa_google_drive_folder_reuse.sh` 皆以 exit code 0 通過。
- 6 支 Antigravity Stop Hooks（中文註解、開發規範、KeePass 備份、QA 執行、單元測試、TODO 格式）全數通過。
- 首次推送觸發 GitHub Actions run `47137051965`：全專案 **277 個單元測試中有 276 個通過**（包含資料夾重用與垃圾桶過濾測試），僅 `DriveExtensionsTest` 第 80 行驗證 `POST` 建立資料夾請求 body 時失敗 1 例。
問題：
- Google API Client 在發送 `files().create(fileMetadata)` 的 JSON `POST` 請求時預設啟用 GZIP 壓縮（`GZipEncoding`），測試攔截器直接將未解壓縮的 `streamingContent` 位元組轉為 UTF-8 字串比對而失敗。
處置：
- 於 `DriveExtensionsTest` 的 `FolderHttpTransport` 偵測 `gzip` 編碼／標頭並透過 `GZIPInputStream` 解壓縮，再以 `GsonFactory` 反序列化為 `File` 物件斷言 `name` 與 `mimeType`。
- 提交 commit `6706016` 並推送，觸發 GitHub Actions run `47137720882`（`https://github.com/sakanamax/financier/actions/runs/47137720882`）：歷時 2m37s **全專案 277 個單元測試（含新增 4 項 Issue #7 測試）100% 通過**，並成功完成 `Build Debug APK` 與 `Upload Debug APK Artifact`。
後續：
- 確認 GitHub Actions 277 個單元測試全數綠燈後，合併回個人 `master`。
- 從 `upstream/master` 切出純英文乾淨分支 `fix-issue-7` 提交開源 PR 回 `handydevcom/financier`。

## 2026-12-03：Issue #7 結案合併回個人 `master` 並向上游提交英文 PR #35

環境：本地開發環境（macOS）與 GitHub 遠端（`origin` / `upstream`）
目的：將通過 277 項單元測試驗證的 Issue #7 修復依雙軌策略分流，一方面送出純英文最小變更 PR 至上游 `handydevcom/financier`，另一方面合併回個人主線 `master` 並結案。
操作：
- 執行 `git fetch upstream master`，透過獨立 `git worktree` 自 `upstream/master`（`c96c6d1`）建立純淨分支 `fix-issue-7`。
- 寫入純英文版 `DriveExtensions.kt` 與 `DriveExtensionsTest.kt`，以腳本確認 0 非 ASCII 字元且無混入個人 CI 或門禁設定，提交 commit `0eeeda2` 並推送至 `origin/fix-issue-7`。
- 透過 `gh pr create` 向上游建立 Pull Request [#35](https://github.com/handydevcom/financier/pull/35)，並移除暫存 worktree。
- 依 `specs/todo-spec.md` 從 `TODO.md` 移除已結案之 Issue #7、將下一站「補強 Issue #25 Dropbox 憑證序列化」移至 `## 進行中`，並於 `docs/upstream-issues-backlog.md` 標記 `[x]` 與補上結案說明。
- 將 `feature/fix-issue-7` 快轉合併回個人 `master`、推送 `origin/master`，並清理已完成之 `feature/fix-issue-7` 本地與遠端分支。
結果：
- 上游開源貢獻 PR [#35](https://github.com/handydevcom/financier/pull/35) 已成功建立（狀態 `OPEN`，僅異動 2 個目標檔案）。
- 個人 `master` 已整合 Issue #7 修復、單元測試與 QA 防護腳本，工作分支恢復乾淨（僅保留 `master` 與待上游審核之 `fix-issue-7`）。
問題：無
處置：無
後續：推進第 2 站「補強 Issue #25 Dropbox 憑證序列化」（將 `Dropbox.java` 改為 `DbxCredential.Writer` / `Reader` JSON 存取）。

## 2026-12-03：補強 Issue #25 Dropbox 憑證 `DbxCredential` JSON 序列化與單元測試

環境：本地開發環境（macOS，分支 `feature/fix-dropbox-credential`）與 GitHub Actions `ubuntu-latest` 待驗證
目的：消除 `Dropbox.java` 依賴 `token.length() < 50` 猜測 Refresh Token 類型的潛在誤判風險，改用官方 `DbxCredential.Writer` / `Reader` 存取完整 JSON 憑證並保留舊版純文字長效 Token 相容。
操作：
- 從 `master` 建立開發分支 `feature/fix-dropbox-credential`，並更新 `TODO.md` 標註進行中子項。
- 修改 `app/src/main/java/com/handydev/financier/export/dropbox/Dropbox.java`：於 `completeAuth()` 對含 `refreshToken` 之憑證改用 `DbxCredential.Writer.writeToString(credential)` 持久化；於 `buildCredentialFromToken()` 對 JSON 字串改用 `DbxCredential.Reader.readFully()` 完整還原（損毀 JSON 安全回傳 `null` 轉為 `dropbox_auth_error`），非 JSON 字串則以 `new DbxCredential(trimmed)` 相容舊版長效 Token。
- 更新 `app/src/test/java/com/handydev/financier/export/dropbox/DropboxTest.java`（8 個 AAA 測試案例，新增 >50 字元長 `refreshToken` 之 JSON 往返驗證、舊版純文字無過期時間驗證，以及空白／損毀 JSON 防護驗證）。
- 升級 `scripts/qa/qa_dropbox_auth.sh` 驗證 `Writer` / `Reader` 使用並禁止 `length() < 50` 寫法回歸，同步更新 `docs/deployment/runbook.md`。
- 執行全套 `scripts/qa/*.sh` 與 `.agents/scripts/` 6 支自動化門禁腳本。
結果：
- 本機 `qa_dropbox_auth.sh`、`qa_github_actions_apk_workflow.sh` 與 `qa_google_drive_folder_reuse.sh` 全數以 exit code 0 通過。
- 6 支 Antigravity Stop Hooks 全數通過。
- 推送 commit `5ea9743` 觸發 GitHub Actions run `47140933086`（`https://github.com/sakanamax/financier/actions/runs/47140933086`）：歷時 2m12s **全專案 278 個單元測試（含 8 項 Dropbox 憑證與錯誤處理測試）100% 一次通過**，並順利完成 `Build Debug APK` 與 `Upload Debug APK Artifact`。
問題：無
處置：無
後續：
- 確認 GitHub Actions 278 個單元測試綠燈後合併回個人 `master`。
- 從 `upstream/master` 切出純英文分支 `fix-dropbox-credential` 提交開源補強 PR 回 `handydevcom/financier`。

## 2026-12-03：Issue #25 Dropbox 憑證補強結案合併回 `master` 並提交上游 PR #36

環境：本地開發環境（macOS）與 GitHub 遠端（`origin` / `upstream`）
目的：將通過 278 項單元測試驗證的 Dropbox `DbxCredential` JSON 序列化補強依雙軌策略送出純英文 PR 至上游，並快轉合併回個人主線 `master` 結案。
操作：
- 透過獨立 `git worktree` 自 `upstream/master`（`c96c6d1`）建立純淨分支 `fix-dropbox-credential`。
- 寫入純英文版 `Dropbox.java` 與 `DropboxTest.java`，以腳本確認 0 非 ASCII 字元且無混入個人 CI 或門禁設定，提交 commit `71d32d8` 並推送至 `origin/fix-dropbox-credential`。
- 透過 `gh pr create` 向上游建立 Pull Request [#36](https://github.com/handydevcom/financier/pull/36)，並移除暫存 worktree。
- 依 `specs/todo-spec.md` 從 `TODO.md` 移除已結案之 Dropbox 憑證序列化任務、將下一站「實機驗證與非官方測試版 APK 發布評估」移至 `## 進行中`，並於 `docs/upstream-issues-backlog.md` 標記 `[x]` 與補上結案說明。
- 將 `feature/fix-dropbox-credential` 快轉合併回個人 `master`、推送 `origin/master`，並清理已完成之 `feature/fix-dropbox-credential` 遠端與本地分支。
結果：
- 上游開源貢獻 PR [#36](https://github.com/handydevcom/financier/pull/36) 已成功建立（狀態 `OPEN`，僅異動 2 個目標檔案）。
- 個人 `master` 已整合 Issue #7 與 Issue #25 雙重修復及全套 278 項單元測試防護。
問題：無
處置：無
後續：推進第 3 站「實機驗證與非官方測試版 APK 發布評估」（下載最新 APK 實機測試 Dropbox 授權備份與還原，並評估個人固定簽章 Keystore 與個人 Fork Release）。

## 2026-12-03：建立個人固定簽章 Keystore、設定 GitHub Secrets 與升級簽章打包工作流

環境：本地開發環境（macOS OpenSSL 4.1.0，分支 `feature/setup-signing-keystore`）與 GitHub Actions Secrets（`sakanamax/financier`）
目的：在不於本機安裝 JDK 的前提下，產生個人固定簽章金鑰庫並串接 GitHub Actions 自動建置 `untiedRelease` 正式簽章 APK，支援測試機與日後版本免卸載覆蓋升級及個人 GCP Google Drive OAuth 登記。
操作：
- 建立 `feature/setup-signing-keystore` 分支，並更新 `TODO.md` 與 `docs/github-actions-setup.md` 將固定簽章配置列為進行中第一子項。
- 透過 OpenSSL 4.1.0 於本機產生 RSA 2048-bit（效期 25 年）之 PKCS#12 金鑰庫 `Keys/Signing.keystore`（別名 `financier-personal`，權限 `0600`）與隨機 32 字元密碼檔 `Keys/financier.properties`（`storeFile=../Keys/Signing.keystore`，權限 `0600`），全程未印出任何密碼內容。
- 驗證公開憑證指紋：
  - `SHA-1`：`14:9F:D9:9B:A0:32:12:D6:F7:CB:1C:4D:F9:92:CD:44:84:63:03:45`
  - `SHA-256`：`B1:80:8E:01:96:66:95:28:86:4A:0A:6F:D6:F1:25:1D:1D:69:2A:73:89:90:6E:31:70:ED:40:E5:F2:DF:DD:77`
- 以 `git check-ignore -v` 確認兩項敏感檔案皆受 `.gitignore` 保護，並透過 `gh secret set --repo sakanamax/financier` 寫入 `SIGNING_KEYSTORE_BASE64`、`SIGNING_KEY_ALIAS`、`SIGNING_STORE_PASSWORD`、`SIGNING_KEY_PASSWORD`。
- 更新 `.github/workflows/android-build.yml` 新增條件式 `Build Signed Release APK` 步驟（執行 `./gradlew assembleUntiedRelease`、以 `keytool -printcert` 驗證 APK 憑證指紋，並於上傳產物前執行 `rm -rf Keys` 清除暫存金鑰），同步更新 `scripts/qa/qa_github_actions_apk_workflow.sh`。
- 依 `specs/keepass-spec.md` 將實際建立之 `Keys/Signing.keystore` 與 `Keys/financier.properties` 移入 `README.md` 與 `docs/deployment/runbook.md` 的「🔐 需要備份的檔案（不進 git）」主表格。
結果：
- 本機金鑰檔與 GitHub Secrets 皆已就緒，全套 QA 腳本與 6 支 Antigravity Stop Hooks 驗證通過。
- 推送 commit `e290272` 觸發 GitHub Actions run `47144895193`（`https://github.com/sakanamax/financier/actions/runs/47144895193`）：歷時 3m23s 全套 278 個單元測試通過、成功建置 `untiedDebug` 與固定簽章版 `untiedRelease` APK，並透過 `keytool -printcert -jarfile app/build/outputs/apk/untied/release/Financier.apk` 驗證內嵌簽章憑證為 `CN=Max Huang (Personal Fork)` 且 `SHA1` / `SHA256` 與本機完全一致。
問題：無
處置：無
後續：
- 提醒使用者將本機 `Keys/Signing.keystore`（附件）與 `Keys/financier.properties`（備註欄 + 自訂保護欄位）備份至 KeePassXC。
- 待雲端 CI 產出 `untied/release/Financier.apk` 後合併回 `master`，供使用者下載至獨立測試機實測。

## 2026-12-04：固定簽章打包工作流快轉合併回 `master` 並登記下次提醒事項

環境：本地開發環境（macOS）與 GitHub 遠端（`origin`）
目的：將通過驗證之 `feature/setup-signing-keystore` 快轉合併回個人主線 `master`、清理臨時分支，並將 KeePassXC 手動備份與獨立測試機安裝驗證列為 `TODO.md` 置頂提醒項目。
操作：
- 於 `TODO.md` 與 `docs/github-actions-setup.md` 將「備份 `Keys/Signing.keystore` 與 `Keys/financier.properties` 至 KeePassXC」及「下載 `untied/release/Financier.apk` 至獨立測試機驗證」明確列為置頂待辦子項，確保下次開啟對話即自動提醒。
- 執行 6 支 Antigravity Stop Hooks 驗證通過後提交紀錄。
- 執行 `git checkout master && git merge --ff-only feature/setup-signing-keystore`，推送至 `origin/master`，並刪除遠端與本地之 `feature/setup-signing-keystore` 分支。
結果：
- 個人 `master` 已具備自動產出固定簽章版 `untied/release/Financier.apk` 之完整能力，分支狀態乾淨。
問題：無
處置：無
後續：下次對話優先提醒完成本機 KeePassXC 備份，並下載 `untied/release/Financier.apk` 至獨立測試機實測啟動與 Dropbox 備份還原。

## 2026-12-14：補齊上游 Issue #33 CSV 匯出空白檔回歸測試並準備開源 PR

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` 待驗證
目的：針對上游 Issue #33（`Empty CSV export`）補齊未分類交易匯出單元測試與靜態回歸 QA 腳本，經雲端 CI 驗證後自 `upstream/master` 切出純英文分支回饋開源社群。
操作：
- 盤點確認上游 Issue #33 完整故障鏈：`DatabaseAdapter.allCategoriesMap` 遺漏 `NO_CATEGORY` / `SPLIT_CATEGORY`、`CategoryTree.createFromCache` 破壞父子分類結構、以及 `CsvExport.getCategoryById` 對 `null` 解參考拋出 NPE 並遭 `ImportExportAsyncTask` 靜默吞掉，導致產出空白 `.csv` 檔。
- 更新 `TODO.md` 與 `docs/upstream-issues-backlog.md` 登錄 Issue #33 任務與根因說明。
- 於 `app/src/test/java/com/handydev/financier/export/CsvExportTest.java` 新增 `should_export_uncategorized_transaction_with_header_without_empty_output` AAA 回歸測試。
- 新增 `scripts/qa/qa_csv_export_category_guard.sh` 並同步更新 `docs/deployment/runbook.md`。
- 執行全套 `scripts/qa/*.sh` 與 6 支 Antigravity Stop Hooks 驗證。
結果：
- 本機 4 支 QA 腳本與 6 支 Stop Hooks 全數通過。
- 推送 commit `62e8ea5` 觸發 GitHub Actions run `49306101890`（`https://github.com/sakanamax/financier/actions/runs/49306101890`）：全套 **279 項單元測試 100% 通過**，並順利產出固定簽章版 `untied/release/Financier.apk`。
- 透過獨立 `git worktree` 自 `upstream/master`（`c96c6d1`）建立純英文分支 `fix-issue-33`（一併補上上游 `allCategoriesTree` 漏呼叫 `updateCategoriesCache(false)` 之冷啟動空快取修正，確認 4 個異動檔 0 非 ASCII 字元），提交 commit `49c54af` 並向上游送出開源貢獻 PR [#37](https://github.com/handydevcom/financier/pull/37)。
問題：監看 `gh run watch` 期間曾遭遇一次短暫 TCP `connection reset by peer`，重新執行 `gh run view 49306101890` 即確認雲端執行結果為 `success`。
處置：依 `specs/todo-spec.md` 將 Issue #33 從 `TODO.md` 移除、於 `docs/upstream-issues-backlog.md` 標記 `[x]` 結案，並移除暫存 worktree。
後續：視當日可用時間決定是否繼續處理開源貢獻 Issue #29（UI 與 Toast 淺底白字問題），或待下次進行 KeePassXC 備份與獨立測試機驗證。

## 2026-12-14：修復上游 Issue #29 Toast 與淺色底畫面文字對比度不足問題

環境：本地開發環境（macOS）與 GitHub Actions `ubuntu-latest` 待驗證
目的：解決上游 Issue #29（`Toast texts unreadable` 及淺米白底色畫面出現白字無法閱讀問題），透過 Robolectric 驗證 WCAG AA（`>= 4.5:1`）文字對比度並送出開源 PR。
操作：
- 於 `UiUtils.java` 新增 `toastContext()` 與 `makeToast()`：針對 API 28+ 依系統日夜模式自動包覆 `Theme_DeviceDefault_Light` 或 `Theme_DeviceDefault`（同時以傳入之 Activity Context 解析多語系字串），並將全專案 28 個檔案的 `Toast.makeText` 統一改由 `UiUtils.makeToast` 建立。
- 更新 `NodeInflater.kt` 與 `ActivityLayout.kt`：當 `darkUI = true`（淺米白底色篩選對話框）時，同步將值欄位 `R.id.data` 與自動完成輸入框 `R.id.autocomplete_filter`（含 hint）設為深棕色 `@color/main_text_color`（`#7e442e`），且不影響深色背景交易畫面（`darkUI = false`）。
- 補齊 `calculator.xml`（運算子 `R.id.op`）與 `recur_every_x_day.xml`、`recur_exactly_n_times.xml`、`recur_semi_monthly.xml`、`recur_weekly.xml` 的 `@color/main_text_color` 文字與控制項著色設定。
- 新增 `UiThemeContrastTest.java`（4 項 Robolectric WCAG AA 對比度測試）與 `scripts/qa/qa_ui_text_contrast_issue29.sh`，同步更新 `TODO.md`、`docs/upstream-issues-backlog.md` 與 `docs/deployment/runbook.md`。
結果：
- 本機 5 支 QA 腳本與 6 支 Antigravity Stop Hooks 全數通過。
- 首次推送 commit `81f6d3c` 觸發 GitHub Actions run `49313471343`：**282 / 283 項單元測試通過**（日間 Toast 對比度、篩選器 `darkUI` 與全部淺色底 XML Layout 對比度測試皆一次通過），僅 `toastContext_resolvesLightHighContrastText_whenSystemIsInDarkMode` 失敗 1 例。
問題：
- `UiUtils.toastContext(context)` 初版從 `base`（即單例 `applicationContext`）而非呼叫端 `context` 讀取 `Configuration.uiMode`，當系統動態切換至深色模式（或測試傳入深色組態 Context）時，`applicationContext` 仍維持啟動時的淺色組態而誤選淺色主題。
處置：
- 修正 `UiUtils.toastContext(context)` 改由呼叫端 `context.getResources().getConfiguration().uiMode` 讀取即時日夜模式，並包覆明確的 `Theme_Material` / `Theme_Material_Light`，重新提交 commit `cce7833` 推送驗證。
- 觸發 GitHub Actions run `49314933454`（`https://github.com/sakanamax/financier/actions/runs/49314933454`）：**全套 283 / 283 項單元測試（含 4 項 Robolectric WCAG AA `>= 4.5:1` 對比度驗證）100% 通過**，並順利產出固定簽章版 `untied/release/Financier.apk`。
- 透過獨立 `git worktree` 自 `upstream/master`（`c96c6d1`）建立純英文分支 `fix-issue-29`（確認 35 個異動檔 0 非 ASCII 字元且無混入個人 CI 或門禁設定），提交 commit `121dd87` 並向上游送出開源貢獻 PR [#38](https://github.com/handydevcom/financier/pull/38)，隨後移除暫存 worktree 並於 `TODO.md` 與 `docs/upstream-issues-backlog.md` 結案。
後續：下次對話優先提醒完成本機 KeePassXC 金鑰備份，並下載最新固定簽章版 `untied/release/Financier.apk`（已整合 Issue #7、Issue #25、Issue #33 與 Issue #29 全數修復）至獨立測試手機實測。

## 2026-12-15：回修母庫 `sakana_lab` Git 門禁 `v1.3.7` 並同步回 `financier`

環境：本地開發環境（macOS，母庫 `/Users/max/Downloads/GitLab/sakana_lab` 與本專案 `/Users/max/Downloads/Github/financier`）
目的：修補 `check_git_command.py` 在複合串接指令（`&&` / `;`）下的提前 `return` 短路漏洞與 `always-proceed` 靜默放行問題，補齊單人／團隊 Commit 規範與 AGY Goal `auto` 模式建議，並將母庫最新版同步回 `financier`。
操作：
- 於母庫更新 `specs/git-commit-spec.md`（及鏡像 `.agents/rules/git-commit-spec.md`）、`specs/git-team-commit-spec.md` 與 `specs/antigravity-goal-spec.md`。
- 升級母庫 Antigravity `check_git_command.py` 至 `v1.2.0`（範本 `v1.3.7`）與 Codex `check_git_command.py` 至 `v1.1.0`（範本 `v1.2.2`）：導入 `shlex` 子句解析、硬性 `deny`/`block` 優先執行（敏感檔含 `.keystore`、50/72 格式、禁止複合寫入串接、未授權 Force Push）、支援 `/goal` 與 `goal-spec` 跨回合自動提交，並將人工授權點升級為 `force_ask`。
- 執行 `ruff check` 與 12 項離線情境測試全數通過後，於母庫提交 commit `81bf78b`。
- 使用不含 `--delete` 之 `rsync -a --exclude '__pycache__'` 將母庫 `specs/` 與 `agent_templates/antigravity/` 同步回 `financier`，更新 `specs/.upstream-sync.json`（基準 `81bf78b`、日期 `2026-12-15`、Antigravity `1.3.7`）並回寫登記母庫 `DOWNSTREAM_PROJECTS.md`。
- 依 `specs/todo-spec.md` 於 `docs/sakana-lab-hook-fix-plan.md` 標記 `[x]` 結案，並從 `TODO.md` 移除已完成母項。
結果：
- `financier` 現已升級至 Antigravity `1.3.7` 門禁與最新 25 份 `specs/` 規範。
- 全套 5 支專案靜態 QA 腳本、6 支 Stop Hooks 與新版 `check_git_command.py v1.2.0` 離線驗證全數通過。
問題：無
處置：無
後續：視需求提交本次同步變更，並推進 KeePassXC 備份、測試機 APK 實測或 Remote Agent 雲端開源貢獻試跑（Issue #19 / #30）。

## 2026-12-19：修復上游 Issue #19 未指派分類清單屬性交易編輯閃退問題

環境：Antigravity Remote Agent 雲端開發環境（Ubuntu 24.04）與個人倉庫 GitHub Actions `ubuntu-latest`
目的：修復上游 `handydevcom/financier` Issue #19（`App crashes when trying to edit a transaction with an unassigned category list-attribute`），補齊 AAA 結構之 Robolectric 回歸單元測試與靜態回歸 QA 腳本，並於 `feature/fix-issue-19` 分支觸發 GitHub Actions 全套單元測試驗證。
操作：
- 自 `master` 切出功能分支 `feature/fix-issue-19`。
- 盤點確認根因：`ListAttributeView.value()` 於未選取清單項目時回傳 `null`，寫入 `transaction_attribute.value` 為 SQLite `NULL`；上游將 `DatabaseAdapter` 轉寫為 Kotlin 後，`getAllAttributesForTransaction` 將 `c.getString()` 回傳的 `null` 直接塞入非空 `HashMap<Long, String>` 引發 `NullPointerException`。
- 更新 `DatabaseAdapter.kt`：於 `getAllAttributesForTransaction` 與 `getSystemAttributesForTransaction` 加上 `value != null` 空值防護（相容既有含 `NULL` 列之資料庫與備份檔），並於雙重載 `insertAttributes` 過濾 `null` 屬性值及支援拆帳 `Map<Long, String?>?`。
- 更新 `CategorySelector.kt`：於 `attributes` 收集 UI 屬性時略過 `ta.value == null` 之未指派項目。
- 新增 `UnassignedCategoryAttributeTest.java`（4 項 AAA Robolectric 單元測試，涵蓋 `TransactionActivity` 編輯重現、既有 SQLite `NULL` 列向後相容、預設值／未指派混合收集與拆帳空值過濾）及 `scripts/qa/qa_unassigned_category_attribute_issue19.sh`。
- 更新 `TODO.md`、`docs/upstream-issues-backlog.md` 與 `docs/deployment/runbook.md`，並執行全套 `scripts/qa/*.sh` 與單元測試驗證。
結果：
- 本機全套 6 支 `scripts/qa/*.sh` 靜態回歸 QA 腳本與 Robolectric 單元測試全數通過，推送 `feature/fix-issue-19`（`1143597`）後觸發 GitHub Actions Run `50478170007`（`https://github.com/sakanamax/financier/actions/runs/50478170007`）全部通過（`success`，含 4 項新增測試共 287 項單元測試全綠）。
- 經本機 Code Review 確認無邏輯缺陷後快轉合併回個人 `master`，並透過獨立 `git worktree` 自 `upstream/master`（`c96c6d1`）建立純英文分支 `fix-issue-19`（`62fa0a2`，確認 3 個異動檔 0 非 ASCII 字元），向上游送出開源貢獻 PR [#39](https://github.com/handydevcom/financier/pull/39) 並完成結案。
問題：雲端 VM 預設 `JAVA_HOME` 為 OpenJDK 21，直接啟動 Gradle 8.0 會遭遇 `Unsupported class file major version 65`。
處置：於雲端 VM 安裝並指定 `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64` 對齊 CI JDK 17 環境完成本地單元測試預檢，再推送至 GitHub Actions 驗證全套測試；確認綠燈後完成雙軌合回與上游 PR 提交並清理暫存 worktree 與功能分支。
後續：推進 `TODO.md` 剩餘待辦（KeePassXC 備份與獨立測試機實測固定簽章版 `untied/release/Financier.apk`），或挑選下一個上游 Issue（如 Issue #30）繼續練習 Remote Agent / `/automation`。
