#!/bin/sh
# ==========================================
# CSV 匯出分類空值與特殊分類映射防護驗證腳本（Issue #33）
# ==========================================
# 目的：驗證 CsvExport.java 具備 category 空值防呆，且 DatabaseAdapter.kt 的 allCategoriesMap 包含 NO_CATEGORY 與 SPLIT_CATEGORY
# 原因：防止匯出含未分類、轉帳或拆帳交易時拋出 NullPointerException 並遭 ImportExportAsyncTask 靜默吞掉，導致產出空白 CSV 檔
# 注意：本腳本僅執行原始碼靜態結構檢查，不存取任何使用者帳務資料或外部環境

. "$(dirname "$0")/common.sh"

echo "🚀 QA CSV Export Category Guard (Issue #33)"

# ── 1. 前置條件檢查：確認目標原始碼與測試檔存在 ──
CSV_FILE="app/src/main/java/com/handydev/financier/export/csv/CsvExport.java"
DB_FILE="app/src/main/java/com/handydev/financier/db/DatabaseAdapter.kt"
TEST_FILE="app/src/test/java/com/handydev/financier/export/CsvExportTest.java"

for f in "$CSV_FILE" "$DB_FILE" "$TEST_FILE"; do
  if [ ! -f "$f" ]; then
    echo "❌ 前置條件不滿足：找不到 $f"
    exit 1
  fi
done

# ── 2. 驗證 CsvExport.getCategoryById 空值防呆 ──
CSV_CODE=$(grep -v '^[[:space:]]*//' "$CSV_FILE")
HAS_NULL_GUARD=$(printf '%s\n' "$CSV_CODE" | grep -c "category == null || category\.id == 0")
assert_true "$([ "$HAS_NULL_GUARD" -gt 0 ] && echo 'true' || echo 'false')" "CsvExport.getCategoryById 已具備 category == null 空值防呆"

# ── 3. 驗證 DatabaseAdapter.allCategoriesMap 包含系統特殊分類 ──
DB_CODE=$(grep -v '^[[:space:]]*//' "$DB_FILE")
HAS_NO_CAT=$(printf '%s\n' "$DB_CODE" | grep -c "map\[Category\.NO_CATEGORY_ID\] = noCategory()")
assert_true "$([ "$HAS_NO_CAT" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.allCategoriesMap 已包含 NO_CATEGORY"

HAS_SPLIT_CAT=$(printf '%s\n' "$DB_CODE" | grep -c "map\[Category\.SPLIT_CATEGORY_ID\] = splitCategory()")
assert_true "$([ "$HAS_SPLIT_CAT" -gt 0 ] && echo 'true' || echo 'false')" "DatabaseAdapter.allCategoriesMap 已包含 SPLIT_CATEGORY"

# ── 4. 驗證未分類交易匯出回歸測試存在 ──
HAS_UNCATEGORIZED_TEST=$(grep -c "should_export_uncategorized_transaction_with_header_without_empty_output" "$TEST_FILE")
assert_true "$([ "$HAS_UNCATEGORIZED_TEST" -gt 0 ] && echo 'true' || echo 'false')" "CsvExportTest 已包含未分類交易匯出回歸測試"

echo "🎉 QA passed"
exit 0
