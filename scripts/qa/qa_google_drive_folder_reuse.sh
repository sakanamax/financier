#!/bin/sh
# ==========================================
# Google Drive 備份資料夾重用邏輯驗證腳本（Issue #7）
# ==========================================
# 目的：驗證 DriveExtensions.kt 正確遍歷 folderList.files、過濾 trashed = false，且不再誤對 FileList Map 迴圈或誤取 getFirst()
# 原因：防止 Issue #7（每次備份皆在 Google Drive 重複建立同名資料夾，或將備份誤傳入垃圾桶）在本機修改時發生回歸
# 注意：本腳本僅做靜態程式碼結構與單元測試存在性檢查，不讀取任何 OAuth 憑證或存取外部雲端 API

. "$(dirname "$0")/common.sh"

echo "🚀 QA Google Drive Folder Reuse (Issue #7)"

# ── 1. 前置條件檢查：確認目標原始碼與測試檔存在 ──
EXT_FILE="app/src/googleplay/java/com/handydev/financier/googledrive/DriveExtensions.kt"
TEST_FILE="app/src/testGoogleplay/java/com/handydev/main/googledrive/DriveExtensionsTest.kt"

if [ ! -f "$EXT_FILE" ]; then
  echo "❌ 前置條件不滿足：找不到 $EXT_FILE"
  exit 1
fi

if [ ! -f "$TEST_FILE" ]; then
  echo "❌ 前置條件不滿足：找不到單元測試 $TEST_FILE"
  exit 1
fi

# ── 2. 驗證已移除錯誤的 FileList Map 迴圈與 getFirst() 誤用（排除註解行） ──
CODE_LINES=$(grep -v '^[[:space:]]*//' "$EXT_FILE")

HAS_BROKEN_LOOP=$(printf '%s\n' "$CODE_LINES" | grep -c "for *(folder in folderList)")
assert_true "$([ "$HAS_BROKEN_LOOP" -eq 0 ] && echo 'true' || echo 'false')" "已移除錯誤的 for (folder in folderList) Map 迭代寫法"

HAS_BROKEN_FIRST=$(printf '%s\n' "$CODE_LINES" | grep -c "folderList\.getFirst()")
assert_true "$([ "$HAS_BROKEN_FIRST" -eq 0 ] && echo 'true' || echo 'false')" "已移除誤取首筆資料夾的 folderList.getFirst() 呼叫"

# ── 3. 驗證正確讀取 files 清單並過濾垃圾桶資料夾 ──
HAS_FILES_LOOKUP=$(printf '%s\n' "$CODE_LINES" | grep -c "getAppFolder()\.files")
assert_true "$([ "$HAS_FILES_LOOKUP" -gt 0 ] && echo 'true' || echo 'false')" "fetchOrCreateAppFolder 已正確查詢 getAppFolder().files"

HAS_TRASHED_FILTER=$(printf '%s\n' "$CODE_LINES" | grep -c "trashed = false")
assert_true "$([ "$HAS_TRASHED_FILTER" -gt 0 ] && echo 'true' || echo 'false')" "getAppFolder 已加上 trashed = false 排除垃圾桶資料夾"

echo "🎉 QA passed"
exit 0
