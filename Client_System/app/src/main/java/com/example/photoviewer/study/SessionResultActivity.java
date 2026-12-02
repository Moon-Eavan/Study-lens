package com.example.photoviewer.study;

import android.content.Intent;
import android.os.Bundle;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.MainActivity;
import com.example.photoviewer.R;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * 추가(Phase 2, F1): 공부 종료 결과 — 서버에 저장된 세션 측정값을 그대로 보여준다.
 * (Figma 프로토타입은 고정 값·순공부 비율 100%였던 문제를 실제 값으로 해결)
 */
public class SessionResultActivity extends AppCompatActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_session_result);
        int sessionId = getIntent().getIntExtra(LiveSessionActivity.EXTRA_SESSION_ID, -1);
        findViewById(R.id.btnHome).setOnClickListener(v -> openMain());
        findViewById(R.id.btnRecords).setOnClickListener(v -> openMain());
        StudyApi.call("GET", "/api_root/sessions/" + sessionId + "/", null, result -> {
            if (!result.ok()) {
                ((TextView) findViewById(R.id.textSessionInfo)).setText("기록을 불러오지 못했어요. HTTP " + result.code);
                return;
            }
            try {
                render(new JSONObject(result.body));
            } catch (JSONException ignored) {
            }
        });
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
        Intent intent = new Intent(this, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        startActivity(intent);
        finish();
    }
}
