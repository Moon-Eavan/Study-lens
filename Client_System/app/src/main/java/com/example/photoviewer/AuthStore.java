package com.example.photoviewer;

import android.content.Context;
import android.content.SharedPreferences;

import java.net.HttpURLConnection;

/**
 * 추가(Phase 1, 2-1·3-2): 로그인으로 받은 보안키(토큰)를 저장하고, 모든 API 요청에 붙인다.
 *
 * - 토큰은 앱 전용 SharedPreferences에만 저장한다 (비밀번호는 저장하지 않음).
 * - 정적 API(MonitorConfigApi 등)에서도 쓸 수 있도록 init()으로 ApplicationContext를 한 번 받아 둔다.
 */
public final class AuthStore {

    private static final String PREFS = "studylens_auth";
    private static final String KEY_TOKEN = "token";
    private static final String KEY_USERNAME = "username";

    private static Context appContext;

    private AuthStore() {
    }

    public static void init(Context context) {
        appContext = context.getApplicationContext();
    }

    private static SharedPreferences prefs() {
        if (appContext == null) {
            throw new IllegalStateException("AuthStore.init()이 먼저 호출되어야 합니다.");
        }
        return appContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    public static void save(String username, String token) {
        prefs().edit().putString(KEY_USERNAME, username).putString(KEY_TOKEN, token).apply();
    }

    public static String getToken() {
        return prefs().getString(KEY_TOKEN, "");
    }

    public static String getUsername() {
        return prefs().getString(KEY_USERNAME, "");
    }

    public static boolean isLoggedIn() {
        return !getToken().isEmpty();
    }

    public static void clear() {
        prefs().edit().clear().apply();
    }

    /** DRF TokenAuthentication 형식 "Authorization: Token <key>" 헤더를 붙인다. */
    public static void authorize(HttpURLConnection conn) {
        String token = getToken();
        if (!token.isEmpty()) {
            conn.setRequestProperty("Authorization", "Token " + token);
        }
    }
}
