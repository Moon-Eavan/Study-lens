package com.example.photoviewer;

public final class ApiConfig {

    private ApiConfig() {
    }

    // 서버 주소는 이 한 줄에서만 관리한다 (다른 파일 수정 불필요).
    // 로컬 개발(에뮬레이터 → 노트북 runserver): "http://10.0.2.2:8000"
    // PythonAnywhere 클라우드: "https://hoynola.pythonanywhere.com" (StudyLens 배포 후 전환)
    public static final String BASE_URL = "https://hoyno.pythonanywhere.com";
}
