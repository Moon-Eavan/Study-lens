# 요구조건 (FinalTerm 보고서 v2.0 기준)

PPT 4쪽(요구조건)·8쪽(조건대비표)·12쪽(자유 기능 총괄표)의 원본 자료. 줄 번호는 **기재 시점 기준**이며, 최종 보고서 작성 전에 최신 코드로 다시 확인한다.
상태: `구현됨`(코드 있음, 검증 ID 있음) / `일부` / `미구현` / `계획`. 판정 칸은 채점자 몫이라 다루지 않는다.

## 1. 공통 요구조건

현재 = 2026-12-02 Phase 0 분석 결과 (`a7c57f3` 코드를 새 폴더 경로로 표기).

| 번호 | 원문 | 현재 상태 | 대체 | 기존 재사용 | 구현 위치 (파일 · 함수/클래스 · 줄) | 해야 할 일 | 테스트 | 증빙 | 커밋 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1-1 | YoloV5 pretrained model 사용 (대체 가능) | 구현됨 | X | O (upstream) | `Edge_System/yolov5/detect.py` · `run()` · 174 `DetectMultiBackend(weights=yolov5s.pt)` | 유지 | BEFORE-01 | B-01 | `a7c57f3` |
| 1-2 | MS COCO 80가지 객체 검출 (대체 가능) | 구현됨 | X | O (upstream) | `detect.py` · `names = model.names`(80개), `monitorconfig.py` · `MonitorConfig.__init__` 14 (`available_classes`) | 유지. F1은 person·cell phone 중심으로 판단하되 80클래스 검출은 그대로 | 2026-12-05 Edge 터미널 확인 (T6 범위 밖, 화면만) | `C-01` (80클래스 출력) | |
| 1-3 | 한 종류의 객체를 동일 객체로 보는 Change Detection (대체 가능) | 구현됨 (Phase 2에서 확장) | 확장 (기존 0→1 게시는 기본 끔) | O (강의 코드) | `Edge_System/yolov5/studylens.py` · `judge_frame()` 53, `StudyTracker.update()` 121·`_switch()` 105 / 기존 `changedetection.py` · `ChangeDetection.add()` 76 | 이유: 클래스가 나타날 때마다 게시하면 공부 1회가 11건으로 흩어짐(BEFORE-01). 사람·휴대폰 각각을 하나의 객체로 보고 존재 변화가 기준 시간 이상 이어질 때 상태 변화로 확정. 기존 방식은 `STUDYLENS_EVENT_POSTS=1`로 켤 수 있음 | T2-01, T2-03, T2-05 | `F1-01_2`, `S-09_Edge` (상태 변화 감지) | |
| 1-4 | 게시를 위한 HTTP REST API 사용 | 구현됨 (Phase 1: 토큰 인증 게시) | X | O (강의 코드) | `Edge_System/yolov5/changedetection.py` · `get_token()` 33, `auth_headers()` 51, `upload()` 130 | F2에서 세션 결과 업로드 추가 | T1-02, T1-03, T1-07 | `F1-05_4`(토큰 발급) → `L-01_4_1`(게시물 10) | |
| 1-5 | 자유 기능 | — | — | — | — | F1, F2 | | | |
| 2-1 | 사용자 보안 기능 (보안키를 이용한 로그인) | 구현됨 (Phase 1) | X | X (신규) | `Service_System/mysite/settings.py` `REST_FRAMEWORK` 153, `mysite/urls.py` `api-token-auth/` 26·`accounts/` 28, `blog/views.py` 본인 데이터 필터 | — | BEFORE-02, T1-01, T1-03, T1-05 | 적용 전 B-07, 적용 후 `C-11` (PythonAnywhere 400·401) | |
| 2-2 | Image Blog 및 관리 기능 | 구현됨 (Phase 1: 로그인·본인 글 관리·삭제 추가) | X | O (공통평가 01) | `Service_System/blog/views.py` · `post_list` 90, `post_detail` 96, `post_new` 102, `post_edit` 117, `post_delete` 134 | F2에서 공부 기록 게시물로 확장 | T1-01, T6-03 | `C-13_1~5` (수정·삭제) | |
| 2-3 | 게시를 위한 HTTP REST API 제공 | 구현됨 (Phase 1: 토큰 인증·본인 글만) | X | O | `blog/views.py` · `BlogImages` 20 (`get_queryset` 25, `perform_create` 29), `blog/urls.py` 7 | — | T1-01, T1-02, T6-02 | `C-12` (POST 201) | |
| 2-4 | Image 목록, 획득을 위한 HTTP REST API 제공 (신규) | 구현됨 (Phase 1, F2 영상 썸네일도 이 API로 제공) | X | X (신규) | `blog/views.py` · `ImageViewSet` 37 (`get_queryset` 47, `file` 55), `blog/serializers.py` · `ImageSerializer` 20, `blog/urls.py` 8 — `GET /api_root/images/`, `/images/<id>/`, `/images/<id>/file/` | F2 썸네일도 이 API로 제공 | T1-01, T1-04, T6-02 | `C-12` (목록·획득 200) | |
| 2-5 | 자유 기능 | — | — | — | — | F1, F2, F3 | | | |
| 3-1 | Image list view 기능 | 구현됨 (공통평가 01 RecyclerView, Phase 1에서 이미지 API로 데이터 교체) | X | O (공통평가 01) | `Client_System/app/src/main/java/com/example/photoviewer/MainActivity.java` `FetchPostsTask`, `ImageAdapter.java` `onBindViewHolder` 45 | Phase 5: 화면은 유지하고 설정 > "이미지 목록"으로 진입(첫 화면은 StudyLens 홈). Phase 6: 화면을 열 때 자동으로 불러오고 날짜를 한국 시각으로 표시(TS-08). 공부 기록 목록(`RecordsActivity`)도 같은 이미지 API 썸네일 사용 | T1-05, T6-03 | `C-21` (TS-08 수정 후) | |
| 3-2 | Image 목록, 획득을 위한 HTTP REST API 사용 (신규) | 구현됨 (Phase 1) | X | 일부 (기존 HttpURLConnection 코드) | `MainActivity.java` `startSync` 432(목록 API), 460(토큰), 511–515(획득 API), `DetailActivity.java` 122, `AuthStore.java`, `LoginActivity.java` `LoginTask` 75 | — | T1-05, T6-03 | `C-21`, `L-03_2` | |
| 3-3 | 공통+추가 기능 사용자 시나리오 및 UI (신규) | 구현됨 (Phase 5, PythonAnywhere 확인 완료) | X | X (Figma Make는 참고용 React 코드 → Java/XML·Django 템플릿으로 새로 작성) | Android `study/HomeActivity.java`, `BottomNav.java`, `StudySettingsActivity.java`, `LoginActivity.java`, `res/layout/activity_home.xml`·`include_bottom_nav.xml`·`activity_study_settings.xml`·`activity_login.xml` / 웹 `blog/views.py` `home` 533·`settings_page` 557, `templates/blog/base.html`(사이드바)·`home.html`·`settings.html`·`registration/login.html` | 로그인 → 홈 → 공부 시작 → 측정 → 결과 → 기록·영상 → 통계 → 설정. Figma의 동작 없는 버튼·예시 값 제거(DEV-08) | T5-01~10, SCN-01 | `S-00~16`, `S-W1~5`, `UI-01~04` | |
| 3-4 | 자유 기능 | — | — | — | — | F1, F2, F3 | | | |

