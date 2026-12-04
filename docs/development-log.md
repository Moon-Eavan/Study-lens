# 개발 기록

작업 단위마다 실제 `git diff`를 확인하고 기록한다. 파일명만 나열하지 않고 어떤 코드를 왜 바꿨는지 쓴다.
줄 번호는 기록 시점 기준이며 최종 보고서 전에 최신 코드로 다시 확인한다.

## DEV-00 — 2026-12-02 · 외부 원본 코드 가져오기 (`a7c57f3`)

| 항목 | 내용 |
| --- | --- |
| 관련 | PPT 17쪽 "외부 원본 코드 가져오기" (본인 신규 작업과 분리된 커밋) |
| 내용 | 공통평가 02 저장소 `Moon-Eavan/AI-Intrusion-Detection@164d2de`의 추적 파일 259개를 그대로 가져옴 (보고서 .docx 제외). `diff -rq`로 동일성 확인 (Git 제외 파일 `.coverage`·`htmlcov`·`.vscode`만 차이) |
| 포함된 원본 출처 | YOLOv5 upstream `ultralytics/yolov5@e128e595e13c39faecaf2d5ccd3a14daeb2ff40a` (AGPL-3.0, `LICENSE` 유지), 강의 Ch08 `changedetection.py`·`detect.py` 훅, 공통평가 01 `Moon-Eavan/Mobile-Webservice`(Django·Android), 공통평가 02 ID 10 기능 A·B |
| 커밋 | `a7c57f3` (사용자) |

## DEV-01 — 2026-12-02 · 적용 전 측정 (코드 변경 없음)

| 항목 | 내용 |
| --- | --- |
| 관련 | PPT 7쪽, 14쪽 F1·F2·F3 적용 전, 2-1 비교 |
| 내용 | `a7c57f3` 코드 그대로 로컬 실행·측정. 결과 `test-results.md` BEFORE-01~04, 캡처 B-01~B-08 |
| 코드 변경 | 없음 |

## DEV-02 — 2026-12-02 · 제출 폴더 구조와 문서 정리

| 항목 | 내용 |
| --- | --- |
| 관련 | PPT 22쪽 폴더 형식, 개발 관리 문서 |
| 이동 (`git mv`, 이력 유지) | `YOLOv5/` → `Edge_System/yolov5/`, `PhotoBlogServer/` → `Service_System/`, `PhotoViewer/` → `Client_System/` (245개 파일 이름 변경) |
| 이동 (문서 보관) | 루트 `CLAUDE.md`·`README.md`, `docs/` 8개(ASSIGNMENT, IMPLEMENTATION_PLAN, EXTRA_FEATURES, REPORT_CHECKLIST, REPORT_DRAFT, PROJECT_STRUCTURE, ANDROID_FEATURES, YOLOV5_INTEGRATION) → `docs/archive/common-evaluation-02/`. `docs/ch08.md` → `docs/reference/ch08.md` |
| 수정 | `.gitignore` 22·25·28·29·32행 `PhotoBlogServer/` → `Service_System/` (DB·media·coverage·staticfiles 제외 경로를 새 폴더에 맞춤) |
| 추가 | `CLAUDE.md`(StudyLens 지침), `README.md`, `.env.example`, `docs/`의 requirements·architecture·implementation-plan·development-log·ai-usage-log·troubleshooting·test-results·evidence-checklist·report-draft·oral-check, `docs/archive/README.md` |
| 기존 동작 → 변경 | 코드 동작 변경 없음. 폴더 경로만 바뀜 (패키지·프로젝트·앱 이름 `mysite`·`blog`·`com.example.photoviewer` 유지) |
| 이유 | PPT 22쪽 폴더 이름(대소문자 포함) 준수. 경로 예시 `Edge_System/yolov5/changedetection.py`에 맞춰 YOLO를 `yolov5` 하위 폴더로 둠. 이전 과제 지침이 현재 지침과 섞이지 않도록 보관 폴더로 분리 |
| 검토한 대안 | `Service_System/PhotoBlogServer/`처럼 한 단계 더 두는 구조 → 경로가 길어지고 PPT 예시와 달라 채택 안 함 |
| 테스트 | T0-02 Django 테스트 OK, T0-03 Android `assembleDebug` 성공, T0-04 YOLO venv import 확인 (`test-results.md`) |
| 남은 한계 | venv는 경로 의존이라 이동 후 재생성 필요. Android Studio는 `Client_System/`을 다시 열어야 함 |
| 커밋 | `14c2cdb` (사용자 커밋, 2026-12-02) |

## DEV-03 — 2026-12-03 · Phase 1 공통 요구조건 (2-1, 2-2, 2-3, 2-4, 1-4, 3-1, 3-2)

| 항목 | 내용 |
| --- | --- |
| 관련 | 2-1 보안키 로그인, 2-2 Image Blog 관리, 2-3 게시 API, 2-4 이미지 목록·획득 API(신규), 1-4 Edge 게시, 3-2 Android 이미지 API 사용 |
| 기존 동작 | 인증 설정 없음: 익명으로 `/api_root/Post/` 게시 201·삭제 204(BEFORE-02). 웹 목록·상세는 모든 글 공개, `post_edit`은 누구의 글이든 수정하고 작성자를 편집자로 바꿈. 이미지 전용 API 없음(응답에 `id` 없음). Edge·Android는 토큰 없이 호출 |
| 변경된 동작 | 토큰(Edge·Android)·세션(웹) 인증 사용자만 API 사용, 모든 데이터는 본인 것만 조회·수정·삭제(남의 것은 404). 이미지 목록·단건·파일 API 추가. 웹 로그인/로그아웃·게시물 삭제. Edge는 시작 시 토큰 발급 후 헤더로 게시. Android는 로그인 화면 → 이미지 API로 목록·사진 수신 |

### Service (`Service_System/`)

