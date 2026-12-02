package com.example.photoviewer.study;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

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

    /** 추가(Phase 3, F2): 서버 UTC ISO 시각 → Date (실패 시 null) */
    public static Date parseIso(String iso) {
        if (iso == null || iso.length() < 19 || "null".equals(iso)) return null;
        try {
            SimpleDateFormat in = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US);
            in.setTimeZone(TimeZone.getTimeZone("UTC"));
            return in.parse(iso.substring(0, 19));
        } catch (Exception e) {
            return null;
        }
    }

    /** "12월 3일 · 01:40–01:46" (기기 시간대) */
    public static String dateRange(String startIso, String endIso) {
        Date start = parseIso(startIso);
        Date end = parseIso(endIso);
        if (start == null) return "";
        String day = new SimpleDateFormat("M월 d일", Locale.KOREA).format(start);
        SimpleDateFormat hm = new SimpleDateFormat("HH:mm", Locale.KOREA);
        return day + " · " + hm.format(start) + (end != null ? "–" + hm.format(end) : "");
    }

    /** 영상 재생 위치 표시 "1:02:05" 또는 "02:05" */
    public static String playback(long millis) {
        long s = Math.max(0, millis / 1000);
        return s >= 3600 ? String.format(Locale.KOREA, "%d:%02d:%02d", s / 3600, (s % 3600) / 60, s % 60)
                : String.format(Locale.KOREA, "%02d:%02d", s / 60, s % 60);
    }
}
