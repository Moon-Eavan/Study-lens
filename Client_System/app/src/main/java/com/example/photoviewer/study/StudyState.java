package com.example.photoviewer.study;

import com.example.photoviewer.R;

/** 추가(Phase 2, F1): Edge 상태 코드 → 화면 문구·색. (Figma LiveSession statusInfo) */
public enum StudyState {
    STUDYING("공부 중", "순공부 시간이 정상적으로 측정되고 있어요.", R.color.sl_green, R.color.sl_focus_green),
    PHONE("휴대폰 감지", "휴대폰 사용이 감지되어 순공부 시간에서 제외하고 있어요.", R.color.sl_orange, R.color.sl_focus_orange),
    AWAY("자리 비움", "사용자가 감지되지 않아 순공부 시간에서 제외하고 있어요.", R.color.sl_away, R.color.sl_focus_gray),
    UNAVAILABLE("측정 불가", "Edge 또는 웹캠 연결을 확인해 주세요. 연결 전까지 측정되지 않습니다.", R.color.sl_red, R.color.sl_focus_red);

    public final String label;
    public final String message;
    public final int barColor;    // 타임라인 막대 색
    public final int focusColor;  // 어두운 측정 화면 글자 색

    StudyState(String label, String message, int barColor, int focusColor) {
        this.label = label;
        this.message = message;
        this.barColor = barColor;
        this.focusColor = focusColor;
    }

    public static StudyState from(String code) {
        try {
            return code == null || code.isEmpty() ? null : StudyState.valueOf(code);
        } catch (IllegalArgumentException e) {
            return null;
        }
    }
}
