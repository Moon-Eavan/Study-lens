package com.example.photoviewer.study;

import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.View;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

/**
 * 추가(Phase 2, F1): 실시간 측정 화면.
 * GET /api_root/sessions/<id>/ 를 1초마다 받아 Edge가 계산한 값을 그대로 표시한다 (앱에서 시간을 세지 않음).
 * 미리보기는 GET /api_root/sessions/<id>/preview/ (토큰 인증, 약 2초 간격).
 */
public class LiveSessionActivity extends AppCompatActivity {

    public static final String EXTRA_SESSION_ID = "session_id";
    private static final long POLL_MS = 1000;
    private static final long PREVIEW_MS = 2000;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private int sessionId;
    private boolean polling;
    private boolean requestInFlight;
    private boolean previewInFlight;
    private boolean phoneAlertEnabled = true;
    private String previousState;
    private String previewUrl;
    private boolean finished;

    private TextView textConnection, textSubject, textTitle, textStartedAt, textTimer, textStatePill;
    private TextView textElapsed, textPhone, textAway, textLongest, textUnavailable, textRatio;
    private TextView textAlertTitle, textAlertMessage, textPreviewInfo, textPreviewEmpty, btnEnd;
    private View layoutAlert;
    private ImageView imagePreview;
    private TimelineView timelineView;

    private final Runnable pollTask = new Runnable() {
        @Override
        public void run() {
            if (!polling) return;
            loadSession();
            handler.postDelayed(this, POLL_MS);
        }
    };

