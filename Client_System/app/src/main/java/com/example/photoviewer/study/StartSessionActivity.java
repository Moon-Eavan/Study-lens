package com.example.photoviewer.study;

import android.content.Intent;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.GridLayout;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * 추가(Phase 2, F1): 공부 시작 준비 — 과목·제목 입력 후 POST /api_root/sessions/ (READY).
 * 이미 진행 중인 세션이 있으면(409) 그 세션의 측정 화면으로 이동한다.
 */
public class StartSessionActivity extends AppCompatActivity {

    // Figma 예시 과목 + 직접 입력. 과목은 자유 문자열이라 통계는 입력값 그대로 집계한다
    private static final String[] SUBJECTS = {"자료구조", "운영체제", "네트워크", "직접 입력"};
    private static final String CUSTOM = "직접 입력";

    private final List<TextView> chips = new ArrayList<>();
    private String selectedSubject = SUBJECTS[0];
    private EditText editCustomSubject;
    private EditText editTitle;
    private View customGroup;
    private Button btnStart;
    private TextView textError;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_start_session);
        editCustomSubject = findViewById(R.id.editCustomSubject);
        editTitle = findViewById(R.id.editTitle);
        customGroup = findViewById(R.id.customSubjectGroup);
        btnStart = findViewById(R.id.btnStart);
        textError = findViewById(R.id.textStartError);
        findViewById(R.id.btnClose).setOnClickListener(v -> finish());

        GridLayout grid = findViewById(R.id.subjectChips);
        float dp = getResources().getDisplayMetrics().density;
        for (String subject : SUBJECTS) {
            TextView chip = new TextView(this);
            chip.setText(subject);
            chip.setGravity(Gravity.CENTER);
            chip.setTextSize(13);
            chip.setBackgroundResource(R.drawable.sl_chip);
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams(
                    GridLayout.spec(GridLayout.UNDEFINED), GridLayout.spec(GridLayout.UNDEFINED, 1f));
            lp.width = 0;
            lp.height = (int) (44 * dp);
            lp.setMargins((int) (3 * dp), (int) (3 * dp), (int) (3 * dp), (int) (3 * dp));
            chip.setOnClickListener(v -> selectSubject(subject));
            grid.addView(chip, lp);
            chips.add(chip);
        }
        selectSubject(SUBJECTS[0]);

        TextWatcher watcher = new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            public void onTextChanged(CharSequence s, int a, int b, int c) { }
            public void afterTextChanged(Editable s) {
                updateButton();
            }
        };
        editTitle.addTextChangedListener(watcher);
        editCustomSubject.addTextChangedListener(watcher);
        btnStart.setOnClickListener(v -> start());
        loadStatus();
    }

    private void selectSubject(String subject) {
        selectedSubject = subject;
        for (TextView chip : chips) {
            boolean selected = chip.getText().toString().equals(subject);
            chip.setSelected(selected);
            chip.setTextColor(ContextCompat.getColor(this, selected ? R.color.sl_blue : R.color.sl_muted));
        }
        customGroup.setVisibility(CUSTOM.equals(subject) ? View.VISIBLE : View.GONE);
        updateButton();
    }

    private String resolvedSubject() {
        return CUSTOM.equals(selectedSubject) ? editCustomSubject.getText().toString().trim() : selectedSubject;
    }

    private void updateButton() {
        btnStart.setEnabled(!resolvedSubject().isEmpty() && !editTitle.getText().toString().trim().isEmpty());
    }

    /** 서버에 기록된 Edge 접속·카메라 상태 (Edge가 1~2초마다 보고). 고정 값이 아니라 실제 상태를 표시한다. */
    private void loadStatus() {
        StudyApi.call("GET", "/api_root/sessions/active/", null, result -> {
            TextView edge = findViewById(R.id.textEdgeStatus);
            TextView camera = findViewById(R.id.textCameraStatus);
            if (!result.ok()) {
                edge.setText("확인 실패");
                return;
            }
            try {
                JSONObject data = new JSONObject(result.body);
                boolean online = data.optBoolean("edge_online");
                edge.setText(online ? "● 연결됨" : "● 연결 안 됨");
                edge.setTextColor(ContextCompat.getColor(this, online ? R.color.sl_green : R.color.sl_orange));
                if (!online || data.isNull("camera_ok")) {
                    camera.setText("확인 불가");
                    camera.setTextColor(ContextCompat.getColor(this, R.color.sl_muted));
                } else {
                    boolean ok = data.optBoolean("camera_ok");
                    camera.setText(ok ? "● 준비됨" : "● 장애");
                    camera.setTextColor(ContextCompat.getColor(this, ok ? R.color.sl_green : R.color.sl_red));
                }
                if (!data.isNull("session")) {
                    openLive(data.getJSONObject("session").getInt("id"));  // 진행 중인 공부가 있으면 이어서 보기
                }
            } catch (JSONException e) {
                edge.setText("확인 실패");
            }
        });
    }

    private void start() {
        btnStart.setEnabled(false);
        textError.setVisibility(View.GONE);
        JSONObject body = new JSONObject();
        try {
            body.put("subject", resolvedSubject());
            body.put("title", editTitle.getText().toString().trim());
        } catch (JSONException ignored) {
        }
        StudyApi.call("POST", "/api_root/sessions/", body.toString(), result -> {
            try {
                if (result.code == 201) {
                    openLive(new JSONObject(result.body).getInt("id"));
                    return;
                }
                if (result.code == 409) {
                    openLive(new JSONObject(result.body).getJSONObject("session").getInt("id"));
                    return;
                }
            } catch (JSONException ignored) {
            }
            textError.setText(result.code == -1 ? "서버에 연결할 수 없어요. (" + result.error + ")" : "시작하지 못했어요. HTTP " + result.code);
            textError.setVisibility(View.VISIBLE);
            updateButton();
        });
    }

    private void openLive(int sessionId) {
        Intent intent = new Intent(this, LiveSessionActivity.class);
        intent.putExtra(LiveSessionActivity.EXTRA_SESSION_ID, sessionId);
        startActivity(intent);
        finish();
    }
}
