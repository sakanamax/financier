#!/bin/sh

# 驗證 GitHub Actions APK workflow 是否符合個人 fork 的雲端打包契約。
# 原因：此 workflow 是目前產出 unofficial test APK 的唯一自動化入口，若 build 指令或 artifact 設定被改壞，實機驗證流程會中斷。

. "$(dirname "$0")/common.sh"

echo "🚀 QA GitHub Actions APK Workflow"

WORKFLOW=".github/workflows/android-build.yml"

if [ ! -f "$WORKFLOW" ]; then
  echo "❌ 找不到 $WORKFLOW"
  exit 1
fi

HAS_FEATURE_TRIGGER=$(grep -c "feature/\\*\\*" "$WORKFLOW")
assert_true "$([ "$HAS_FEATURE_TRIGGER" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 會在 feature/** 分支 push 時觸發"

HAS_JDK_17=$(grep -c "java-version: '17'" "$WORKFLOW")
assert_true "$([ "$HAS_JDK_17" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 使用 JDK 17"

HAS_UNTIED_BUILD=$(grep -c "./gradlew assembleUntiedDebug" "$WORKFLOW")
assert_true "$([ "$HAS_UNTIED_BUILD" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 執行 assembleUntiedDebug"

HAS_ARTIFACT_NAME=$(grep -c "name: financier-debug-apks" "$WORKFLOW")
assert_true "$([ "$HAS_ARTIFACT_NAME" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 使用固定 artifact 名稱 financier-debug-apks"

HAS_APK_PATH=$(grep -c "app/build/outputs/apk/\\*\\*/\\*.apk" "$WORKFLOW")
assert_true "$([ "$HAS_APK_PATH" -gt 0 ] && echo 'true' || echo 'false')" "Workflow 上傳 app/build/outputs/apk/**/*.apk"

echo "🎉 QA passed"
exit 0
