package com.handydev.financier.activity;

import android.content.Context;
import android.content.res.Configuration;
import android.os.Build;
import android.view.ContextThemeWrapper;
import android.widget.Toast;

import com.wdullaer.materialdatetimepicker.date.DatePickerDialog;
import com.wdullaer.materialdatetimepicker.time.TimePickerDialog;

import com.handydev.financier.R;

public class UiUtils {

    public static void applyTheme(Context context, DatePickerDialog d) {
        d.setAccentColor(context.getResources().getColor(R.color.colorPrimary));
        d.setThemeDark(true);
    }

    public static void applyTheme(Context context, TimePickerDialog d) {
        d.setAccentColor(context.getResources().getColor(R.color.colorPrimary));
        d.setThemeDark(true);
    }

    // ── 建立符合系統日夜模式的 Toast 主題 Context（修復 Issue #29） ──
    // 目的：避免深色 AppTheme (Theme.AppCompat.NoActionBar) 的白色文字套用至日間模式下的系統淺色 Toast 背景。
    // 原因：Android 9+ (API 28+) 在系統淺色模式下使用淺色 Toast 底圖，若直接傳入深色主題 Activity Context 會產生白底白字。
    public static Context toastContext(Context context) {
        Context base = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        int themeResId;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            int nightMode = base.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
            themeResId = (nightMode == Configuration.UI_MODE_NIGHT_YES)
                    ? android.R.style.Theme_DeviceDefault
                    : android.R.style.Theme_DeviceDefault_Light;
        } else {
            themeResId = android.R.style.Theme_DeviceDefault;
        }
        return new ContextThemeWrapper(base, themeResId);
    }

    public static Toast makeToast(Context context, int resId, int duration) {
        return Toast.makeText(toastContext(context), context.getText(resId), duration);
    }

    public static Toast makeToast(Context context, CharSequence text, int duration) {
        return Toast.makeText(toastContext(context), text, duration);
    }

}
