package com.example.photoviewer.study;

import android.app.DatePickerDialog;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.LruCache;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.Spinner;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import com.example.photoviewer.AuthStore;
import com.example.photoviewer.R;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * 추가(Phase 3, F2): 공부 기록 목록 — GET /api_root/sessions/?subject=&date=&q= (서버에서 필터·검색).
 * 썸네일은 이미지 획득 API(/api_root/images/<id>/file/, 토큰 인증)로 받는다 (3-2).
 */
public class RecordsActivity extends AppCompatActivity {

    private static final String ALL_SUBJECTS = "전체 과목";
    private final List<JSONObject> records = new ArrayList<>();
    private final Set<String> knownSubjects = new LinkedHashSet<>();
    private final LruCache<String, Bitmap> thumbs = new LruCache<>(40);
    private RecordAdapter adapter;
    private Spinner spinnerSubject;
    private ArrayAdapter<String> subjectAdapter;
    private TextView btnDate, textEmpty;
    private EditText editSearch;
    private String selectedDate;   // yyyy-MM-dd (한국 시간 기준)
    private String selectedSubject;
    private int requestSeq;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        setContentView(R.layout.activity_records);
        BottomNav.attach(this, BottomNav.RECORDS);  // 수정(Phase 5): 뒤로 버튼 대신 하단 내비게이션 탭
        btnDate = findViewById(R.id.btnDate);
        textEmpty = findViewById(R.id.textEmpty);
        editSearch = findViewById(R.id.editSearch);
        spinnerSubject = findViewById(R.id.spinnerSubject);

        RecyclerView recycler = findViewById(R.id.recyclerRecords);
        recycler.setLayoutManager(new LinearLayoutManager(this));
        adapter = new RecordAdapter();
        recycler.setAdapter(adapter);

        subjectAdapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, new ArrayList<>());
        subjectAdapter.add(ALL_SUBJECTS);
        spinnerSubject.setAdapter(subjectAdapter);
        spinnerSubject.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            @Override
            public void onItemSelected(AdapterView<?> parent, View view, int position, long id) {
                String value = subjectAdapter.getItem(position);
                String next = ALL_SUBJECTS.equals(value) ? null : value;
                if (next == null ? selectedSubject != null : !next.equals(selectedSubject)) {
                    selectedSubject = next;
                    load();
                }
            }

            @Override
            public void onNothingSelected(AdapterView<?> parent) { }
        });

        btnDate.setOnClickListener(v -> pickDate());
        btnDate.setOnLongClickListener(v -> {  // 길게 누르면 날짜 필터 해제
            selectedDate = null;
            btnDate.setText("📅 전체 날짜");
            load();
            return true;
        });
        editSearch.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            public void onTextChanged(CharSequence s, int a, int b, int c) { }
            public void afterTextChanged(Editable s) {
                load();
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        load();  // 상세 화면에서 수정·삭제 후 돌아오면 다시 불러온다
    }

    private void pickDate() {
        Calendar c = Calendar.getInstance();
        new DatePickerDialog(this, (view, y, m, d) -> {
            selectedDate = String.format(Locale.US, "%04d-%02d-%02d", y, m + 1, d);
            btnDate.setText(String.format(Locale.KOREA, "📅 %d월 %d일  ✕", m + 1, d));
            load();
        }, c.get(Calendar.YEAR), c.get(Calendar.MONTH), c.get(Calendar.DAY_OF_MONTH)).show();
        // 날짜 필터 해제는 버튼을 길게 누른다
    }

    private void load() {
        StringBuilder path = new StringBuilder("/api_root/sessions/?");
        try {
            if (selectedSubject != null) path.append("subject=").append(URLEncoder.encode(selectedSubject, "UTF-8")).append('&');
            if (selectedDate != null) path.append("date=").append(selectedDate).append('&');
            String q = editSearch.getText().toString().trim();
            if (!q.isEmpty()) path.append("q=").append(URLEncoder.encode(q, "UTF-8"));
        } catch (java.io.UnsupportedEncodingException ignored) {
        }
        final int seq = ++requestSeq;
        StudyApi.call("GET", path.toString(), null, result -> {
            if (seq != requestSeq) return;  // 늦게 도착한 이전 검색 결과는 버린다
            records.clear();
            if (result.ok()) {
                try {
                    JSONArray array = new JSONArray(result.body);
                    for (int i = 0; i < array.length(); i++) {
                        JSONObject s = array.getJSONObject(i);
                        records.add(s);
                        knownSubjects.add(s.optString("subject"));
                    }
                } catch (JSONException ignored) {
                }
            }
            refreshSubjects();
            adapter.notifyDataSetChanged();
            textEmpty.setVisibility(records.isEmpty() ? View.VISIBLE : View.GONE);
            if (!result.ok()) textEmpty.setText("기록을 불러오지 못했어요. " + (result.code == -1 ? result.error : "HTTP " + result.code));
            updateSummary();
        });
    }

    private void refreshSubjects() {
        for (String subject : knownSubjects) {
            if (subjectAdapter.getPosition(subject) < 0) subjectAdapter.add(subject);
        }
    }

    /** 현재 목록 기준 합계 (서버 측정값의 합, 고정 값 아님) */
    private void updateSummary() {
        double study = 0, ratioSum = 0;
        int done = 0;
        for (JSONObject s : records) {
            study += s.optDouble("study_sec", 0);
            if (s.optDouble("total_sec", 0) > 0) {
                ratioSum += s.optDouble("study_ratio", 0);
                done++;
            }
        }
        ((TextView) findViewById(R.id.textSumStudy)).setText(TimeFormat.korean(study));
        ((TextView) findViewById(R.id.textSumCount)).setText(records.size() + "회");
        ((TextView) findViewById(R.id.textSumRatio)).setText(done > 0 ? Math.round(ratioSum / done * 10) / 10.0 + "%" : "-");
    }

    private void loadThumb(String url, ImageView view) {
        view.setTag(url);
        Bitmap cached = thumbs.get(url);
        if (cached != null) {
            view.setImageBitmap(cached);
            return;
        }
        view.setImageDrawable(null);
        StudyApi.getBytes(url, result -> {
            if (!result.ok() || result.bytes == null) return;
            Bitmap bitmap = BitmapFactory.decodeByteArray(result.bytes, 0, result.bytes.length);
            if (bitmap == null) return;
            thumbs.put(url, bitmap);
            if (url.equals(view.getTag())) view.setImageBitmap(bitmap);
        });
    }

    private class RecordAdapter extends RecyclerView.Adapter<RecordAdapter.Holder> {
        class Holder extends RecyclerView.ViewHolder {
            final ImageView thumb;
            final TextView duration, subject, upload, title, date, study, ratio;

            Holder(View v) {
                super(v);
                thumb = v.findViewById(R.id.imageThumb);
                duration = v.findViewById(R.id.textDuration);
                subject = v.findViewById(R.id.textSubject);
                upload = v.findViewById(R.id.textUpload);
                title = v.findViewById(R.id.textTitle);
                date = v.findViewById(R.id.textDate);
                study = v.findViewById(R.id.textStudy);
                ratio = v.findViewById(R.id.textRatio);
            }
        }

        @NonNull
        @Override
        public Holder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            return new Holder(LayoutInflater.from(parent.getContext()).inflate(R.layout.item_record, parent, false));
        }

        @Override
        public void onBindViewHolder(@NonNull Holder h, int position) {
            JSONObject s = records.get(position);
            h.subject.setText(s.optString("subject"));
            h.title.setText(s.optString("title"));
            h.date.setText(TimeFormat.dateRange(s.optString("started_at", s.optString("created_at")), s.optString("ended_at")));
            h.duration.setText(TimeFormat.clock(s.optDouble("total_sec", 0)));
            h.study.setText(TimeFormat.korean(s.optDouble("study_sec", 0)));
            h.ratio.setText(s.optDouble("study_ratio", 0) + "%");
            UploadStatus upload = UploadStatus.of(s);
            h.upload.setText(upload.label);
            h.upload.setTextColor(ContextCompat.getColor(RecordsActivity.this, upload.color));
            if (!s.isNull("thumbnail_url")) {
                loadThumb(s.optString("thumbnail_url"), h.thumb);
            } else {
                h.thumb.setImageDrawable(null);
            }
            h.itemView.setOnClickListener(v -> {
                Intent intent = new Intent(RecordsActivity.this, RecordDetailActivity.class);
                intent.putExtra(LiveSessionActivity.EXTRA_SESSION_ID, s.optInt("id"));
                startActivity(intent);
            });
        }

        @Override
        public int getItemCount() {
            return records.size();
        }
    }
}
