#!/bin/sh
# ==========================================
# GitHub Actions APK 雲端打包工作流契約驗證腳本
# ==========================================
# 目的：驗證 .github/workflows/android-build.yml 維持正確的觸發分支、JDK 版本、測試與簽章打包指令及 Artifact 名稱
# 原因：本專案採全雲端化打包策略，若工作流指令或簽章注入契約被誤改，將導致測試／固定簽章 APK 無法產出或下載指令失效
# 注意：本腳本僅做靜態設定契約檢查，不讀取任何機密金鑰值或遠端 API

. "$(dirname "$0")/common.sh"

echo "🚀 QA GitHub Actions APK Workflow"

# ── 1. 前置條件檢查：確認工作流設定檔存在 ──
WORKFLOW=".github/workflows/android-build.yml"
if [ ! -f "$WORKFLOW" ]; then
  echo "❌ 前置條件不滿足：找不到 $WORKFLOW"
  exit 1
fi

# ── 2. 驗證觸發條件與編譯環境版本 ──
HAS_MASTER_TRIGGER=$(grep -c "\- master" "$WORKFLOW")
assert_true "$([ "$HAS_MASTER_TRIGGER" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 會在 master 分支觸發"

HAS_FEATURE_TRIGGER=$(grep -c "feature/\\*\\*" "$WORKFLOW")
assert_true "$([ "$HAS_FEATURE_TRIGGER" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 會在 feature/** 分支 push 時觸發"

HAS_JDK_17=$(grep -c "java-version: '17'" "$WORKFLOW")
assert_true "$([ "$HAS_JDK_17" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 使用 JDK 17"

# ── 3. 驗證單元測試、Debug/Release 簽章打包與產出物上傳契約 ──
HAS_UNIT_TEST=$(grep -c "./gradlew testUntiedDebugUnitTest" "$WORKFLOW")
assert_true "$([ "$HAS_UNIT_TEST" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 執行 testUntiedDebugUnitTest 單元測試"

HAS_UNTIED_BUILD=$(grep -c "./gradlew assembleUntiedDebug" "$WORKFLOW")
assert_true "$([ "$HAS_UNTIED_BUILD" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 執行 assembleUntiedDebug"

HAS_RELEASE_BUILD=$(grep -c "./gradlew assembleUntiedRelease" "$WORKFLOW")
assert_true "$([ "$HAS_RELEASE_BUILD" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 支援執行 assembleUntiedRelease 產出固定簽章版 APK"

HAS_SIGNING_SECRET=$(grep -c "secrets\.SIGNING_KEYSTORE_BASE64" "$WORKFLOW")
assert_true "$([ "$HAS_SIGNING_SECRET" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 透過 GitHub Secrets 注入 SIGNING_KEYSTORE_BASE64"

HAS_KEYS_CLEANUP=$(grep -c "rm -rf Keys" "$WORKFLOW")
assert_true "$([ "$HAS_KEYS_CLEANUP" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 於簽章打包後立即清除暫存 Keys 目錄"

HAS_ARTIFACT_NAME=$(grep -c "name: financier-debug-apks" "$WORKFLOW")
assert_true "$([ "$HAS_ARTIFACT_NAME" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 使用固定 artifact 名稱 financier-debug-apks"

HAS_APK_PATH=$(grep -c "app/build/outputs/apk/\\*\\*/\\*.apk" "$WORKFLOW")
assert_true "$([ "$HAS_APK_PATH" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 上傳 app/build/outputs/apk/**/*.apk"

echo "🎉 QA passed"
exit 0
