package com.example.photoviewer.study;

import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.content.ContextCompat;

import androidx.appcompat.app.AppCompatActivity;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * 추가(Phase 2, F1): 공부 종료 결과 — 서버에 저장된 세션 측정값을 그대로 보여준다.
 * (Figma 프로토타입은 고정 값·순공부 비율 100%였던 문제를 실제 값으로 해결)
 */
public class SessionResultActivity extends AppCompatActivity {

    private final Handler handler = new Handler(Looper.getMainLooper());
    private int sessionId;
    private boolean visible;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_session_result);
        sessionId = getIntent().getIntExtra(LiveSessionActivity.EXTRA_SESSION_ID, -1);
        findViewById(R.id.btnHome).setOnClickListener(v -> openMain());
        // 수정(Phase 3, F2): "공부 기록 확인"은 이 세션의 기록 상세(영상)로
        findViewById(R.id.btnRecords).setOnClickListener(v -> {
            Intent intent = new Intent(this, RecordDetailActivity.class);
            intent.putExtra(LiveSessionActivity.EXTRA_SESSION_ID, sessionId);
            startActivity(intent);
        });
        findViewById(R.id.btnRetryResult).setOnClickListener(v -> StudyApi.call("POST",
                "/api_root/sessions/" + sessionId + "/video/retry/", "{}",
                r -> Toast.makeText(this, r.ok() ? "Edge에 업로드 재시도를 요청했어요." : "요청 실패: HTTP " + r.code,
                        Toast.LENGTH_SHORT).show()));
        load();
    }

    @Override
    protected void onResume() {
        super.onResume();
        visible = true;
        load();
    }

    @Override
    protected void onPause() {
        super.onPause();
        visible = false;
        handler.removeCallbacksAndMessages(null);
    }

    private void load() {
        StudyApi.call("GET", "/api_root/sessions/" + sessionId + "/", null, result -> {
            if (!result.ok()) {
                // 수정(Phase 6, TS-09): 네트워크가 잠깐 끊겨 한 번 실패하면 다시 확인하지 않아, 연결이 돌아와도
                // "영상 정리 중 0%"에 멈춰 있었다 → 화면이 보이는 동안 3초마다 다시 확인
                ((TextView) findViewById(R.id.textSessionInfo)).setText(result.code < 0
                        ? "서버에 연결할 수 없어요. 다시 확인하는 중…" : "기록을 불러오지 못했어요. HTTP " + result.code);
                if (visible) handler.postDelayed(this::load, 3000);
                return;
            }
            try {
                JSONObject s = new JSONObject(result.body);
                render(s);
                renderUpload(s);
            } catch (JSONException ignored) {
            }
        });
    }

    /** 추가(Phase 3, F2): 영상 업로드 진행 상황 (완료될 때까지 2초마다 갱신) */
    private void renderUpload(JSONObject s) {
        String state = s.optString("upload_status");
        double progress = s.optDouble("upload_progress", 0);
        UploadStatus upload = UploadStatus.of(s);
        TextView title = findViewById(R.id.textUploadTitle);
        TextView desc = findViewById(R.id.textUploadDesc);
        ((ProgressBar) findViewById(R.id.progressUploadResult)).setProgress((int) Math.round(progress * 10));
        ((TextView) findViewById(R.id.textUploadPercent)).setText(Math.round(progress) + "%");
        findViewById(R.id.btnRetryResult).setVisibility(upload.failed ? View.VISIBLE : View.GONE);
        if ("NONE".equals(state) && !s.optBoolean("video_expected") && "DONE".equals(s.optString("status"))) {
            // 수정(TS-05): Edge가 종료 보고에서 영상 없음을 알렸으면 업로드를 기다리지 않는다
            title.setText("녹화 영상 없음");
            desc.setText("이 세션은 녹화 영상 없이 측정 기록만 저장되었어요.");
            findViewById(R.id.btnRetryResult).setVisibility(View.GONE);
            return;
        }
        if ("DONE".equals(state)) {
            title.setText("영상 업로드 완료");
            desc.setText(TimeFormat.korean(s.optDouble("video_duration_sec", 0)) + " 전체 영상 · "
                    + String.format(java.util.Locale.KOREA, "%.1f", s.optLong("video_size") / 1048576.0) + " MB");
        } else if (upload.failed) {
            title.setText("영상 업로드 지연");
            desc.setText("녹화 원본은 Edge에 보존되어 있어요. 연결을 확인한 뒤 다시 시도해 주세요.");
        } else if ("UPLOADING".equals(state)) {
            title.setText("영상 업로드 중");
            desc.setText(String.format(java.util.Locale.KOREA, "%.1f / %.1f MB",
                    s.optLong("upload_received") / 1048576.0, s.optLong("upload_size") / 1048576.0));
        } else {
            title.setText("녹화 영상 정리 중");
            desc.setText("Edge가 녹화 영상을 합치고 있어요.");
        }
        title.setTextColor(ContextCompat.getColor(this, upload.failed ? R.color.sl_red : R.color.sl_ink));
        if (!"DONE".equals(state) && !"EXPIRED".equals(state) && visible) {
            handler.postDelayed(this::load, 2000);
        }
    }

    private void render(JSONObject s) {
        double total = s.optDouble("total_sec", 0);
        double ratio = s.optDouble("study_ratio", 0);
        ((TextView) findViewById(R.id.textSessionInfo)).setText(s.optString("subject") + " · " + s.optString("title"));
        ((TextView) findViewById(R.id.textStudy)).setText(TimeFormat.korean(s.optDouble("study_sec", 0)));
        ((TextView) findViewById(R.id.textTotal)).setText("전체 " + TimeFormat.korean(total));
        ((TextView) findViewById(R.id.textRatio)).setText("순공부 비율 " + ratio + "%");
        ((ProgressBar) findViewById(R.id.progressRatio)).setProgress((int) Math.round(ratio * 10));
        ((TimelineView) findViewById(R.id.timelineView)).setEmptyColor(0xFFEDF0F4);
        ((TimelineView) findViewById(R.id.timelineView)).setTimeline(s.optJSONArray("timeline"), total);
        ((TextView) findViewById(R.id.textPhone)).setText(
                TimeFormat.korean(s.optDouble("phone_sec", 0)) + " · " + s.optInt("phone_count") + "회");
        ((TextView) findViewById(R.id.textAway)).setText(
                TimeFormat.korean(s.optDouble("away_sec", 0)) + " · " + s.optInt("away_count") + "회");
        ((TextView) findViewById(R.id.textUnavailable)).setText(TimeFormat.korean(s.optDouble("unavailable_sec", 0)));
        ((TextView) findViewById(R.id.textLongest)).setText(TimeFormat.korean(s.optDouble("longest_study_sec", 0)));
        ((TextView) findViewById(R.id.textPosted)).setText(s.isNull("post_id")
                ? "기록 게시를 기다리고 있어요."
                : "✓ 공부 기록이 게시되었어요 (게시물 #" + s.optInt("post_id") + "). 대표 이미지는 공부 기록 목록에서 볼 수 있어요.");
    }

    private void openMain() {
        Intent intent = new Intent(this, HomeActivity.class);  // 수정(Phase 5): 홈 화면으로
        intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        startActivity(intent);
        finish();
    }
}
