#!/bin/sh
# ==========================================
# Toast 與淺色背景畫面文字對比度回歸驗證腳本（Issue #29）
# ==========================================
# 目的：驗證全專案已改由 UiUtils.makeToast 隔離深色主題對系統 Toast 的污染，且淺色底 Layout 均已明確設定深色高對比文字
# 原因：防止新增或重構程式碼時重新直接使用深色 Activity Context 呼叫 Toast.makeText 或遺漏淺底深色字設定，造成白底白字
# 注意：僅執行原始碼與 XML 資源靜態結構檢查，不涉及任何敏感資料

. "$(dirname "$0")/common.sh"

echo "🚀 QA UI & Toast Text Contrast (Issue #29)"

# ── 1. 前置條件檢查：確認關鍵原始碼、資源檔與單元測試存在 ──
UI_UTILS="app/src/main/java/com/handydev/financier/activity/UiUtils.java"
ACT_LAYOUT="app/src/main/java/com/handydev/financier/activity/ActivityLayout.kt"
CALC_XML="app/src/main/res/layout/calculator.xml"
TEST_FILE="app/src/test/java/com/handydev/financier/activity/UiThemeContrastTest.java"

for f in "$UI_UTILS" "$ACT_LAYOUT" "$CALC_XML" "$TEST_FILE"; do
  if [ ! -f "$f" ]; then
    echo "❌ 前置條件不滿足：找不到 $f"
    exit 1
  fi
done

# ── 2. 驗證全專案非註解程式碼不再於 UiUtils 外直接呼叫 Toast.makeText ──
RAW_TOAST_CALLS=$(grep -rn "Toast\.makeText(" app/src/main/java app/src/googleplay/java app/src/fdroid/java \
  | grep -v "UiUtils\.java:" \
  | grep -v ":[[:space:]]*//" \
  | wc -l | tr -d ' ')
assert_true "$([ "$RAW_TOAST_CALLS" -eq 0 ] && echo 'true' || echo 'false')" "全專案所有 Toast 呼叫皆已統一收斂至 UiUtils.makeToast"

HAS_TOAST_CTX=$(grep -c "Theme_DeviceDefault_Light" "$UI_UTILS")
assert_true "$([ "$HAS_TOAST_CTX" -gt 0 ] && echo 'true' || echo 'false')" "UiUtils.toastContext 已支援日間淺色系統主題隔離"

# ── 3. 驗證淺色篩選器、計算機與週期對話框具備深色字設定 ──
HAS_FILTER_DATA_COLOR=$(grep -c "filterTxt\.setTextColor(mainTextColor)" "$ACT_LAYOUT")
assert_true "$([ "$HAS_FILTER_DATA_COLOR" -gt 0 ] && echo 'true' || echo 'false')" "ActivityLayout.addFilterNode (darkUI=true) 已同步設定值與輸入框深色字"

HAS_CALC_OP_COLOR=$(grep -A 8 'android:id="@+id/op"' "$CALC_XML" | grep -c 'android:textColor="@color/main_text_color"')
assert_true "$([ "$HAS_CALC_OP_COLOR" -gt 0 ] && echo 'true' || echo 'false')" "calculator.xml 運算子欄位已設定深色字體"

for xml in recur_every_x_day.xml recur_exactly_n_times.xml recur_semi_monthly.xml recur_weekly.xml; do
  HAS_COLOR=$(grep -c 'android:textColor="@color/main_text_color"' "app/src/main/res/layout/$xml")
  assert_true "$([ "$HAS_COLOR" -gt 0 ] && echo 'true' || echo 'false')" "$xml 已設定 @color/main_text_color 深色字體"
done

echo "🎉 QA passed"
exit 0
