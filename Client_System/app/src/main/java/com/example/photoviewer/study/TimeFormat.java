package com.example.photoviewer.study;

import java.util.Locale;

/** 추가(Phase 2, F1): 시간 표시 형식. 값은 모두 Edge가 계산한 초 단위. */
public final class TimeFormat {

    private TimeFormat() {
    }

    /** 3725.4 → "01:02:05" */
    public static String clock(double seconds) {
        long s = Math.max(0, Math.round(Math.floor(seconds)));
        return String.format(Locale.KOREA, "%02d:%02d:%02d", s / 3600, (s % 3600) / 60, s % 60);
    }

    /** 3725 → "1시간 2분 5초", 65 → "1분 5초", 5 → "5초" (서버 summary_text와 같은 규칙) */
    public static String korean(double seconds) {
        long s = Math.max(0, Math.round(seconds));
        long h = s / 3600;
        long m = (s % 3600) / 60;
        long sec = s % 60;
        StringBuilder sb = new StringBuilder();
        if (h > 0) {
            sb.append(h).append("시간");
        }
        if (m > 0) {
            if (sb.length() > 0) sb.append(' ');
            sb.append(m).append("분");
        }
        if (sec > 0 || sb.length() == 0) {
            if (sb.length() > 0) sb.append(' ');
            sb.append(sec).append("초");
        }
        return sb.toString();
    }
}