    private final Runnable previewTask = new Runnable() {
        @Override
        public void run() {
            if (!polling) return;
            loadPreview();
            handler.postDelayed(this, PREVIEW_MS);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_live_session);
        // 어두운 화면이므로 상태바 아이콘을 밝게
        getWindow().setStatusBarColor(ContextCompat.getColor(this, R.color.sl_focus_bg));
        new androidx.core.view.WindowInsetsControllerCompat(getWindow(), getWindow().getDecorView())
                .setAppearanceLightStatusBars(false);
        sessionId = getIntent().getIntExtra(EXTRA_SESSION_ID, -1);

        textConnection = findViewById(R.id.textConnection);
        textSubject = findViewById(R.id.textSubject);
        textTitle = findViewById(R.id.textTitle);
        textStartedAt = findViewById(R.id.textStartedAt);
        textTimer = findViewById(R.id.textTimer);
        textStatePill = findViewById(R.id.textStatePill);
        textElapsed = findViewById(R.id.textElapsed);
        textPhone = findViewById(R.id.textPhone);
        textAway = findViewById(R.id.textAway);
        textLongest = findViewById(R.id.textLongest);
        textUnavailable = findViewById(R.id.textUnavailable);
        textRatio = findViewById(R.id.textRatio);
        textAlertTitle = findViewById(R.id.textAlertTitle);
        textAlertMessage = findViewById(R.id.textAlertMessage);
        textPreviewInfo = findViewById(R.id.textPreviewInfo);
        textPreviewEmpty = findViewById(R.id.textPreviewEmpty);
        layoutAlert = findViewById(R.id.layoutAlert);
        imagePreview = findViewById(R.id.imagePreview);
        timelineView = findViewById(R.id.timelineView);
        btnEnd = findViewById(R.id.btnEnd);
        btnEnd.setOnClickListener(v -> confirmEnd());

        // 휴대폰 감지 알림 사용 여부 (설정)
        StudyApi.call("GET", "/api_root/settings/", null, result -> {
            if (result.ok()) {
                try {
                    phoneAlertEnabled = new JSONObject(result.body).optBoolean("phone_alert", true);
                } catch (JSONException ignored) {
                }
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        polling = true;
        handler.post(pollTask);
        handler.post(previewTask);
    }

    @Override
    protected void onPause() {
        super.onPause();
        polling = false;
        handler.removeCallbacks(pollTask);
        handler.removeCallbacks(previewTask);
    }

    private void loadSession() {
        if (requestInFlight) return;
        requestInFlight = true;
        StudyApi.call("GET", "/api_root/sessions/" + sessionId + "/", null, result -> {
            requestInFlight = false;
            if (result.code == 401) {
                AuthStore.clear();
                finish();
                return;
            }
            if (!result.ok()) {
                showConnection(false, "서버 연결 확인 중");
                return;
            }
            try {
                render(new JSONObject(result.body));
            } catch (JSONException e) {
                showConnection(false, "응답 오류");
            }
        });
    }

    private void render(JSONObject s) {
        String status = s.optString("status");
        textSubject.setText(s.optString("subject"));
        textTitle.setText(s.optString("title"));
        textStartedAt.setText(s.isNull("started_at") ? "Edge가 측정을 시작하기를 기다리고 있어요"
                : "시작 " + localTime(s.optString("started_at")));
        previewUrl = s.isNull("preview_url") ? null : s.optString("preview_url");

        if ("DONE".equals(status)) {
            openResult();
            return;
        }
        if ("CANCELLED".equals(status)) {
            Toast.makeText(this, "측정이 시작되기 전에 취소되었어요.", Toast.LENGTH_LONG).show();
            finish();
            return;
        }

        boolean edgeOnline = s.optBoolean("edge_online");
        double total = s.optDouble("total_sec", 0);
        textTimer.setText(TimeFormat.clock(s.optDouble("study_sec", 0)));
        textElapsed.setText(TimeFormat.clock(total));
        textPhone.setText(TimeFormat.clock(s.optDouble("phone_sec", 0)) + " · " + s.optInt("phone_count") + "회");
        textAway.setText(TimeFormat.clock(s.optDouble("away_sec", 0)) + " · " + s.optInt("away_count") + "회");
        textLongest.setText(TimeFormat.clock(s.optDouble("longest_study_sec", 0)));
        textUnavailable.setText(TimeFormat.clock(s.optDouble("unavailable_sec", 0)));
        textRatio.setText(total > 0 ? s.optDouble("study_ratio", 0) + "%" : "-");
        timelineView.setTimeline(s.optJSONArray("timeline"), total);

        if ("READY".equals(status)) {
            showConnection(edgeOnline, edgeOnline ? "Edge 연결됨" : "Edge 연결 안 됨");
            setPill(null, "측정 준비 중");
            showAlert(R.color.sl_focus_muted, "측정 대기 중",
                    edgeOnline ? "Edge가 곧 측정을 시작해요." : "노트북에서 Edge(detect.py)를 실행해 주세요. 실행되면 자동으로 측정을 시작해요.");
            return;
        }
        if ("STOPPING".equals(status)) {
            btnEnd.setEnabled(false);
            btnEnd.setText("기록을 저장하고 있어요…");
        }

        StudyState state = StudyState.from(s.optString("current_state"));
        if (!edgeOnline) {
            // Edge 보고가 끊김: 시간은 Edge가 다시 연결되거나 종료할 때 측정 불가로 처리된다
            showConnection(false, "Edge 연결 끊김");
            setPill(StudyState.UNAVAILABLE, "연결 확인 중");
            showAlert(R.color.sl_focus_red, "Edge 연결이 끊겼어요",
                    "노트북의 Edge 프로그램과 네트워크를 확인해 주세요. 끊긴 시간은 측정 불가로 기록돼요.");
            return;
        }
        showConnection(true, "Edge 연결됨");
        setPill(state, state == StudyState.STUDYING || state == null ? null : "일시 제외");
        if (state == null || state == StudyState.STUDYING) {
            layoutAlert.setVisibility(View.GONE);
        } else {
            showAlert(state.focusColor, state.label, state.message);
        }
        if (state == StudyState.PHONE && !StudyState.PHONE.name().equals(previousState) && phoneAlertEnabled) {
            alertPhone();
        }
        previousState = state != null ? state.name() : null;
    }

    private void setPill(StudyState state, String suffix) {
        int color = state != null ? state.focusColor : R.color.sl_focus_muted;
        String label = state != null ? state.label : "측정 준비 중";
        textStatePill.setText("● " + label + (suffix != null && state != null ? "  ·  " + suffix : ""));
        textStatePill.setTextColor(ContextCompat.getColor(this, color));
        textTimer.setTextColor(ContextCompat.getColor(this,
                state == null || state == StudyState.STUDYING ? R.color.sl_focus_text : R.color.sl_focus_muted));
    }

    private void showAlert(int colorRes, String title, String message) {
        layoutAlert.setVisibility(View.VISIBLE);
        textAlertTitle.setText(title);
        textAlertTitle.setTextColor(ContextCompat.getColor(this, colorRes));
        textAlertMessage.setText(message);
    }

    private void showConnection(boolean online, String label) {
        textConnection.setText("● " + label);
        textConnection.setTextColor(ContextCompat.getColor(this, online ? R.color.sl_focus_green : R.color.sl_focus_orange));
    }

    /** 휴대폰 감지 알림: 진동 + 안내 (설정에서 끌 수 있음) */
    private void alertPhone() {
        Toast.makeText(this, "휴대폰 사용이 감지되었어요. 다시 공부에 집중해 볼까요?", Toast.LENGTH_SHORT).show();
        Vibrator vibrator = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
        if (vibrator != null && vibrator.hasVibrator()) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                vibrator.vibrate(VibrationEffect.createOneShot(300, VibrationEffect.DEFAULT_AMPLITUDE));
            } else {
                vibrator.vibrate(300);
            }
        }
    }

    private void loadPreview() {
        if (previewInFlight || previewUrl == null) return;
        previewInFlight = true;
        StudyApi.getBytes(previewUrl, result -> {
            previewInFlight = false;
            if (!result.ok() || result.bytes == null) return;
            Bitmap bitmap = BitmapFactory.decodeByteArray(result.bytes, 0, result.bytes.length);
            if (bitmap != null) {
                imagePreview.setImageBitmap(bitmap);
                textPreviewEmpty.setVisibility(View.GONE);
                textPreviewInfo.setText("● Edge 카메라 · " + new SimpleDateFormat("HH:mm:ss", Locale.KOREA).format(new Date()) + " 수신");
            }
        });
    }

    private void confirmEnd() {
        new AlertDialog.Builder(this)
                .setTitle("공부를 종료할까요?")
                .setMessage("종료하면 현재까지 측정된 기록을 저장하고 게시합니다.")
                .setNegativeButton("계속 공부", null)
                .setPositiveButton("종료하기", (d, w) -> stop())
                .show();
    }

    private void stop() {
        btnEnd.setEnabled(false);
        btnEnd.setText("기록을 저장하고 있어요…");
        StudyApi.call("POST", "/api_root/sessions/" + sessionId + "/stop/", "{}", result -> {
            if (!result.ok()) {
                btnEnd.setEnabled(true);
                btnEnd.setText("■  공부 종료");
                Toast.makeText(this, "종료 요청 실패: " + (result.code == -1 ? result.error : "HTTP " + result.code),
                        Toast.LENGTH_LONG).show();
                return;
            }
            loadSession();  // DONE이면 결과 화면, STOPPING이면 Edge 마무리를 기다린다
        });
    }

    private void openResult() {
        if (finished) return;
        finished = true;
        Intent intent = new Intent(this, SessionResultActivity.class);
        intent.putExtra(EXTRA_SESSION_ID, sessionId);
        startActivity(intent);
        finish();
    }

    /** 서버 UTC ISO 시각 → 기기 시간대 "HH:mm" */
    static String localTime(String iso) {
        try {
            String trimmed = iso.length() >= 19 ? iso.substring(0, 19) : iso;
            SimpleDateFormat in = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US);
            in.setTimeZone(TimeZone.getTimeZone("UTC"));
            Date date = in.parse(trimmed);
            return new SimpleDateFormat("HH:mm", Locale.KOREA).format(date);
        } catch (Exception e) {
            return "";
        }
    }
}
