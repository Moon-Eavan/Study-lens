package com.example.photoviewer.study;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.ProgressBar;
import android.widget.Spinner;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.appcompat.widget.SwitchCompat;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.ApiConfig;
import com.example.photoviewer.AuthStore;
import com.example.photoviewer.LoginActivity;
import com.example.photoviewer.MainActivity;
import com.example.photoviewer.R;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.Locale;

/**
 * 추가(Phase 5): 설정 — GET/PUT /api_root/settings/.
 * Figma 프로토타입은 설정값이 저장되지 않았던 문제를 서버 저장으로 해결한다.
 */
public class StudySettingsActivity extends AppCompatActivity {

    private static final int[] GOAL_MIN = {60, 120, 180, 240, 300, 360, 420, 480};
    private static final int[] PHONE_SEC = {5, 10, 15, 30};
    private static final int[] AWAY_SEC = {15, 30, 60, 120};

    private Spinner spinnerGoal, spinnerPhone, spinnerAway;
    private SwitchCompat switchAlert;
    private boolean loading = true;  // 서버 값을 채우는 동안에는 저장하지 않는다

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_study_settings);
        BottomNav.attach(this, BottomNav.SETTINGS);
        spinnerGoal = findViewById(R.id.spinnerGoal);
        spinnerPhone = findViewById(R.id.spinnerPhone);
        spinnerAway = findViewById(R.id.spinnerAway);
        switchAlert = findViewById(R.id.switchAlert);
        bind(spinnerGoal, GOAL_MIN, "시간", 60);
        bind(spinnerPhone, PHONE_SEC, "초", 1);
        bind(spinnerAway, AWAY_SEC, "초", 1);
        switchAlert.setOnCheckedChangeListener((b, checked) -> save());
        ((TextView) findViewById(R.id.textServer)).setText("서버 " + ApiConfig.BASE_URL);
        findViewById(R.id.btnRecheck).setOnClickListener(v -> load());
        findViewById(R.id.btnImageList).setOnClickListener(v -> startActivity(new Intent(this, MainActivity.class)));
        findViewById(R.id.btnLogout).setOnClickListener(v -> {
            AuthStore.clear();
            Intent intent = new Intent(this, LoginActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            startActivity(intent);
            finish();
        });
        String name = AuthStore.getUsername();
        ((TextView) findViewById(R.id.textUsername)).setText(name);
        ((TextView) findViewById(R.id.textAvatar)).setText(name.isEmpty() ? "?" : name.substring(0, 1).toUpperCase(Locale.ROOT));
    }

    @Override
    protected void onResume() {
        super.onResume();
        load();
    }

    private void bind(Spinner spinner, int[] values, String unit, int divisor) {
        String[] labels = new String[values.length];
        for (int i = 0; i < values.length; i++) labels[i] = (values[i] / divisor) + unit;
        ArrayAdapter<String> adapter = new ArrayAdapter<>(this, R.layout.item_setting_spinner, labels);
        adapter.setDropDownViewResource(R.layout.item_setting_dropdown);
        spinner.setAdapter(adapter);
        spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            @Override
            public void onItemSelected(AdapterView<?> parent, View view, int position, long id) {
                save();
            }

            @Override
            public void onNothingSelected(AdapterView<?> parent) { }
        });
    }

    private static int indexOf(int[] values, int value) {
        int best = 0;
        for (int i = 0; i < values.length; i++) {
            if (Math.abs(values[i] - value) < Math.abs(values[best] - value)) best = i;
        }
        return best;
    }

    private void load() {
        loading = true;
        StudyApi.call("GET", "/api_root/settings/", null, result -> {
            if (!result.ok()) {
                TextView saved = findViewById(R.id.textSaved);
                saved.setVisibility(View.VISIBLE);
                saved.setText("설정을 불러오지 못했어요. HTTP " + result.code);
                return;
            }
            try {
                JSONObject s = new JSONObject(result.body);
                spinnerGoal.setSelection(indexOf(GOAL_MIN, s.optInt("daily_goal_min")), false);
                spinnerPhone.setSelection(indexOf(PHONE_SEC, s.optInt("phone_threshold_sec")), false);
                spinnerAway.setSelection(indexOf(AWAY_SEC, s.optInt("away_threshold_sec")), false);
                switchAlert.setChecked(s.optBoolean("phone_alert", true));
                boolean online = s.optBoolean("edge_online");
                TextView edge = findViewById(R.id.textEdgeStatus);
                edge.setText(online ? "● 연결됨" : "● 연결 안 됨");
                edge.setTextColor(ContextCompat.getColor(this, online ? R.color.sl_green : R.color.sl_orange));
                ((TextView) findViewById(R.id.textEdgeDetail)).setText(s.isNull("edge_seen_sec") ? "아직 연결된 적 없음"
                        : "마지막 연결 " + TimeFormat.korean(s.optInt("edge_seen_sec")) + " 전");
                double used = s.optLong("video_storage_used_bytes") / 1048576.0;
                double limit = s.optLong("video_storage_limit_bytes") / 1048576.0;
                ((TextView) findViewById(R.id.textStorage)).setText(String.format(Locale.KOREA, "%.1f MB / %.0f MB", used, limit));
                ((ProgressBar) findViewById(R.id.progressStorage)).setProgress(limit > 0 ? (int) Math.round(used / limit * 1000) : 0);
                ((TextView) findViewById(R.id.textStorageHint)).setText("녹화 영상 " + s.optInt("video_count")
                        + "개가 저장되어 있어요. 상한을 넘으면 오래된 영상부터 정리돼요(기록·썸네일은 유지).");
            } catch (JSONException ignored) {
            }
            findViewById(R.id.textSaved).post(() -> loading = false);  // setSelection 콜백이 끝난 뒤부터 저장
        });
    }

    private void save() {
        if (loading) return;
        JSONObject body = new JSONObject();
        try {
            body.put("daily_goal_min", GOAL_MIN[spinnerGoal.getSelectedItemPosition()]);
            body.put("phone_threshold_sec", PHONE_SEC[spinnerPhone.getSelectedItemPosition()]);
            body.put("away_threshold_sec", AWAY_SEC[spinnerAway.getSelectedItemPosition()]);
            body.put("phone_alert", switchAlert.isChecked());
        } catch (JSONException ignored) {
        }
        TextView saved = findViewById(R.id.textSaved);
        // HttpURLConnection은 PATCH를 지원하지 않아 PUT으로 전체 값을 보낸다
        StudyApi.call("PUT", "/api_root/settings/", body.toString(), r -> {
            saved.setVisibility(View.VISIBLE);
            saved.setText(r.ok() ? "✓ 저장했어요" : "저장 실패: HTTP " + r.code);
            saved.setTextColor(ContextCompat.getColor(this, r.ok() ? R.color.sl_green : R.color.sl_red));
        });
    }
}
