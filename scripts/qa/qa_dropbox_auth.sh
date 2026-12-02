#!/bin/sh
# ==========================================
# Dropbox PKCE 認證與 APP_KEY 設定驗證腳本
# ==========================================
# 目的：驗證 Dropbox.java 正確採用 startOAuth2PKCE 認證流程且 APP_KEY 已設定未留白
# 原因：升級 Dropbox SDK v5 後舊版隱式授權已停用，必須透過 PKCE 才能完成 OAuth 登入同步
# 注意：僅檢查設定存在性與非空狀態，不印出完整金鑰字串至終端機輸出

. "$(dirname "$0")/common.sh"

echo "🚀 QA Dropbox PKCE Auth Config"

# ── 1. 前置條件檢查：確認目標原始碼存在 ──
FILE="app/src/main/java/com/handydev/financier/export/dropbox/Dropbox.java"
if [ ! -f "$FILE" ]; then
  echo "❌ 前置條件不滿足：找不到 $FILE"
  exit 1
fi

# ── 2. 驗證 PKCE 授權呼叫與 APP_KEY 非空設定 ──
HAS_PKCE=$(grep -c "startOAuth2PKCE" "$FILE")
assert_true "$([ "$HAS_PKCE" -gt 0 ] && echo 'true' || echo 'false')" "Dropbox 已正確配置 startOAuth2PKCE"

HAS_APP_KEY=$(grep -c 'APP_KEY = "[^"]' "$FILE")
assert_true "$([ "$HAS_APP_KEY" -gt 0 ] && echo 'true' || echo 'false')" "Dropbox APP_KEY 已設定且未留白"

echo "🎉 QA passed"
exit 0
