package com.example.photoviewer.study;

import com.example.photoviewer.R;

import org.json.JSONObject;

/** 추가(Phase 3, F2): 세션의 영상 업로드 상태 → 표시 문구·색 (Figma 업로드 상태: 처리 중/업로드 중/완료/실패). */
public final class UploadStatus {

    public final String label;
    public final int color;
    public final boolean failed;

    private UploadStatus(String label, int color, boolean failed) {
        this.label = label;
        this.color = color;
        this.failed = failed;
    }

    public static UploadStatus of(JSONObject s) {
        String status = s.optString("status");
        String upload = s.optString("upload_status");
        boolean stalled = s.optBoolean("upload_stalled");
        if (!"DONE".equals(status)) {
            return new UploadStatus("● 측정 중", R.color.sl_blue, false);
        }
        switch (upload) {
            case "DONE":
                return new UploadStatus("✓ 업로드 완료", R.color.sl_green, false);
            case "EXPIRED":
                return new UploadStatus("영상 보관 기간 만료", R.color.sl_muted, false);
            case "UPLOADING":
                return stalled ? new UploadStatus("! 업로드 지연·재시도 대기", R.color.sl_red, true)
                        : new UploadStatus("업로드 중 " + Math.round(s.optDouble("upload_progress", 0)) + "%", R.color.sl_orange, false);
            default:
                if (!s.optBoolean("video_expected")) {
                    // 수정(TS-05): 영상 녹화 기능 이전 세션·녹화 실패 세션은 업로드 대기가 아니라 영상 없음
                    return new UploadStatus("영상 없음", R.color.sl_muted, false);
                }
                return stalled ? new UploadStatus("! 영상 업로드 대기 (Edge 확인)", R.color.sl_red, true)
                        : new UploadStatus("영상 처리 중", R.color.sl_orange, false);
        }
    }
}
