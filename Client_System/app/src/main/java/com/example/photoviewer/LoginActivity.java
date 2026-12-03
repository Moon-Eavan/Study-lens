package com.example.photoviewer;

import android.content.Intent;
import android.os.AsyncTask;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;

/**
 * 추가(Phase 1, 2-1·3-3): 로그인 화면. POST /api-token-auth/ (username, password) → 토큰을 AuthStore에 저장.
 * 이미 토큰이 있으면 바로 홈 화면으로 간다. (Phase 5) Figma Login 디자인 적용.
 */
public class LoginActivity extends AppCompatActivity {

    private EditText editUsername;
    private EditText editPassword;
    private TextView textError;
    private Button btnLogin;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        AuthStore.init(this);
        if (AuthStore.isLoggedIn()) {
            openMain();
            return;
        }
        setContentView(R.layout.activity_login);
        editUsername = findViewById(R.id.editUsername);
        editPassword = findViewById(R.id.editPassword);
        textError = findViewById(R.id.textLoginError);
        btnLogin = findViewById(R.id.btnLogin);
        btnLogin.setOnClickListener(this::onClickLogin);
    }

    private void onClickLogin(View v) {
        String username = editUsername.getText().toString().trim();
        String password = editPassword.getText().toString();
        if (username.isEmpty() || password.isEmpty()) {
            showError(getString(R.string.login_error_empty));
            return;
        }
        btnLogin.setEnabled(false);
        textError.setVisibility(View.GONE);
        new LoginTask(username, password).execute();
    }

    private void showError(String message) {
        textError.setText(message);
        textError.setVisibility(View.VISIBLE);
    }

    private void openMain() {
        // 수정(Phase 5): 로그인 후 첫 화면을 Photo Blog 목록에서 StudyLens 홈으로 변경 (이미지 목록은 설정 > 이미지 목록)
        startActivity(new Intent(this, com.example.photoviewer.study.HomeActivity.class));
        finish();
    }

    /** 결과: 토큰(성공) 또는 null + errorMessage. */
    private class LoginTask extends AsyncTask<Void, Void, String> {
        private final String username;
        private final String password;
        private String errorMessage;

        LoginTask(String username, String password) {
            this.username = username;
            this.password = password;
        }

        @Override
        protected String doInBackground(Void... voids) {
            HttpURLConnection conn = null;
            try {
                conn = (HttpURLConnection) new URL(ApiConfig.BASE_URL + "/api-token-auth/").openConnection();
                conn.setRequestMethod("POST");
                conn.setConnectTimeout(5000);
                conn.setReadTimeout(5000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Accept", "application/json");
                conn.setRequestProperty("Content-Type", "application/x-www-form-urlencoded; charset=utf-8");
                String body = "username=" + URLEncoder.encode(username, "UTF-8")
                        + "&password=" + URLEncoder.encode(password, "UTF-8");
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.getBytes("UTF-8"));
                }
                int code = conn.getResponseCode();
                if (code == HttpURLConnection.HTTP_OK) {
                    return new JSONObject(readAll(conn.getInputStream())).getString("token");
                }
                // 400: 아이디·비밀번호 불일치 (DRF obtain_auth_token)
                errorMessage = code == HttpURLConnection.HTTP_BAD_REQUEST
                        ? getString(R.string.login_error_invalid) : "HTTP " + code;
            } catch (IOException | JSONException e) {
                errorMessage = getString(R.string.login_error_network) + " (" + e.getMessage() + ")";
            } finally {
                if (conn != null) {
                    conn.disconnect();
                }
            }
            return null;
        }

        @Override
        protected void onPostExecute(String token) {
            btnLogin.setEnabled(true);
            if (token != null) {
                AuthStore.save(username, token);
                openMain();
            } else {
                showError(errorMessage);
            }
        }
    }

    private static String readAll(InputStream is) throws IOException {
        StringBuilder sb = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(is, "UTF-8"))) {
            String line;
            while ((line = reader.readLine()) != null) {
                sb.append(line);
            }
        }
        return sb.toString();
    }
}