| 파일 | 위치 | 변경 (기존 / 신규 구분) |
| --- | --- | --- |
| `mysite/settings.py` | 52, 148–162 | 신규: `rest_framework.authtoken` 앱, `REST_FRAMEWORK`(Token·Session 인증, 기본 `IsAuthenticated`). 수정: `LOGIN_URL` `/admin/login/` → `/accounts/login/`, `LOGIN_REDIRECT_URL`·`LOGOUT_REDIRECT_URL` 추가 |
| `mysite/urls.py` | 25–28 | 신규: `api-token-auth/`(DRF `obtain_auth_token`, 강의 Ch08 경로와 동일), `accounts/`(Django 로그인·로그아웃) |
| `blog/views.py` | `BlogImages` 20–34 | 수정: `queryset` → `get_queryset()`에서 `author=request.user`만. `perform_create`는 로그인 사용자를 작성자로. 익명 업로드용 `_resolve_default_author()`(기본 작성자·`mobile_uploader` 자동 생성) 삭제 — 인증 필수가 되어 도달할 수 없는 코드 |
| `blog/views.py` | `ImageViewSet` 37–62 | 신규(2-4): `ReadOnlyModelViewSet`. 본인 글 중 이미지 있는 것만 최신순, `?q=` 제목·본문 검색, `file` 액션(55)으로 이미지 바이트를 `FileResponse` 반환 |
| `blog/views.py` | `post_list` 90, `post_detail` 96, `post_edit` 117, `post_delete` 134 | 수정: 목록·상세 `@login_required` + 본인 글만, `post_edit`은 본인 글만·작성자 유지. 신규: `post_delete`(POST만, 본인 글만) |
| `blog/serializers.py` | 14, `ImageSerializer` 20–31 | 수정: `PostSerializer`에 `id`. 신규: `ImageSerializer`(`id, title, text, created_date, published_date, image, file`) |
| `blog/urls.py` | 7–8, 15 | 수정: router `basename='post'` 명시. 신규: `images` 라우트, `post/<pk>/delete/` |
| `blog/templates/registration/login.html` | 신규 | 서비스 로그인 화면 (Figma 디자인은 Phase 5) |
| `blog/templates/blog/base.html`, `post_detail.html`, `static/blog/css/style.css` | — | 로그인 시에만 메뉴 표시, 로그아웃(POST) 버튼, 상세 화면 삭제 버튼(확인창) |
| `blog/tests.py` | — | 기존 50개 중 익명 전제 테스트를 인증 기준으로 수정, 2개 교체(아래), 새 테스트 추가 → 73개 |

테스트 변경 이유 (기존 테스트를 삭제·교체한 것):
- `test_post_create_with_no_existing_users_auto_creates_default_author` 삭제: 검증 대상 코드(`_resolve_default_author`)를 삭제했다. 대신 `test_anonymous_post_returns_401_and_creates_nothing`, `test_wrong_token_returns_401` 추가.
- `test_post_edit_authenticated_post_updates_post_and_reassigns_author` 교체: "남의 글 수정 시 작성자가 편집자로 바뀜"을 검증했으나 다른 사용자 기록 접근 차단 요구와 반대라 `test_post_edit_own_post_updates_and_keeps_author`, `test_post_edit_other_users_post_returns_404_and_keeps_data`로 교체.

### Edge (`Edge_System/yolov5/`)

| 파일 | 위치 | 변경 |
| --- | --- | --- |
| `changedetection.py` | 17–20 | 수정: 강의 코드의 `username`/`password`/`token` 클래스 변수를 되살리되 값은 `STUDYLENS_USERNAME`/`STUDYLENS_PASSWORD` 환경변수 |
| `changedetection.py` | `__init__` 27–29, `get_token()` 33–49, `auth_headers()` 51–56 | 신규: 시작 시 `POST /api-token-auth/`로 토큰 발급(강의 흐름). 강의는 실패 시 예외로 종료했지만 출력 후 검출 계속. 토큰 전체는 출력하지 않음(앞 4자리만). 헤더는 강의의 `JWT ` 대신 DRF 형식 `Token <key>` |
| `changedetection.py` | `upload()` 130 | 수정: 게시 요청에 인증 헤더 |
| `monitorconfig.py` | `__init__` 14–16, `poll()` 37 | 수정: heartbeat에 인증 헤더 (설정 API도 인증 필요) |

### Client (`Client_System/app/src/main/`)

| 파일 | 위치 | 변경 |
| --- | --- | --- |
| `java/.../AuthStore.java` | 신규 | 토큰·사용자명을 앱 전용 SharedPreferences에 저장(비밀번호는 저장 안 함), `authorize(conn)`으로 `Authorization: Token` 헤더 |
| `java/.../LoginActivity.java`, `res/layout/activity_login.xml` | 신규 | 로그인 화면, `LoginTask` 75: `POST /api-token-auth/` → 토큰 저장 → 목록. 400이면 "아이디 또는 비밀번호를 다시 확인" 표시, 토큰이 있으면 바로 목록 |
| `AndroidManifest.xml` | — | 시작 화면 `MainActivity` → `LoginActivity` |
| `MainActivity.java` | 120–123, 203–213, 432, 442, 460–466, 485, 501, 511–515, 558–563 | 토큰 없으면 로그인으로, 로그아웃. 목록을 `/api_root/images/`(3-2)로 받고, 사진은 각 항목의 `file` 주소(이미지 획득 API)에서 토큰으로 받음. 401이면 토큰 삭제 후 로그인 화면 |
| `DetailActivity.java` 122, `ImageAdapter.java` 89, `model/PostItem.java` 124–134 | — | 상세 사진도 이미지 획득 API 주소로 토큰 인증 요청 |
| `UploadActivity.java` 133, `MonitorConfigApi.java` 49, `worker/PostSyncWorker.java` 67–89 | — | 기존 게시·설정·백그라운드 동기화 요청에 토큰 헤더. 로그아웃 상태·401이면 백그라운드 동기화 중단 |
| `ApiConfig.java` | 10 | 서버 주소를 로컬 `http://10.0.2.2:8000`으로 (PA는 아직 이전 과제 코드라 이미지 API가 없음. StudyLens 배포 후 Cloud로 전환) |

