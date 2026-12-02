package com.example.photoviewer.study;

import android.os.Handler;
import android.os.Looper;

import com.example.photoviewer.ApiConfig;
import com.example.photoviewer.AuthStore;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 추가(Phase 2, F1): StudyLens 서버 API 호출 도우미.
 * 모든 요청에 토큰(AuthStore)을 붙이고, 결과는 메인 스레드 콜백으로 돌려준다.
 */
public final class StudyApi {

    public static class Result {
        public int code;          // HTTP 상태 코드 (네트워크 오류면 -1)
        public String body = "";
        public byte[] bytes;
        public String error;

        public boolean ok() {
            return code >= 200 && code < 300;
        }
    }

    public interface Callback {
        void done(Result result);
    }

    private static final ExecutorService POOL = Executors.newFixedThreadPool(3);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private StudyApi() {
    }

    /** path는 "/api_root/..."처럼 서버 기준 경로, 또는 http로 시작하는 전체 주소. */
    public static void call(String method, String path, String jsonBody, Callback callback) {
        POOL.execute(() -> {
            Result result = request(method, path, jsonBody, false);
            MAIN.post(() -> callback.done(result));
        });
    }

    public static void getBytes(String url, Callback callback) {
        POOL.execute(() -> {
            Result result = request("GET", url, null, true);
            MAIN.post(() -> callback.done(result));
        });
    }

    private static Result request(String method, String path, String jsonBody, boolean binary) {
        Result result = new Result();
        HttpURLConnection conn = null;
        try {
            String url = path.startsWith("http") ? path : ApiConfig.BASE_URL + path;
            conn = (HttpURLConnection) new URL(url).openConnection();
            conn.setRequestMethod(method);
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(8000);
            conn.setRequestProperty("Accept", "application/json");
            AuthStore.authorize(conn);
            if (jsonBody != null) {
                conn.setDoOutput(true);
                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(jsonBody.getBytes(StandardCharsets.UTF_8));
                }
            }
            result.code = conn.getResponseCode();
            InputStream is = result.ok() ? conn.getInputStream() : conn.getErrorStream();
            byte[] data = is != null ? readAll(is) : new byte[0];
            if (binary) {
                result.bytes = data;
            } else {
                result.body = new String(data, StandardCharsets.UTF_8);
            }
        } catch (IOException e) {
            result.code = -1;
            result.error = e.getMessage();
        } finally {
            if (conn != null) {
                conn.disconnect();
            }
        }
        return result;
    }

    private static byte[] readAll(InputStream is) throws IOException {
        try (InputStream in = is; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            int n;
            while ((n = in.read(buffer)) != -1) {
                out.write(buffer, 0, n);
            }
            return out.toByteArray();
        }
    }
}
