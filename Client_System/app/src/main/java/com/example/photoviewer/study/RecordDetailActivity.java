package com.example.photoviewer.study;

import android.media.MediaPlayer;
import android.media.PlaybackParams;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.ProgressBar;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.VideoView;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * 추가(Phase 3, F2): 공부 기록 상세.
 * - 영상: GET /api_root/sessions/<id>/video/ (토큰 헤더, 서버가 Range 206으로 응답해 위치 이동 가능), 배속 0.5~2×
 * - 감지 이벤트: 세션 timeline의 휴대폰·자리 비움·측정 불가 구간. 누르면 그 시작 위치로 이동해 재생
 *   (녹화가 실제 경과 시간 기준이라 영상 위치 = 세션 경과 초)
 * - 수정: PUT {subject, title}, 삭제: DELETE (확인 후)
 */
public class RecordDetailActivity extends AppCompatActivity {

    private static final float[] SPEEDS = {1.0f, 1.5f, 2.0f, 0.5f};
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int sessionId;
    private JSONObject session;
    private VideoView videoView;
    private MediaPlayer player;
    private SeekBar seekBar;
    private TextView btnPlay, btnSpeed, textPosition, textVideoMessage, btnRetry;
    private View layoutVideoMessage;
    private ProgressBar progressUpload;
    private int speedIndex;
    private boolean videoLoaded;
    private boolean userSeeking;

    private final Runnable progressTask = new Runnable() {
        @Override
        public void run() {
            if (player != null && !userSeeking) {
                int pos = videoView.getCurrentPosition();
                int dur = videoView.getDuration();
                seekBar.setMax(Math.max(dur, 1));
                seekBar.setProgress(pos);
                textPosition.setText(TimeFormat.playback(pos) + " / " + TimeFormat.playback(dur));
                btnPlay.setText(videoView.isPlaying() ? "❚❚" : "▶");
            }
            handler.postDelayed(this, 500);
        }
    };