| 항목 | 내용 |
| --- | --- |
| 검토한 대안 | JWT(강의 자료): 추가 라이브러리 필요 → DRF 내장 Token 사용. Edge 토큰을 환경변수 `STUDYLENS_TOKEN`으로 직접 주는 방식: 강의 흐름(계정 → 토큰 발급)과 달라 채택 안 함. 이미지 획득을 `/media/` URL로만 제공: 인증 없이 열려 2-4 "획득 API"·접근 차단을 보여줄 수 없음 → 토큰 인증 `file` 액션 추가 |
| 테스트 | `test-results.md` T1-01~T1-06 |
| 남은 한계 | `/media/` 정적 파일은 URL을 알면 인증 없이 열린다(PA static 매핑). 이미지 API·웹은 본인만 접근하지만 파일 URL 자체는 보호되지 않음 → F2 영상 저장 설계(Phase 1.5·3)에서 함께 결정. 목록 화면의 이전 과제 클립 배지는 이미지 API에 클립 필드가 없어 표시되지 않음(F2에서 세션 영상으로 대체 예정). `MonitorConfig`는 여전히 전체 1행(사용자별 아님) |
| 커밋 | `303bbeb` (사용자 커밋·push, 2026-12-03) |

## DEV-04 — 2026-12-03 · Phase 2 F1 YOLO 기반 순공부 시간 측정 (1-3 확장, F1)

| 항목 | 내용 |
| --- | --- |
| 관련 | F1, 1-3(Change Detection 확장), 1-4, 2-3 (세션 종료 시 기록 게시), 3-3 |
| 기존 동작 | 객체 클래스가 0→1로 나타날 때마다 사진·클립을 게시. 공부 시간·상태 개념 없음 (5분에 11건, BEFORE-01) |
| 변경된 동작 | Android에서 과목·제목으로 공부 시작 → Edge가 세션을 받아 프레임마다 사람·휴대폰을 판단해 STUDYING/PHONE/AWAY/UNAVAILABLE 상태와 시간을 실제 경과 시간으로 누적 → 1초마다 서버 보고(2초마다 미리보기) → Android 실시간 화면 → 종료 시 세션당 기록 1건 자동 게시 |

### Edge (`Edge_System/yolov5/`)

| 파일 | 위치 | 내용 (신규/수정) |
| --- | --- | --- |
| `studylens.py` | 신규 전체 | `judge_frame()` 53: 사람(신뢰도 0.5↑, 화면 2%↑)·휴대폰 후보(`cell phone`·`remote`, 0.35↑) 판단, 휴대폰 박스의 50% 이상이 15% 넓힌 사람 박스 안이면 "사용 추정". `StudyTracker` 75: 상태 판단·시간 누적 (`update` 121, `_switch` 105, `totals` 164). `StudyLensEdge` 189: 세션 polling(2초)·실시간 보고(1초)·미리보기(2초)·종료 보고, 프레임 정지 3초 → 측정 불가(`_check_stall` 299), Edge 재시작 시 이어서 측정(`_begin` 277) |
| `changedetection.py` | 11, 32–38, 78–81 | 수정: `StudyLensEdge` 생성. 클래스별 개별 게시(공통평가 02 방식)는 기본으로 끄고(`STUDYLENS_EVENT_POSTS=1`이면 켬) 검출 상태만 저장 |
| `detect.py` | 294 | 수정 1줄: 프레임마다 `cd.study.update(det, names, im0)` |
| `test_studylens.py` | 신규 | 단위 테스트 17개 (아래 T2-01) |

상태 판단 규칙 (`StudyTracker.update`)
- 우선순위: 카메라 장애(검은 프레임·프레임 정지) → UNAVAILABLE 즉시 / 사람이 `away_threshold`(기본 30초) 이상 안 보임 → AWAY / 휴대폰 사용 후보가 `phone_threshold`(기본 10초) 이상 연속 → PHONE / 그 외 STUDYING.
- 확정된 상태의 시작 시각은 조건이 처음 시작된 시각으로 되돌려 기록한다(예: 휴대폰을 처음 든 시각부터 PHONE). 기준 시간보다 짧은 조건(2초 노출 등)은 공부로 남는다.
- 1.5초보다 짧은 미검출은 계속 보이는 것으로 본다(검출 깜빡임). 자리 비움에서 복귀는 사람이 2초 이상 연속으로 보일 때 확정(빈 방의 순간 오검출로 복귀 처리되지 않게).
- 구간 [상태, 시작, 끝]이 0초부터 빈틈없이 이어지므로 전체 = 순공부 + 휴대폰 + 자리 비움 + 측정 불가가 항상 성립. 최장 연속 공부 = STUDYING 구간 중 가장 긴 것(전체 순공부 시간이 아님).

### Service (`Service_System/blog/`)

| 파일 | 위치 | 내용 |
| --- | --- | --- |
| `models.py` | `StudySession` 57, `UserSettings` 115 | 신규 모델 (migration `0004_study_session`). 세션 상태 READY→RUNNING→STOPPING→DONE(또는 CANCELLED), 상태별 누적값, 구간 `timeline`(JSON), 최신 미리보기, 게시물 1:1. 사용자 설정(일일 목표, 휴대폰·자리 비움 기준, 알림, Edge 접속·카메라 상태) |
| `study.py` | 신규 | `edge_online` 19(15초), `summary_text` 40(게시물 본문), `apply_edge_report` 50, `publish_record` 64(세션당 1건, 이미 있으면 다시 만들지 않음), `finalize_without_edge` 77(Edge가 끊긴 상태에서 종료하면 마지막 보고~종료를 측정 불가로 더함) |
| `serializers.py` | 80, 120, 135, 160 | `StudySessionSerializer`(측정값 읽기 전용), `validate_timeline`(형식·순서), `EdgeReportSerializer`(상태별 합 = 전체 ±1초, 최장 ≤ 순공부 검증), `UserSettingsSerializer` |
| `views.py` | `StudySessionViewSet` 94, `EdgePollView` 198, `UserSettingsView` 215 | 시작(진행 중이면 409) 111, 진행 중 조회 123, 종료 133, Edge 보고 148(live 180, finish 184, 같은 종료 보고 재요청 시 게시물 중복 없음), 미리보기 188(본인만) |
| `urls.py`, `admin.py`, `signals.py` | — | 라우트 `sessions`, `edge/poll/`, `settings/`, 관리자 등록, 세션 삭제 시 미리보기 파일 삭제 |
| `tests.py` | — | 세션·설정 API 테스트 21개 추가 → 93개 |

