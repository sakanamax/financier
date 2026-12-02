#!/bin/sh
# ==========================================
# GitHub Actions APK 雲端打包工作流契約驗證腳本
# ==========================================
# 目的：驗證 .github/workflows/android-build.yml 維持正確的觸發分支、JDK 版本、Gradle 指令與 Artifact 名稱
# 原因：本專案採全雲端化打包策略，若工作流指令或 Artifact 契約被誤改，將導致測試 APK 無法產出或下載指令失效
# 注意：本腳本僅做靜態設定契約檢查，不涉及 GitHub Token 或遠端 API 呼叫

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

# ── 3. 驗證單元測試、打包指令與產出物上傳契約 ──
HAS_UNIT_TEST=$(grep -c "./gradlew testUntiedDebugUnitTest" "$WORKFLOW")
assert_true "$([ "$HAS_UNIT_TEST" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 執行 testUntiedDebugUnitTest 單元測試"

HAS_UNTIED_BUILD=$(grep -c "./gradlew assembleUntiedDebug" "$WORKFLOW")
assert_true "$([ "$HAS_UNTIED_BUILD" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 執行 assembleUntiedDebug"

HAS_ARTIFACT_NAME=$(grep -c "name: financier-debug-apks" "$WORKFLOW")
assert_true "$([ "$HAS_ARTIFACT_NAME" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 使用固定 artifact 名稱 financier-debug-apks"

HAS_APK_PATH=$(grep -c "app/build/outputs/apk/\\*\\*/\\*.apk" "$WORKFLOW")
assert_true "$([ "$HAS_APK_PATH" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 上傳 app/build/outputs/apk/**/*.apk"

echo "🎉 QA passed"
exit 0