    // 영상 업로드가 끝나지 않았으면 2초마다 다시 확인 (업로드 진행률 표시)
    private final Runnable reloadTask = this::load;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_record_detail);
        sessionId = getIntent().getIntExtra(LiveSessionActivity.EXTRA_SESSION_ID, -1);
        videoView = findViewById(R.id.videoView);
        seekBar = findViewById(R.id.seekBar);
        btnPlay = findViewById(R.id.btnPlay);
        btnSpeed = findViewById(R.id.btnSpeed);
        textPosition = findViewById(R.id.textPosition);
        textVideoMessage = findViewById(R.id.textVideoMessage);
        layoutVideoMessage = findViewById(R.id.layoutVideoMessage);
        progressUpload = findViewById(R.id.progressUpload);
        btnRetry = findViewById(R.id.btnRetryUpload);

        findViewById(R.id.btnClose).setOnClickListener(v -> finish());
        findViewById(R.id.btnMenu).setOnClickListener(this::showMenu);
        btnPlay.setOnClickListener(v -> {
            if (player == null) return;
            if (videoView.isPlaying()) videoView.pause(); else videoView.start();
        });
        btnSpeed.setOnClickListener(v -> {
            speedIndex = (speedIndex + 1) % SPEEDS.length;
            applySpeed();
        });
        seekBar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar s, int progress, boolean fromUser) {
                if (fromUser) textPosition.setText(TimeFormat.playback(progress) + " / " + TimeFormat.playback(videoView.getDuration()));
            }

            public void onStartTrackingTouch(SeekBar s) {
                userSeeking = true;
            }

            public void onStopTrackingTouch(SeekBar s) {
                userSeeking = false;
                if (player != null) videoView.seekTo(s.getProgress());
            }
        });
        btnRetry.setOnClickListener(v -> StudyApi.call("POST", "/api_root/sessions/" + sessionId + "/video/retry/", "{}",
                r -> Toast.makeText(this, r.ok() ? "Edge에 업로드 재시도를 요청했어요." : "요청 실패: HTTP " + r.code,
                        Toast.LENGTH_SHORT).show()));
        load();
    }

    @Override
    protected void onResume() {
        super.onResume();
        handler.post(progressTask);
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacks(progressTask);
        handler.removeCallbacks(reloadTask);
        if (videoView.isPlaying()) videoView.pause();
    }

    private void load() {
        StudyApi.call("GET", "/api_root/sessions/" + sessionId + "/", null, result -> {
            if (!result.ok()) {
                // 수정(Phase 6, TS-09): 한 번 실패하면 다시 확인하지 않던 문제 → 3초 뒤 다시 확인 (onPause에서 취소)
                textVideoMessage.setText(result.code < 0
                        ? "서버에 연결할 수 없어요. 다시 확인하는 중…" : "기록을 불러오지 못했어요. HTTP " + result.code);
                handler.removeCallbacks(reloadTask);
                handler.postDelayed(reloadTask, 3000);
                return;
            }
            try {
                session = new JSONObject(result.body);
                render();
            } catch (JSONException ignored) {
            }
        });
    }

    private void render() {
        double total = session.optDouble("total_sec", 0);
        ((TextView) findViewById(R.id.textSubject)).setText(session.optString("subject"));
        ((TextView) findViewById(R.id.textTitle)).setText(session.optString("title"));
        ((TextView) findViewById(R.id.textDate)).setText(
                TimeFormat.dateRange(session.optString("started_at"), session.optString("ended_at")));

        TimelineView timeline = findViewById(R.id.timelineView);
        timeline.setEmptyColor(0xFFEDF0F4);
        timeline.setTimeline(session.optJSONArray("timeline"), total);
        Date start = TimeFormat.parseIso(session.optString("started_at"));
        Date end = TimeFormat.parseIso(session.optString("ended_at"));
        SimpleDateFormat hm = new SimpleDateFormat("HH:mm", Locale.KOREA);
        ((TextView) findViewById(R.id.textTimelineStart)).setText(start != null ? hm.format(start) : "");
        ((TextView) findViewById(R.id.textTimelineEnd)).setText(end != null ? hm.format(end) : "");
        renderEvents(session.optJSONArray("timeline"));

        ((TextView) findViewById(R.id.textSummaryStudy)).setText("순공부 시간  " + TimeFormat.korean(session.optDouble("study_sec", 0))
                + "\n전체 시간의 " + session.optDouble("study_ratio", 0) + "%");
        ((TextView) findViewById(R.id.textSumTotal)).setText(TimeFormat.korean(total));
        ((TextView) findViewById(R.id.textSumPhone)).setText(TimeFormat.korean(session.optDouble("phone_sec", 0)) + " · " + session.optInt("phone_count") + "회");
        ((TextView) findViewById(R.id.textSumAway)).setText(TimeFormat.korean(session.optDouble("away_sec", 0)) + " · " + session.optInt("away_count") + "회");
        ((TextView) findViewById(R.id.textSumUnavailable)).setText(TimeFormat.korean(session.optDouble("unavailable_sec", 0)));
        ((TextView) findViewById(R.id.textSumLongest)).setText(TimeFormat.korean(session.optDouble("longest_study_sec", 0)));
        renderVideo();
    }

    private void renderVideo() {
        UploadStatus upload = UploadStatus.of(session);
        String videoUrl = session.isNull("video_url") ? null : session.optString("video_url");
        if (videoUrl != null) {
            if (!videoLoaded) startVideo(videoUrl);
            return;
        }
        layoutVideoMessage.setVisibility(View.VISIBLE);
        String state = session.optString("upload_status");
        if ("NONE".equals(state) && !session.optBoolean("video_expected")
                && "DONE".equals(session.optString("status"))) {  // 수정(TS-05)
            textVideoMessage.setText("이 기록에는 녹화 영상이 없어요.");
            progressUpload.setVisibility(View.GONE);
            btnRetry.setVisibility(View.GONE);
            return;
        }
        if ("EXPIRED".equals(state)) {
            textVideoMessage.setText("보관 용량 정책으로 영상이 삭제되었어요.\n측정 기록과 대표 이미지는 남아 있어요.");
            progressUpload.setVisibility(View.GONE);
            return;
        }
        textVideoMessage.setText(upload.failed
                ? "영상 업로드가 지연되고 있어요.\n녹화 원본은 Edge에 보존되어 있어 다시 시도할 수 있어요."
                : ("UPLOADING".equals(state) ? "영상 업로드 중 " + Math.round(session.optDouble("upload_progress", 0)) + "%"
                : "녹화 영상을 정리하고 있어요"));
        progressUpload.setVisibility("UPLOADING".equals(state) ? View.VISIBLE : View.GONE);
        progressUpload.setProgress((int) Math.round(session.optDouble("upload_progress", 0) * 10));
        btnRetry.setVisibility(upload.failed ? View.VISIBLE : View.GONE);
        handler.removeCallbacks(reloadTask);
        handler.postDelayed(reloadTask, 2000);
    }

    private void startVideo(String url) {
        videoLoaded = true;
        Map<String, String> headers = new HashMap<>();
        headers.put("Authorization", "Token " + AuthStore.getToken());  // 영상도 본인만 (토큰 인증)
        videoView.setVideoURI(Uri.parse(url), headers);
        videoView.setOnPreparedListener(mp -> {
            player = mp;
            layoutVideoMessage.setVisibility(View.GONE);
            // 영상 비율에 맞게 높이 조정 (녹화 640×360)
            ViewGroup.LayoutParams lp = findViewById(R.id.videoFrame).getLayoutParams();
            int width = findViewById(R.id.videoFrame).getWidth();
            if (mp.getVideoWidth() > 0 && width > 0) {
                lp.height = width * mp.getVideoHeight() / mp.getVideoWidth();
                findViewById(R.id.videoFrame).setLayoutParams(lp);
            }
            applySpeed();
            seekBar.setMax(mp.getDuration());
            textPosition.setText("00:00 / " + TimeFormat.playback(mp.getDuration()));
        });
        videoView.setOnErrorListener((mp, what, extra) -> {
            layoutVideoMessage.setVisibility(View.VISIBLE);
            textVideoMessage.setText("영상을 재생할 수 없어요 (오류 " + what + "/" + extra + ")");
            return true;
        });
    }

    private void applySpeed() {
        btnSpeed.setText(SPEEDS[speedIndex] + "×");
        if (player == null) return;
        try {
            boolean wasPlaying = videoView.isPlaying();
            PlaybackParams params = player.getPlaybackParams().setSpeed(SPEEDS[speedIndex]);
            player.setPlaybackParams(params);
            if (!wasPlaying) player.pause();  // setPlaybackParams는 재생을 시작하므로 원래 상태로
        } catch (IllegalStateException | IllegalArgumentException e) {
            Toast.makeText(this, "배속을 바꿀 수 없어요.", Toast.LENGTH_SHORT).show();
        }
    }

    /** timeline에서 휴대폰·자리 비움·측정 불가 구간을 이벤트로 만든다. 누르면 그 위치로 이동해 재생. */
    private void renderEvents(JSONArray timeline) {
        LinearLayout container = findViewById(R.id.layoutEvents);
        container.removeAllViews();
        int count = 0;
        LayoutInflater inflater = LayoutInflater.from(this);
        if (timeline != null) {
            for (int i = 0; i < timeline.length(); i++) {
                JSONArray seg = timeline.optJSONArray(i);
                if (seg == null) continue;
                StudyState state = StudyState.from(seg.optString(0));
                if (state == null || state == StudyState.STUDYING) continue;
                double startSec = seg.optDouble(1);
                double length = seg.optDouble(2) - startSec;
                if (length <= 0) continue;
                count++;
                View row = inflater.inflate(R.layout.item_event, container, false);
                ((TextView) row.findViewById(R.id.textEventTime)).setText(TimeFormat.clock(startSec));
                TextView label = row.findViewById(R.id.textEventLabel);
                label.setText(state.label + " · " + TimeFormat.korean(length));
                label.setTextColor(ContextCompat.getColor(this, state.barColor));
                ((TextView) row.findViewById(R.id.textEventHint)).setText("선택하면 " + TimeFormat.korean(startSec) + " 위치로 이동");
                row.setOnClickListener(v -> seekToEvent(startSec));
                container.addView(row);
            }
        }
        ((TextView) findViewById(R.id.textEventsTitle)).setText("감지 이벤트  " + count);
        if (count == 0) {
            TextView none = new TextView(this);
            none.setText("휴대폰 감지·자리 비움 없이 공부했어요.");
            none.setTextColor(ContextCompat.getColor(this, R.color.sl_muted));
            none.setTextSize(12);
            none.setPadding(0, 16, 0, 0);
            container.addView(none);
        }
    }

    private void seekToEvent(double startSec) {
        if (player == null) {
            Toast.makeText(this, "영상이 준비되면 이동할 수 있어요.", Toast.LENGTH_SHORT).show();
            return;
        }
        videoView.seekTo((int) Math.round(startSec * 1000));
        videoView.start();
    }

    private void showMenu(View anchor) {
        PopupMenu menu = new PopupMenu(this, anchor);
        menu.getMenu().add(0, 1, 0, "기록 수정");
        menu.getMenu().add(0, 2, 1, "기록 삭제");
        menu.setOnMenuItemClickListener(item -> {
            if (item.getItemId() == 1) editRecord(); else confirmDelete();
            return true;
        });
        menu.show();
    }

    private void editRecord() {
        if (session == null) return;
        View form = LayoutInflater.from(this).inflate(R.layout.dialog_edit_record, null);
        EditText subject = form.findViewById(R.id.editSubject);
        EditText title = form.findViewById(R.id.editTitle);
        subject.setText(session.optString("subject"));
        title.setText(session.optString("title"));
        new AlertDialog.Builder(this)
                .setTitle("기록 수정")
                .setView(form)
                .setNegativeButton("취소", null)
                .setPositiveButton("저장", (d, w) -> {
                    JSONObject body = new JSONObject();
                    try {
                        body.put("subject", subject.getText().toString().trim());
                        body.put("title", title.getText().toString().trim());
                    } catch (JSONException ignored) {
                    }
                    // HttpURLConnection은 PATCH를 지원하지 않아 PUT (서버는 과목·제목만 수정 가능)
                    StudyApi.call("PUT", "/api_root/sessions/" + sessionId + "/", body.toString(), r -> {
                        if (r.ok()) {
                            Toast.makeText(this, "수정했어요.", Toast.LENGTH_SHORT).show();
                            load();
                        } else {
                            Toast.makeText(this, "수정 실패: " + r.body, Toast.LENGTH_LONG).show();
                        }
                    });
                })
                .show();
    }

    private void confirmDelete() {
        new AlertDialog.Builder(this)
                .setTitle("기록을 삭제할까요?")
                .setMessage("녹화 영상, 대표 이미지, 측정 기록이 모두 삭제되며 되돌릴 수 없어요. 통계에서도 빠져요.")
                .setNegativeButton("취소", null)
                .setPositiveButton("삭제", (d, w) -> StudyApi.call("DELETE", "/api_root/sessions/" + sessionId + "/", null, r -> {
                    if (r.code == 204) {
                        Toast.makeText(this, "기록을 삭제했어요.", Toast.LENGTH_SHORT).show();
                        finish();
                    } else {
                        Toast.makeText(this, "삭제 실패: HTTP " + r.code, Toast.LENGTH_LONG).show();
                    }
                }))
                .show();
    }
}