### 확인되지 않은 사항

- 1-2 "80가지 객체 검출" 증빙 방법: 웹캠 실행 화면 + 모델 `names` 80개 출력 화면 (Phase 1에서 확정)
- 2-1 "보안키를 이용한 로그인"의 해석: 강의 코드의 토큰(`/api-token-auth/`) 방식으로 구현 예정
- 2-4·3-2 "획득"의 범위: 목록 + 단건 조회 + 이미지 파일 응답으로 구현 예정

## 2. 자유 기능 (최대 3개)

| 번호 | 기능 이름 | 해결하는 문제 (한 줄) | 관련 시스템 | 적용 전 측정 (실측) |
| --- | --- | --- | --- | --- |
| F1 | YOLO 기반 순공부 시간 측정 (Phase 2 구현·자동 검증, 웹캠 실측 전) | 일반 타이머는 휴대폰 사용·자리 비움까지 공부 시간으로 센다 | Edge / Service / Client | 5분 시나리오(정답 순공부 180초)에서 기존 시스템은 시간을 계산하지 못하고 게시물 11건만 생성, 2초 휴대폰 노출도 즉시 게시 (BEFORE-01) |
| F2 | 공부 세션 기반 전체 영상 자동 기록 (Phase 3 구현·자동 검증, 웹캠·PA 실측 전) | 기존 변화 기반 게시로는 공부 1회를 하나의 영상·기록으로 관리할 수 없다 | Edge / Service / Client | 300초 중 클립 64.8초(21.6%)만 남음, 서버 중단 시 5건 모두 유실·재전송 없음, 기존 자체 저장 영상은 305초 실행이 68.8초로 기록됨 (BEFORE-01·03·04) |
| F3 | 공부 패턴 분석 및 통계 시각화 (Phase 4 구현·자동 검증, PA 확인 전) | 개별 기록만으로는 누적 시간과 습관을 파악할 수 없다 | Service / Client | 게시물에 시간·상태 필드가 없어 통계 불가 (BEFORE-01, B-03) |