### Client (`Client_System/app/src/main/`)

| 파일 | 내용 |
| --- | --- |
| `java/.../study/StudyApi.java` | 신규: 토큰 인증 JSON·바이트 요청, 메인 스레드 콜백 (ExecutorService, 기존 AsyncTask 코드는 그대로) |
| `study/StartSessionActivity.java`, `res/layout/activity_start_session.xml` | 신규 (Figma SetupModal): 과목 칩·직접 입력·제목, 서버의 실제 Edge·카메라 상태, 진행 중 세션이 있으면 그 화면으로. Figma의 녹화 ON/OFF 스위치는 제거 |
| `study/LiveSessionActivity.java`, `activity_live_session.xml` | 신규 (Figma LiveSession): 1초마다 세션 조회, Edge 값 그대로 표시(앱에서 시간 계산 안 함), Edge 미리보기(2초), 상태 알림·휴대폰 감지 진동, 타임라인, 연결 끊김 표시, 종료 확인. Figma의 브라우저 카메라·상태 테스트 버튼 제거 |
| `study/SessionResultActivity.java`, `activity_session_result.xml` | 신규 (Figma Result): 서버 저장값으로 결과 표시 (Figma의 고정 값·비율 100% 문제 해결), 업로드 상태 가짜 탭 제거 |
| `study/TimelineView.java`, `StudyState.java`, `TimeFormat.java` | 신규: Canvas 타임라인(라이브러리 없음), 상태 문구·색, 시간 형식 |
| `res/values/colors.xml`, `themes.xml`, `res/drawable/sl_*.xml`, `res/color/sl_button_primary.xml` | Figma 색 토큰(`--ink`, `--blue` 등)과 카드·칩·버튼 모양 |
| `MainActivity.java`, `activity_main.xml` | "공부 시작" 버튼 (Phase 5에서 홈 화면으로 옮김) |
| `AndroidManifest.xml` | 3개 화면, `VIBRATE` 권한 |
| `ApiConfig.java` | 서버 주소를 PythonAnywhere(`https://hoyno.pythonanywhere.com`)로 |

| 항목 | 내용 |
| --- | --- |
| 기존 코드와 새 코드 | 재사용: `detect.py` 훅 구조, `ChangeDetection`의 토큰·헤더, `requests` 보고 방식(ID 10 기능 A의 polling 구조 아이디어), Android `AuthStore`. 새로 작성: 위 신규 파일 전부 |
| 1-3 Change Detection | 클래스 0→1 출현 게시(강의 코드)를 "사람·휴대폰 존재의 지속 변화"로 확장. 같은 클래스의 여러 객체는 하나로 보고(사람 1명 이상 = 있음), 연속 시간 기준으로 상태 변화를 확정해 로그(`StudyLens: 상태 변화 감지 A → B`)와 서버 보고에 반영. 기존 0→1 코드는 `ChangeDetection.add`에 남아 있으며 `STUDYLENS_EVENT_POSTS=1`로 켤 수 있다 |
| 검토한 대안 | (1) 휴대폰이 보이기만 하면 PHONE: 책상에 놓인 휴대폰도 사용으로 잡혀 채택 안 함 → 사람 박스와의 위치 관계 사용. (2) 확정 시점부터만 PHONE·AWAY: 10~30초씩 실제보다 적게 잡혀 채택 안 함 → 시작 시각 소급. (3) 프레임 수 × 1/FPS로 시간 계산: 처리 속도(약 6.8fps)가 변해 오차 → monotonic 경과 시간. (4) Android가 타이머를 직접 셈: Edge 값과 달라질 수 있어 채택 안 함 |
| 테스트 | T2-01~T2-04 (`test-results.md`) |
| 실측 | AFTER-01 (T2-05): 순공부 196초·휴대폰 58초(1회)·자리 비움 53초(1회), 2초 노출 미판정, 합계=전체 |
| 남은 한계 | 사람 모양 물체(걸린 옷 등)가 `person`으로 0.5 이상 검출되면 자리 비움을 놓친다(TS-03, 이번에는 패딩을 치워 회피). 휴대폰을 사람 박스 앞에 들었는지만 보므로 화면 밖·책상 아래 사용은 놓치고, 사람 앞의 다른 물체(리모컨 등)는 사용으로 잡을 수 있음. YOLO는 집중도를 판단하지 못함(사람이 앉아 있으면 공부로 봄). 기준값(10초·30초)은 사용자 설정이며 세션 시작 때 적용(측정 중 변경은 다음 세션부터). 1초 보고 주기라 앱 표시가 최대 1~2초 늦음. 사람이 일어나 화면을 벗어나기까지의 시간은 공부로 계산됨(AFTER-01에서 약 10초) |
| 커밋 | `b028ccd` (Edge·Service), `bac5930` (Client) — 사용자 |

## DEV-05 — 2026-12-03 · Phase 3 F2 공부 세션 기반 전체 영상 자동 기록

