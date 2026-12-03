#!/bin/sh
# ==========================================
# Dropbox PKCE 認證與 DbxCredential 序列化驗證腳本
# ==========================================
# 目的：驗證 Dropbox.java 採用 startOAuth2PKCE、APP_KEY 非空，且透過官方 DbxCredential.Writer / Reader 存取憑證而非猜測字串長度
# 原因：升級 Dropbox SDK v5 後，必須完整持久化 JSON 憑證（含 refresh_token）才能避免長 refresh_token 被誤判為無效 access_token
# 注意：僅檢查設定存在性與程式碼結構，不印出完整金鑰字串至終端機輸出

. "$(dirname "$0")/common.sh"

echo "🚀 QA Dropbox PKCE Auth & Credential Serialization"

# ── 1. 前置條件檢查：確認目標原始碼存在 ──
FILE="app/src/main/java/com/handydev/financier/export/dropbox/Dropbox.java"
if [ ! -f "$FILE" ]; then
  echo "❌ 前置條件不滿足：找不到 $FILE"
  exit 1
fi

CODE_LINES=$(grep -v '^[[:space:]]*//' "$FILE")

# ── 2. 驗證 PKCE 授權呼叫與 APP_KEY 非空設定 ──
HAS_PKCE=$(printf '%s\n' "$CODE_LINES" | grep -c "startOAuth2PKCE")
assert_true "$([ "$HAS_PKCE" -gt 0 ] && echo 'true' || echo 'false')" "Dropbox 已正確配置 startOAuth2PKCE"

HAS_APP_KEY=$(printf '%s\n' "$CODE_LINES" | grep -c 'APP_KEY = "[^"]')
assert_true "$([ "$HAS_APP_KEY" -gt 0 ] && echo 'true' || echo 'false')" "Dropbox APP_KEY 已設定且未留白"

# ── 3. 驗證採用官方 DbxCredential JSON 序列化且已移除長度閾值猜測 ──
HAS_WRITER=$(printf '%s\n' "$CODE_LINES" | grep -c "DbxCredential\.Writer\.writeToString")
assert_true "$([ "$HAS_WRITER" -gt 0 ] && echo 'true' || echo 'false')" "completeAuth 已使用 DbxCredential.Writer.writeToString 序列化憑證"

HAS_READER=$(printf '%s\n' "$CODE_LINES" | grep -c "DbxCredential\.Reader\.readFully")
assert_true "$([ "$HAS_READER" -gt 0 ] && echo 'true' || echo 'false')" "buildCredentialFromToken 已使用 DbxCredential.Reader.readFully 還原憑證"

HAS_LENGTH_HEURISTIC=$(printf '%s\n' "$CODE_LINES" | grep -c "length() *< *50")
assert_true "$([ "$HAS_LENGTH_HEURISTIC" -eq 0 ] && echo 'true' || echo 'false')" "已移除不穩定的 token.length() < 50 長度猜測邏輯"

echo "🎉 QA passed"
exit 0