F1 새로 작성한 파일: `Edge_System/yolov5/studylens.py`, `test_studylens.py`, `Service_System/blog/study.py`(+`models.py` `StudySession`·`UserSettings`, 세션 API), `Client_System/.../study/` 7개 파일·레이아웃 3개. 수정한 기존 파일: `changedetection.py`, `detect.py`(1줄), `blog/views.py`·`serializers.py`·`urls.py`, `MainActivity.java`.

F3 새로 작성한 파일: `Service_System/blog/stats.py`, `templates/blog/stats.html`, `templatetags/studylens_extras.py`, `Client_System/.../study/StatsActivity.java`·`StatsCharts.java`, 레이아웃 2개. 수정한 기존 파일: `blog/views.py`·`urls.py`·`tests.py`·`base.html`·`style.css`, `MainActivity.java`.

F2 새로 작성한 파일: `Edge_System/yolov5/studyrecorder.py`, `studyupload.py`, `test_studyrecorder.py`, `Service_System/blog/video.py`, 템플릿 `record_list.html`·`record_detail.html`, `Client_System/.../study/RecordsActivity.java`·`RecordDetailActivity.java`·`UploadStatus.java`, 레이아웃 5개. 수정한 기존 파일: `studylens.py`(F1), `blog/models.py`·`views.py`·`serializers.py`·`urls.py`·`signals.py`·`settings.py`, `SessionResultActivity.java`, `MainActivity.java`.

세부 기능 목록과 상태 정의는 사용자 지시서 §7을 따르며, 구현 결과는 `development-log.md`·`test-results.md`에 기록한다.

## 3. 자유 기능으로 세지 않는 기존 기능

| 출처 | 기능 | 현재 처리 |
| --- | --- | --- |
| 공통평가 01 (Android) | 검색, 정렬, 즐겨찾기, 오프라인 캐시(Room), 15분 주기 새 게시물 알림(WorkManager), 직접 업로드 | 유지 여부는 Phase 5 UI 이식 때 결정. 새 기능으로 기재하지 않음 |
| 공통평가 02 ID 10 기능 A | 원격 감시 설정(`MonitorConfig`, 대상 클래스·신뢰도·재등록 대기, Edge heartbeat·온라인 표시) | Edge 연결 상태 확인 기반으로 재사용. F1의 일부로 새로 만든 부분만 F1에 기재 |
| 공통평가 02 ID 10 기능 B | 이벤트 클립 녹화 + 보관 정책(감지 전후 약 6초 mp4, 용량 FIFO) | F2와 구분: B는 이벤트 조각 클립, F2는 세션 전체 영상 1개 + 세션 기록 1건. 인코딩·파일 정리 코드 재사용 부분을 명시 |
| 강의 Ch08 | `ChangeDetection` 0→1 게시, `detect.py` 훅 5곳 | 1-3·1-4 공통 기능 |
| upstream YOLOv5 | `runs/detect/expN/0.mp4` 실행 영상 저장 | F2와 구분: 로컬 전용·시간 불일치(BEFORE-04) |