| 항목 | 내용 |
| --- | --- |
| 관련 | F2, 2-2(기록 관리), 2-4(영상 썸네일이 이미지 API에), 3-1·3-2(썸네일을 이미지 획득 API로) |
| 기존 동작 | 이벤트 전후 약 6초 클립만 (5분 중 21.6%, BEFORE-01). upstream `0.mp4`는 305초가 68.8초로 기록(BEFORE-04). 업로드 실패 시 유실(BEFORE-03). 기록 수정·영상 위치 이동 없음 |
| 변경된 동작 | 공부 시작~종료 전체를 실제 시간 기준(10fps)으로 녹화 → 종료 시 합치기·썸네일 → 측정 기록 게시 → 영상 1MB 조각 업로드(진행률, 실패 시 Edge 보존·15초 재시도, 앱에서 즉시 재시도) → 서버는 비공개 폴더에 저장, Range(206) 재생 → 앱·웹에서 재생·위치 이동·배속, 이벤트 선택 시 해당 위치 재생, 과목·날짜 필터·검색, 수정·삭제. 보관 상한 초과 시 오래된 영상부터 파일만 삭제 |

### Edge (`Edge_System/yolov5/`)

| 파일 | 위치 | 내용 |
| --- | --- | --- |
| `studyrecorder.py` | 신규 | `SessionRecorder` 32: 녹화 스레드가 `_write_until` 69에서 실제 경과 시간 × 10장이 될 때까지 최신 프레임을 기록(느린 구간은 반복). 3초 넘게 새 프레임이 없으면 검은 화면(`_frame` 61). 조각 MP4(fragmented)로 써서 비정상 종료에도 영상 보존. `finalize` 123: 조각을 세션 시각 순으로 합치고 공백은 검은 화면으로 채움(Edge 재시작 대응), `extract_thumbnail` 152 |
| `studyupload.py` | 신규 | `UploadQueue` 41: `studylens_data/<uuid>/meta.json`(Git 제외)을 기준으로 1MB 조각 업로드(`_upload` 80), 서버가 알려준 위치부터 이어서, 409면 위치 재동기화, 실패 시 원본 보존·15초 뒤 재시도, 완료 후 Edge 사본 삭제. `retry_now` 50 |
| `studylens.py` | 243, 253, 319–370, 422– | 프레임을 녹화기에 전달, 화면에 `REC 경과시간 상태 시각` 표시(영상 위치 = 세션 시각 확인용). `_start_recording` 319(재시작 시 다음 조각), `_finalize_video` 333(대표 이미지 = 가장 긴 공부 구간 가운데), `_recover_orphans` 353(Edge가 꺼진 사이 끝난 세션 녹화 복구), `_finish` 422(녹화 종료→합치기→측정 기록 게시→업로드 대기열) |
| `test_studyrecorder.py` | 신규 | 녹화 테스트 3개 (T3-01) |

### Service (`Service_System/`)

| 파일 | 위치 | 내용 |
| --- | --- | --- |
| `blog/models.py` | 106–113 | `StudySession`에 업로드 상태(NONE/UPLOADING/DONE/EXPIRED)·크기·받은 크기·재시도 요청·영상 경로·길이 (migration `0005_session_video`) |
| `blog/video.py` | 신규 | `init_upload` 39, `append_chunk` 55(offset이 맞을 때만), `complete_upload` 68(크기 확인 후 이동), `enforce_video_storage_limit` 97(`VIDEO_STORAGE_LIMIT_MB`, 기본 300), `range_response` 115(`bytes=a-b`, `a-`(최대 2MB), `-n`, 416) |
| `blog/views.py` | 117–160, 239–303, 334, 421–470 | 목록 필터(과목·한국 날짜·검색), 수정 시 게시물 제목 동기화, 삭제(측정 중 409, 영상·게시물·파일 함께), 영상 API 5개, Edge poll에 재시도 목록, 웹 `record_list`·`record_detail`·`record_delete` |
| `blog/serializers.py` | — | `upload_progress`, `upload_stalled`(30초 정체 / 종료 후 2분 미시작), `video_url`, `thumbnail_url`(이미지 획득 API) |
| `mysite/settings.py` | — | `PRIVATE_MEDIA_ROOT`(공개 `/media/` 밖), `VIDEO_STORAGE_LIMIT_MB` |
| 템플릿·CSS | `record_list.html`, `record_detail.html`, `base.html` | 웹 기록 목록·상세(영상·배속·타임라인·이벤트 이동·수정·삭제). 디자인은 Phase 5 |
| `blog/tests.py` | — | F2 테스트 18개 → 111개 |
| `.gitignore` | — | `Service_System/private_media/`, `Edge_System/yolov5/studylens_data/` (본인 얼굴 영상) |

### Client (`Client_System/app/src/main/`)

| 파일 | 내용 |
| --- | --- |
| `study/RecordsActivity.java`, `activity_records.xml`, `item_record.xml` | 신규 (Figma Records): 서버 필터·검색, 실제 합계 요약, 썸네일(이미지 획득 API), 업로드 상태 표시 |
| `study/RecordDetailActivity.java`, `activity_record_detail.xml`, `item_event.xml`, `dialog_edit_record.xml` | 신규 (Figma RecordDetail): `VideoView.setVideoURI(uri, 토큰 헤더)`, 재생·위치 이동·배속(0.5~2×, `setPlaybackParams`), 타임라인·이벤트(누르면 `seekTo(시작 초)`), 업로드 진행·재시도, 수정(PUT)·삭제(DELETE, 확인) |
| `study/SessionResultActivity.java`, `activity_session_result.xml` | 영상 업로드 카드(진행률·지연·재시도, 2초 갱신), "공부 기록 확인" → 해당 기록 상세 |
| `study/UploadStatus.java`, `TimeFormat.java` | 업로드 상태 문구, 날짜·재생 시간 형식 |
| `MainActivity`, `activity_main.xml`, `AndroidManifest.xml` | "공부 기록 (영상)" 버튼, 화면 2개 등록 |

