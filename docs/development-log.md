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
| 커밋 | (사용자 커밋 후 기입) |
