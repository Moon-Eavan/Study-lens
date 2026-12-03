package com.example.photoviewer.study;

import android.app.Activity;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.widget.ImageView;
import android.widget.TextView;

import androidx.core.content.ContextCompat;
import androidx.core.widget.ImageViewCompat;

import com.example.photoviewer.R;

/**
 * 추가(Phase 5): 하단 내비게이션 (홈·기록·통계·설정). 각 탭은 별도 Activity이고,
 * 이미 열려 있으면 새로 만들지 않고 앞으로 가져온다(REORDER_TO_FRONT).
 */
public final class BottomNav {

    public static final int HOME = 0, RECORDS = 1, STATS = 2, SETTINGS = 3;
    private static final int[] ITEMS = {R.id.navHome, R.id.navRecords, R.id.navStats, R.id.navSettings};
    private static final int[] ICONS = {R.id.navHomeIcon, R.id.navRecordsIcon, R.id.navStatsIcon, R.id.navSettingsIcon};
    private static final int[] TEXTS = {R.id.navHomeText, R.id.navRecordsText, R.id.navStatsText, R.id.navSettingsText};
    private static final Class<?>[] TARGETS = {HomeActivity.class, RecordsActivity.class, StatsActivity.class,
            StudySettingsActivity.class};

    private BottomNav() {
    }

    public static void attach(Activity activity, int current) {
        for (int i = 0; i < ITEMS.length; i++) {
            boolean active = i == current;
            int color = ContextCompat.getColor(activity, active ? R.color.sl_blue : R.color.sl_muted);
            ImageViewCompat.setImageTintList((ImageView) activity.findViewById(ICONS[i]), ColorStateList.valueOf(color));
            TextView text = activity.findViewById(TEXTS[i]);
            text.setTextColor(color);
            text.setTypeface(null, active ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL);
            final int index = i;
            activity.findViewById(ITEMS[i]).setOnClickListener(v -> {
                if (index == current) return;
                Intent intent = new Intent(activity, TARGETS[index]);
                intent.addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT | Intent.FLAG_ACTIVITY_NO_ANIMATION);
                activity.startActivity(intent);
                activity.overridePendingTransition(0, 0);
            });
        }
    }
}