| 항목 | 내용 |
| --- | --- |
| 녹화 설정 변경 | 640×480 → **640×360**: 웹캠이 1280×720(16:9)이라 4:3으로 줄이면 화면이 찌그러짐. 10fps·H.264·오디오 없음·400kbps는 유지 (실측 39초 2.1MB ≈ 433kbps) |
| 기존 코드와 새 코드 | 재사용: 이전 과제 `cliprecorder.py`의 imageio H.264 방식(코드는 새로 작성), `clip_storage.py`의 "오래된 것부터 파일만 삭제" 정책 아이디어, `signals.py` 파일 정리 방식. 새로 작성: 위 신규 파일 전부 |
| 검토한 대안 | (1) 영상을 요청 1번에 업로드: PA 요청 시간 제한·진행률 표시 불가·끊기면 처음부터 → 조각 업로드. (2) `/media/` 정적 URL로 재생: Range 미지원(T15-03)으로 위치 이동 불가, 인증 없이 열림 → Django Range 뷰. (3) 추론 프레임만 그대로 기록: 6.8fps라 길이가 실제와 다름(BEFORE-04) → 시간 기준 반복 기록. (4) 휴대폰 감지 구간만 저장: 지시서상 금지(전체 영상이 핵심) |
| 테스트 | T3-01~T3-06 |
| 남은 한계 | 영상 파일은 Edge에서 합칠 때까지 업로드되지 않음(측정 중 실시간 업로드 아님). Edge 두 개가 같은 대기열 폴더를 쓰면 둘 다 업로드를 시도(서버가 offset·완료 1회로 중복 저장은 막음). 512MB 무료 계정이라 보관 상한(기본 300MB) 초과 시 오래된 영상 삭제. 영상에 박스는 detect.py가 화면 표시(view_img) 모드일 때만 그려짐(웹캠 실행은 표시됨) |
| 커밋 | `80d30d5` (사용자), PA 반영·확인(T5-07) |
| 추가 수정 (PA 확인 중 발견) | 웹 "마지막 연결 10 hours, 46 minutes 전": Django `timesince`가 서버 언어(영어)로 출력 → `templatetags/studylens_extras.py` `ago` 필터("10시간 46분") 추가, `home.html`·`settings.html` 교체, 테스트 `test_edge_last_seen_is_korean`(132개 OK). 커밋 `81fb662` (사용자) |

## DEV-06 — 2026-12-04 · 실측 중 발견한 오류 수정 (TS-04, TS-05)

| 항목 | 내용 |
| --- | --- |
| TS-04 (사용자 수정) | `Edge_System/yolov5/studylens.py` 28행 `PERSON_CONF` 0.5 → 0.8. 빈 의자의 옷(`person 0.53`)을 사람으로 보지 않게 함. 근거(사용자 실측: 고개를 숙여도 사람 신뢰도는 0.8보다 높았고, 걸려 있는 옷 같은 오검출은 높아도 약 0.7이어서 그 사이인 0.8로 정함). 수정자: 사용자(값), Claude(주석). 확인: 재측정 F2-02 자리 비움 41초 |
| TS-05 (Claude 수정) | `blog/models.py` `video_expected`(migration `0006_session_video_expected`), `serializers.py` `EdgeReportSerializer.has_video`·`get_upload_stalled`(영상이 있어야 하는 세션만 지연 판단), `views.py` `_edge_report`(종료 보고의 `has_video` 저장), `studylens.py` `_finish`(`has_video` = 영상 합치기 성공 여부), Android `UploadStatus.of`("영상 없음"), `RecordDetailActivity.renderVideo`, `SessionResultActivity.renderUpload`, 웹 `record_list.html`·`record_detail.html` |
| 기존 → 변경 | 영상 기능 이전 세션도 "업로드 대기(빨간색)" → "영상 없음(회색)" |
| 테스트 | 서버 112개 OK (`test_session_without_video_is_not_reported_as_stalled` 추가), Edge 17개 OK, 앱 빌드 성공 |
| 커밋 | `fd1fd86` (사용자, TS-04·TS-05 함께) |

## DEV-07 — 2026-12-04 · Phase 4 F3 공부 패턴 분석 및 통계 시각화

| 항목 | 내용 |
| --- | --- |
| 관련 | F3 (Service, Client) |
| 기존 동작 | 게시물에 시간 정보가 없어 통계 불가(BEFORE-01, B-03). Figma 통계 화면은 고정 예시 값 |
| 변경된 동작 | 서버가 DB의 종료 세션 측정값으로 일간·주간·월간 통계를 계산하고, Android 통계 화면과 웹 통계 페이지가 같은 계산 결과를 표시. 기록 수정·삭제·목표 변경이 다음 조회에 바로 반영 |

| 파일 | 위치 | 내용 |
| --- | --- | --- |
| `Service_System/blog/stats.py` | 신규 | `period_range` 30(주는 월요일 시작), `previous_anchor` 41, `_sessions` 49(한국 시간 기준 시작일로 기간 판정, DONE만), `_totals` 63, `_hourly` 74(timeline의 공부 구간을 실제 시각으로 펼쳐 시간대별로 나눔, 자정 넘김 처리), `build_stats` 94(합계·일평균·날짜별·과목별·이전 기간 대비·목표 달성률·12주 캘린더·빈 기간) |
| `Service_System/blog/views.py` | `_stats_params` 476, `StatsView` 485, `stats_page` 498 | `GET /api_root/stats/?period=&date=`, 웹 `/stats/` |
| `Service_System/blog/templates/blog/stats.html`, `templatetags/studylens_extras.py`, `style.css` | 신규·추가 | 웹 통계 페이지, 초 → "1시간 25분" 필터(서버 `format_duration`과 같은 규칙) |
| `Service_System/blog/tests.py` | `StatsApiTests` | 10개 → 122개 |
| `Client_System/.../study/StatsActivity.java`, `StatsCharts.java`, `res/layout/activity_stats.xml`, `item_stat_card.xml` | 신규 | 기간 탭·이전/다음, 요약 카드 8개, 날짜별 막대(순공부+제외), 과목 도넛, 휴대폰 막대, 비율 추이, 시간대별, 12주 캘린더 (Canvas, 라이브러리 없음) |
| `MainActivity`, `activity_main.xml`, `AndroidManifest.xml`, `themes.xml` | 수정 | "공부 통계" 버튼(Phase 5에서 하단 내비), 화면 등록, 스타일 |

