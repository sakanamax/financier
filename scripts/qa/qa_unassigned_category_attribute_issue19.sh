#!/bin/sh
# ==========================================
# 未指派分類清單屬性空值閃退防護驗證腳本（Issue #19）
# ==========================================
# 目的：驗證 DatabaseAdapter.kt 與 CategorySelector.kt 對未指派清單屬性（null / SQLite NULL）具備讀寫雙向防呆，且附有完整回歸測試
# 原因：防止編輯或複製含有未選取清單屬性之交易時，因 SQLite NULL 寫入 Kotlin 非空 Map<Long, String> 而觸發 NullPointerException 閃退
# 注意：本腳本僅執行原始碼靜態結構檢查，不存取任何使用者真實帳務資料庫或機密設定

. "$(dirname "$0")/common.sh"

echo "🚀 QA Unassigned Category List-Attribute Guard (Issue #19)"

# ── 1. 前置條件檢查：確認目標原始碼與單元測試檔存在 ──
DB_FILE="app/src/main/java/com/handydev/financier/db/DatabaseAdapter.kt"
SELECTOR_FILE="app/src/main/java/com/handydev/financier/activity/CategorySelector.kt"
ATTR_VIEW_FILE="app/src/main/java/com/handydev/financier/view/AttributeView.java"
TEST_FILE="app/src/test/java/com/handydev/financier/activity/UnassignedCategoryAttributeTest.java"

for f in "$DB_FILE" "$SELECTOR_FILE" "$ATTR_VIEW_FILE" "$TEST_FILE"; do
  if [ ! -f "$f" ]; then
    echo "❌ 前置條件不滿足：找不到 $f"
    exit 1
  fi
done

DB_CODE=$(grep -v '^[[:space:]]*//' "$DB_FILE")
SELECTOR_CODE=$(grep -v '^[[:space:]]*//' "$SELECTOR_FILE")

# ── 2. 驗證 DatabaseAdapter.getAllAttributesForTransaction 讀取 SQLite NULL 空值防護 ──
GET_ATTR_BLOCK=$(printf '%s\n' "$DB_CODE" | awk '/fun getAllAttributesForTransaction\(/,/fun getSystemAttributesForTransaction\(/')
HAS_READ_NULL_GUARD=$(printf '%s\n' "$GET_ATTR_BLOCK" | grep -c "if (value != null)")
assert_true "$([ "$HAS_READ_NULL_GUARD" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.getAllAttributesForTransaction 已具備 value != null 防呆"

# ── 3. 驗證 DatabaseAdapter.getSystemAttributesForTransaction 讀取空值防護 ──
GET_SYS_ATTR_BLOCK=$(printf '%s\n' "$DB_CODE" | awk '/fun getSystemAttributesForTransaction\(/,/fun clearSelectedTransactions\(/')
HAS_SYS_NULL_GUARD=$(printf '%s\n' "$GET_SYS_ATTR_BLOCK" | grep -c "systemAttribute != null && value != null")
assert_true "$([ "$HAS_SYS_NULL_GUARD" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.getSystemAttributesForTransaction 已具備空值防呆"

# ── 4. 驗證 DatabaseAdapter.insertAttributes 寫入與拆帳 Map 空值過濾 ──
INSERT_ATTR_BLOCK=$(printf '%s\n' "$DB_CODE" | awk '/private fun insertAttributes\(/,/private fun insertSplits\(/')
HAS_WRITE_NULL_GUARD=$(printf '%s\n' "$INSERT_ATTR_BLOCK" | grep -c "if (a\.value != null)")
assert_true "$([ "$HAS_WRITE_NULL_GUARD" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.insertAttributes 已過濾 a.value == null 之未指派屬性"

HAS_SPLIT_NULLABLE_MAP=$(printf '%s\n' "$INSERT_ATTR_BLOCK" | grep -c "categoryAttributes: Map<Long, String?>?")
assert_true "$([ "$HAS_SPLIT_NULLABLE_MAP" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.insertAttributes 拆帳重載已支援 Map<Long, String?>? 空值防護"

# ── 5. 驗證 CategorySelector.attributes 略過未選取之 null 屬性 ──
SELECTOR_ATTR_BLOCK=$(printf '%s\n' "$SELECTOR_CODE" | awk '/val attributes: MutableList<TransactionAttribute>/,/fun addAttributes\(/')
HAS_SELECTOR_GUARD=$(printf '%s\n' "$SELECTOR_ATTR_BLOCK" | grep -c "if (ta\.value != null)")
assert_true "$([ "$HAS_SELECTOR_GUARD" -gt 0 ] && echo 'true' || echo 'false')" "CategorySelector.attributes 已略過 ta.value == null 之未指派清單屬性"

# ── 6. 驗證 AAA Robolectric 回歸單元測試存在 ──
HAS_ACTIVITY_REPRO_TEST=$(grep -c "editingTransactionWithUnassignedListAttribute_opensTransactionActivityWithoutCrash" "$TEST_FILE")
assert_true "$([ "$HAS_ACTIVITY_REPRO_TEST" -gt 0 ] && echo 'true' || echo 'false')" "UnassignedCategoryAttributeTest 已包含 TransactionActivity 編輯不閃退回歸測試"

HAS_LEGACY_NULL_TEST=$(grep -c "getAllAttributesForTransaction_skipsNullValuesFromLegacySqliteRows_withoutThrowingNpe" "$TEST_FILE")
assert_true "$([ "$HAS_LEGACY_NULL_TEST" -gt 0 ] && echo 'true' || echo 'false')" "UnassignedCategoryAttributeTest 已包含既有資料庫 SQLite NULL 相容回歸測試"

echo "🎉 QA passed"
exit 0
