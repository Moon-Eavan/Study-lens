package com.example.photoviewer.study;

import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.LayoutInflater;
import android.view.View;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.LoginActivity;
import com.example.photoviewer.R;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.Locale;

/**
 * 추가(Phase 5): 홈 (Figma Home). 오늘·이번 주 통계(/api_root/stats/), Edge·웹캠 상태와 진행 중 세션
 * (/api_root/sessions/active/), 최근 기록 3개(/api_root/sessions/)를 표시한다. 고정 예시 값 없음.
 */
public class HomeActivity extends AppCompatActivity {

    private static final long STATUS_REFRESH_MS = 5000;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private Integer activeSessionId;
    private boolean edgeOnline;

    private final Runnable statusTask = new Runnable() {
        @Override
        public void run() {
            loadStatus();
            handler.postDelayed(this, STATUS_REFRESH_MS);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        if (!AuthStore.isLoggedIn()) {
            startActivity(new Intent(this, LoginActivity.class));
            finish();
            return;
        }
        setContentView(R.layout.activity_home);
        BottomNav.attach(this, BottomNav.HOME);
        String name = AuthStore.getUsername();
        ((TextView) findViewById(R.id.textAvatar)).setText(name.isEmpty() ? "?" : name.substring(0, 1).toUpperCase(Locale.ROOT));
        ((TextView) findViewById(R.id.textGreeting)).setText(greeting() + ", " + name + "님");
        ((TextView) findViewById(R.id.textToday)).setText(new SimpleDateFormat("yyyy년 M월 d일 EEEE", Locale.KOREA).format(new Date()));
        findViewById(R.id.btnStart).setOnClickListener(v -> {
            if (activeSessionId != null) {
                Intent intent = new Intent(this, LiveSessionActivity.class);
                intent.putExtra(LiveSessionActivity.EXTRA_SESSION_ID, activeSessionId);
                startActivity(intent);
            } else {
                startActivity(new Intent(this, StartSessionActivity.class));
            }
        });
        findViewById(R.id.btnWeekStats).setOnClickListener(v -> findViewById(R.id.navStats).performClick());
        findViewById(R.id.btnAllRecords).setOnClickListener(v -> findViewById(R.id.navRecords).performClick());
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (!AuthStore.isLoggedIn()) {
            finish();
            return;
        }
        loadStats();
        loadRecent();
        handler.post(statusTask);
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacks(statusTask);
    }

    private static String greeting() {
        int hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        if (hour >= 5 && hour < 11) return "좋은 아침이에요";
        if (hour >= 11 && hour < 17) return "좋은 오후예요";
        if (hour >= 17 && hour < 22) return "좋은 저녁이에요";
        return "늦은 시간까지 수고 많아요";
    }

    private void loadStats() {
        StudyApi.call("GET", "/api_root/stats/?period=day", null, result -> {
            if (result.code == 401) {
                AuthStore.clear();
                startActivity(new Intent(this, LoginActivity.class));
                finish();
                return;
            }
            if (!result.ok()) return;
            try {
                JSONObject s = new JSONObject(result.body);
                JSONObject t = s.getJSONObject("totals");
                JSONObject goal = s.getJSONObject("goal");
                ((TextView) findViewById(R.id.textTodayStudy)).setText(TimeFormat.korean(t.optDouble("study_sec")));
                ((TextView) findViewById(R.id.textTodayTotal)).setText(TimeFormat.korean(t.optDouble("total_sec")));
                ((TextView) findViewById(R.id.textTodayPhone)).setText(TimeFormat.korean(t.optDouble("phone_sec")));
                ((TextView) findViewById(R.id.textTodayAway)).setText(TimeFormat.korean(t.optDouble("away_sec")));
                ((TextView) findViewById(R.id.textGoal)).setText("일일 목표 " + TimeFormat.korean(goal.optInt("daily_goal_min") * 60));
                ((TextView) findViewById(R.id.textGoalRate)).setText(goal.optDouble("today_rate") + "%");
                ((ProgressBar) findViewById(R.id.progressGoal)).setProgress((int) Math.round(goal.optDouble("today_rate") * 10));
            } catch (JSONException ignored) {
            }
        });
        StudyApi.call("GET", "/api_root/stats/?period=week", null, result -> {
            if (!result.ok()) return;
            try {
                JSONObject s = new JSONObject(result.body);
                JSONObject prev = s.getJSONObject("previous");
                ((TextView) findViewById(R.id.textWeekTotal)).setText(TimeFormat.korean(s.getJSONObject("totals").optDouble("study_sec")));
                String change;
                if (prev.isNull("change_pct")) {
                    change = "지난주 기록이 없어요";
                } else {
                    double pct = prev.optDouble("change_pct");
                    change = "지난주보다 순공부 시간이 " + Math.abs(pct) + "% " + (pct >= 0 ? "늘었어요" : "줄었어요");
                }
                ((TextView) findViewById(R.id.textWeekChange)).setText(change);
                JSONArray days = s.getJSONArray("days");
                double[] values = new double[days.length()];
                String[] labels = {"월", "화", "수", "목", "금", "토", "일"};
                for (int i = 0; i < days.length(); i++) values[i] = days.getJSONObject(i).optDouble("study_sec");
                ((StatsCharts.BarView) findViewById(R.id.chartWeek)).setData(values, null, labels, StatsCharts.BLUE);
            } catch (JSONException ignored) {
            }
        });
    }

    private void loadStatus() {
        StudyApi.call("GET", "/api_root/sessions/active/", null, result -> {
            if (!result.ok()) return;
            try {
                JSONObject data = new JSONObject(result.body);
                edgeOnline = data.optBoolean("edge_online");
                TextView edge = findViewById(R.id.textEdgeStatus);
                edge.setText(edgeOnline ? "● 연결됨" : "● 연결 안 됨");
                edge.setTextColor(ContextCompat.getColor(this, edgeOnline ? R.color.sl_green : R.color.sl_orange));
                ((TextView) findViewById(R.id.textEdgeDetail)).setText(edgeOnline
                        ? "노트북에서 실행 중" : "노트북에서 detect.py를 실행해 주세요");
                TextView camera = findViewById(R.id.textCameraStatus);
                if (!edgeOnline || data.isNull("camera_ok")) {
                    camera.setText("확인 불가");
                    camera.setTextColor(ContextCompat.getColor(this, R.color.sl_muted));
                } else {
                    boolean ok = data.optBoolean("camera_ok");
                    camera.setText(ok ? "● 준비됨" : "● 장애");
                    camera.setTextColor(ContextCompat.getColor(this, ok ? R.color.sl_green : R.color.sl_red));
                }
                activeSessionId = data.isNull("session") ? null : data.getJSONObject("session").getInt("id");
                ((TextView) findViewById(R.id.textStartTitle)).setText(activeSessionId != null ? "측정 중인 공부 보기" : "공부 시작");
                ((TextView) findViewById(R.id.textStartHint)).setText(activeSessionId != null ? "Edge가 측정하고 있어요"
                        : edgeOnline ? "웹캠과 Edge 시스템이 준비되었어요" : "Edge를 켜면 측정이 자동으로 시작돼요");
            } catch (JSONException ignored) {
            }
        });
    }

    private void loadRecent() {
        StudyApi.call("GET", "/api_root/sessions/", null, result -> {
            if (!result.ok()) return;
            LinearLayout container = findViewById(R.id.layoutRecent);
            container.removeAllViews();
            try {
                JSONArray array = new JSONArray(result.body);
                int shown = 0;
                float dp = getResources().getDisplayMetrics().density;
                for (int i = 0; i < array.length() && shown < 3; i++) {
                    JSONObject s = array.getJSONObject(i);
                    if (!"DONE".equals(s.optString("status"))) continue;
                    View card = LayoutInflater.from(this).inflate(R.layout.item_record, container, false);
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams((int) (270 * dp), LinearLayout.LayoutParams.WRAP_CONTENT);
                    lp.setMarginEnd((int) (10 * dp));
                    card.setLayoutParams(lp);
                    ((TextView) card.findViewById(R.id.textSubject)).setText(s.optString("subject"));
                    ((TextView) card.findViewById(R.id.textTitle)).setText(s.optString("title"));
                    ((TextView) card.findViewById(R.id.textDate)).setText(TimeFormat.dateRange(s.optString("started_at"), s.optString("ended_at")));
                    ((TextView) card.findViewById(R.id.textDuration)).setText(TimeFormat.clock(s.optDouble("total_sec")));
                    ((TextView) card.findViewById(R.id.textStudy)).setText(TimeFormat.korean(s.optDouble("study_sec")));
                    ((TextView) card.findViewById(R.id.textRatio)).setText(s.optDouble("study_ratio") + "%");
                    UploadStatus upload = UploadStatus.of(s);
                    TextView up = card.findViewById(R.id.textUpload);
                    up.setText(upload.label);
                    up.setTextColor(ContextCompat.getColor(this, upload.color));
                    if (!s.isNull("thumbnail_url")) loadThumb(s.optString("thumbnail_url"), card.findViewById(R.id.imageThumb));
                    final int id = s.optInt("id");
                    card.setOnClickListener(v -> {
                        Intent intent = new Intent(this, RecordDetailActivity.class);
                        intent.putExtra(LiveSessionActivity.EXTRA_SESSION_ID, id);
                        startActivity(intent);
                    });
                    container.addView(card);
                    shown++;
                }
                findViewById(R.id.textNoRecent).setVisibility(shown == 0 ? View.VISIBLE : View.GONE);
            } catch (JSONException ignored) {
            }
        });
    }

    private void loadThumb(String url, ImageView view) {
        StudyApi.getBytes(url, r -> {
            if (!r.ok() || r.bytes == null) return;
            Bitmap bitmap = BitmapFactory.decodeByteArray(r.bytes, 0, r.bytes.length);
            if (bitmap != null) view.setImageBitmap(bitmap);
        });
    }
}