| 항목 | 내용 |
| --- | --- |
| 계산 규칙 | 순공부 비율 = 순공부 합 / 전체 합. 일평균 = 순공부 합 / 일수(지난 기간은 기간 전체, 진행 중 기간은 오늘까지). 최장 연속 = 기간 내 세션별 최장 연속 중 최댓값. 목표 달성률 = 날짜별 min(순공부/목표, 100%)의 평균(오늘까지), 달성 일수 별도. 세션은 시작 시각(한국 시간)의 날짜에 속함. 시간대별만 구간을 시각별로 나눔 |
| 검토한 대안 | Android에서 세션 목록을 받아 직접 집계: 웹과 계산이 달라질 수 있어 채택 안 함 → 서버 한 곳에서 계산. 통계 테이블에 미리 저장: 수정·삭제 시 갱신 누락 위험 → 조회 때 계산(데이터가 작아 충분) |
| 테스트 | T4-01~T4-03 |
| 남은 한계 | 자정을 넘긴 세션은 시작일로 집계(시간대별 패턴은 실제 시각으로 나눔). 측정 중(RUNNING) 세션은 종료 전까지 통계에 없음. 계산이 조회 때마다 일어나 기록이 매우 많아지면 느려질 수 있음 |
| 커밋 | `517cd50` (사용자) |

## DEV-08 — 2026-12-04 · Phase 5 Figma UI (3-3) + 웹 시각 오류 수정 (TS-06)

| 항목 | 내용 |
| --- | --- |
| 관련 | 3-3 (공통+추가 기능 사용자 시나리오·UI), F1·F2·F3 화면 연결, 2-2(이미지 블로그 위치 이동) |
| 기존 동작 | Android: 로그인 후 Photo Blog 이미지 목록, 그 위에 임시 버튼(공부 시작·기록·통계). 웹: 상단 헤더 + `/`가 게시물 목록. 설정 화면 없음(설정 API만). 웹 통계는 이전 기간 기록이 없으면 "이전 기간 대비 - (6분 24초)". 웹 시각이 UTC로 표시(TS-06) |
| 변경된 동작 | Android: 로그인 → StudyLens 홈, 하단 내비게이션 4탭(홈·기록·통계·설정). 웹: 왼쪽 사이드바(홈·공부 기록·통계·설정·이미지 블로그, 저장 공간, 프로필·로그아웃), `/`는 홈 대시보드. 앱·웹 설정이 같은 `UserSettings`에 저장되어 Edge 감지 기준에 반영. 모든 숫자는 서버 실제 값 |

| 파일 | 위치 | 내용 |
| --- | --- | --- |
| `Service_System/blog/serializers.py` | `UserSettingsSerializer` 197 | `username`, `video_storage_used_bytes`(본인 업로드 완료 영상 합), `video_storage_limit_bytes`(`VIDEO_STORAGE_LIMIT_MB`), `video_count`, `edge_seen_sec` 추가 — Figma의 고정값("6.8 GB / 10 GB", "192.168.0.12") 대신 |
| `Service_System/blog/views.py` | `home` 533, `settings_page` 557, `stats_page` 520(`prev_label`) | 웹 홈(오늘·이번 주 통계는 `stats.build_stats`, Edge 상태, 최근 기록 3개), 웹 설정(저장 후 `?saved=1`로 이동) |
| `Service_System/blog/forms.py` | `UserSettingsForm` 25, `_with_current` 18 | 앱과 같은 선택지, 범위 검증은 모델 validator |
| `Service_System/blog/context_processors.py` | 신규 `sidebar_storage` 11 | 사이드바 저장 공간 카드(실제 값) |
| `Service_System/mysite/settings.py` | `TEMPLATES` | context processor 등록 |
| `Service_System/blog/urls.py` | 12~14 | `/` → `home`, `/posts/` → `post_list`(이름 유지), `/settings/` |
| `templates/blog/base.html` | 전체 | 사이드바 레이아웃, **`{% timezone 'Asia/Seoul' %}`로 웹 시각을 한국 시간으로 (TS-06)** |
| `templates/blog/home.html`, `settings.html`, `_icon.html`, `_logo.html` | 신규 | 홈·설정, Figma 선 아이콘·로고(SVG) |
| `templates/registration/login.html` | 수정 | Figma 데스크톱 로그인(왼쪽 소개, 오른쪽 폼) |
| `templates/blog/stats.html` | 카드 1 | 이전 기간 기록이 없으면 "이전 주 기록 없음", 있으면 "이전 주 대비 +40.4% (+1시간 10분)". 목표 "300분" → "5시간". 범례 색을 막대와 같게 |
| `templates/blog/record_list.html`, `post_list.html` | 머리말 | 사이드바용 머리말, 순공부를 "25분"처럼 |
| `templatetags/studylens_extras.py` | `duration_min`, `clock`, `abs_num` | 표시 필터 |
| `static/blog/css/style.css` | 691~ | Figma 토큰(색) 기반 사이드바·홈·설정·로그인, 860px 이하에서 사이드바를 위쪽 가로 메뉴로 |
| `Service_System/blog/tests.py` | `test_settings_include_real_storage_and_username` 906, `test_web_stats_previous_period_text` 1346, `Phase5WebTests` 1356 | 123 → 131개 |
| `Client_System/.../study/BottomNav.java` | 신규 `attach` 30 | 탭 4개, 열려 있는 탭은 앞으로 가져옴(`REORDER_TO_FRONT`) |
| `Client_System/.../study/HomeActivity.java` | 신규 `loadStats` 105, `loadStatus` 152(5초마다), `loadRecent` 181 | 인사·오늘 순공부·목표 달성률·전체/휴대폰/자리 비움, 공부 시작(진행 중이면 측정 화면), 이번 주 막대, Edge·웹캠 상태, 최근 기록 3개 |
| `Client_System/.../study/StudySettingsActivity.java` | 신규 `load` 101, `save` 134 | 일일 목표·휴대폰·자리 비움 기준·알림 → `PUT /api_root/settings/`(PATCH 미지원), 녹화 형식(고정), 연결 정보, 저장 공간, 이미지 목록, 로그아웃 |
| `res/layout/activity_home.xml`, `activity_study_settings.xml`, `include_bottom_nav.xml`, `item_setting_spinner.xml`, `item_setting_dropdown.xml`, `drawable/sl_ic_*`, `sl_logo_mark`, `sl_hero*`, `sl_soft_icon`, `ic_arrow_drop` | 신규 | Figma 아이콘(선 경로를 VectorDrawable로), 홈 다크 카드 |
| `LoginActivity.java` 71, `activity_login.xml` | 수정 | 로그인 후 홈으로, Figma 로그인 디자인 (입력칸 id 그대로) |
| `RecordsActivity.java` 66, `StatsActivity.java` 39, `activity_records.xml`, `activity_stats.xml` | 수정 | 뒤로 버튼 → 하단 내비 |
| `SessionResultActivity.java` 141 | 수정 | "홈으로" → `HomeActivity` |
| `MainActivity.java`, `activity_main.xml` | 수정 | Phase 2~4 임시 버튼 3개와 처리 함수 제거 (홈·하단 내비로 옮김) |
| `AndroidManifest.xml`, `themes.xml` | 수정 | 화면 등록, 내비·설정·로그인 스타일 |

| 항목 | 내용 |
| --- | --- |
| Figma에서 뺀 것 (동작 없는 버튼·고정값) | 로그인 "로그인 상태 유지"·"비밀번호 찾기"·회원가입·소셜 로그인 / 설정 "프로필 수정"·"개인정보 처리방침"·"영상 전체 삭제"·녹화 해상도·화질 선택(Edge 고정 640×360·10fps·400kbps) / 웹 홈 "공부 시작" 버튼(웹은 카메라를 열지 않음 → "공부 시작은 Android 앱에서" 안내) / 모든 예시 숫자 |
| 검토한 대안 | Android 하단 내비를 Fragment 1개 화면으로: 기존 Activity(기록·통계)를 크게 바꿔야 해서 Activity 4개 + 공통 `include` 채택. 웹 시각은 `TIME_ZONE='Asia/Seoul'`로 바꾸는 방법도 있으나 DB 날짜 조회(`__date`) 등 서버 동작 전체에 영향 → 표시(템플릿)만 한국 시간으로 |
| 테스트 | T5-01~T5-05 |
| 남은 한계 | 하단 내비 탭 이동은 Activity 스택이라 뒤로 가기가 이전 탭으로 돌아감. 웹 홈 상태는 새로고침해야 갱신(앱 홈은 5초마다). PA 반영 전(로컬 시험 서버에서만 확인) |
| 커밋 | (사용자 커밋 후 기입) |

## DEV-09 — 2026-12-04 · 시나리오 검증 중 발견한 표시 오류 (TS-07)

| 항목 | 내용 |
| --- | --- |
| 관련 | F3 표시, 3-3 |
| 기존 동작 | 같은 값(448.5초)이 웹 "7분 28초", 앱 "7분 29초" |
| 변경된 동작 | 서버도 0.5초를 올림 → 웹·앱 모두 "7분 29초" |
| 파일 | `Service_System/blog/study.py` `format_duration` 27 (`import math` 6), `blog/tests.py` `FormatDurationTests` |
| 검토한 대안 | 앱을 Python 방식(짝수 반올림)으로 맞추기: 앱 여러 화면을 바꿔야 함 → 서버 함수 한 곳 수정. 통계 값을 정수로 저장: 영상·타임라인 계산에 소수 초가 필요해 채택 안 함 |
| 테스트 | T5-09 |
| 커밋 | `6a4f9e9` (사용자), PA 확인 |

## DEV-10 — 2026-12-05 · Phase 6 통합·예외 시험 중 발견한 앱 오류 (TS-08, TS-09)

서버·Edge 코드는 바꾸지 않았다. PythonAnywhere 통합 시험(T6-01~10)에서 발견한 Android 표시 오류 2건만 고쳤다.

| 항목 | 내용 |
| --- | --- |
| 관련 | 3-1·3-2 (TS-08), F2 업로드 상태 표시 (TS-09) |
| 기존 동작 | ① 설정 > 이미지 목록을 열면 "동기화"를 누르기 전까지 "불러올 게시물이 없습니다."(공통평가 01 코드 그대로) ② 목록·상세 날짜가 API의 UTC 문자열 그대로 ③ 결과·기록 상세 화면이 서버 요청에 한 번 실패하면 다시 확인하지 않아, 네트워크가 돌아와도 "영상 정리 중 0%"에 멈춤 |
| 변경된 동작 | ① 화면을 열 때 한 번 자동 동기화 ② 기기 시간대 `yyyy.MM.dd HH:mm`(웹과 같은 값), 정렬은 원문 그대로 ③ 실패해도 화면이 보이는 동안 3초마다 다시 확인, 네트워크 오류는 "서버에 연결할 수 없어요. 다시 확인하는 중…" |
| 파일 | `Client_System/app/src/main/java/com/example/photoviewer/MainActivity.java` `onCreate` 188 / `model/PostItem.java` `getDisplayDate` 80, `rawDate` 90, `getSortableDate` 104 / `study/SessionResultActivity.java` `load` 66 (69~73) / `study/RecordDetailActivity.java` `load` 139 (142~146) |
| 검토한 대안 | ① 빈 목록 문구만 "동기화를 눌러 주세요"로 바꾸기: 들어간 화면에서 또 버튼을 눌러야 해서 자동 불러오기로 결정 ③ 실패 횟수 제한·지수 대기: 화면이 보일 때만 3초 간격이고 `onPause`에서 취소되므로 단순 재시도로 충분하다고 판단 |
| 테스트 | T6-03(이미지 목록), T6-08(기록 상세 Wi-Fi 끊김 → 복구 후 자동 갱신), T6-10(빌드). 결과 화면 재현 시험은 NOT TESTED |
| 커밋 | (사용자 커밋 대기) |
