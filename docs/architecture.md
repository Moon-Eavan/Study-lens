# 아키텍처

> 상태 표기: **[현재]** = 코드에 있음(`a7c57f3` 기준), **[설계]** = 구현 전 계획. 구현하면 [현재]로 바꾸고 실제 경로·필드명으로 고친다.
> PPT 5쪽 시스템 구성도는 이 문서의 [현재] 내용으로만 그린다. 바뀐 부분은 색으로 표시한다.

## 1. 구성

| 시스템 | 실행 위치 | 기술 | 역할 |
| --- | --- | --- | --- |
| Edge | 노트북 (macOS, Intel) | Python 3.9, YOLOv5s(COCO 80), OpenCV, requests, imageio-ffmpeg | 노트북 내장 웹캠 입력, 객체 검출, 공부 상태 판단·시간 측정, 세션 전체 녹화, 결과 업로드 |
| Service | 로컬 `127.0.0.1:8000` → PythonAnywhere `https://hoyno.pythonanywhere.com` | Django 4.2, DRF 3.16, SQLite | 인증, 세션 관리, 공부 기록·영상·이미지 저장, 웹 UI, 통계 |
| Client | 노트북의 Android 에뮬레이터 | Java 11, XML Layout, HttpURLConnection | 로그인, 공부 시작·종료, 실시간 상태, 기록·영상, 통계 |

카메라는 **Edge만** 연다. Android·브라우저는 Edge가 서버에 올린 프레임/상태를 받아서 보여준다.

## 2. 데이터 흐름

**[현재]** (공통평가 02)

```text
Webcam ─USB/내장─> detect.py ─(클래스 0→1)─> ChangeDetection ─HTTP POST multipart─> Django /api_root/Post/ ─> SQLite + media/
                                    └─HTTP POST 5초 heartbeat─> /api_root/config/edge/
Android ─HTTP GET─> /api_root/Post/ (목록, 이미지 URL), GET/PUT /api_root/config/
```

**[설계]** (StudyLens)

```text
1  Android ─POST /api-token-auth/─> Service                 (로그인, 토큰 발급)
2  Android ─POST 세션 시작(과목·제목)─> Service             (세션 READY)
3  Edge ─polling 활성 세션 조회 (토큰)─> Service           (Edge가 세션을 받아 RUNNING, 녹화 시작)
4  Edge: 프레임마다 YOLO → 상태 판단(F1) → 시간 누적 → 프레임 기록(F2, 실제 경과 시간 기준)
5  Edge ─POST 1~2초마다 상태·누적값·미리보기 JPEG─> Service
6  Android ─polling 1~2초 세션 상태·미리보기─> Service
7  Android ─POST 세션 종료─> Service ; Edge가 polling으로 종료 감지
8  Edge: 녹화 종료·H.264 인코딩·썸네일 추출 → 디스크에 대기열 저장
9  Edge ─POST 영상·썸네일·상태 구간·집계 (세션 UUID로 중복 방지, 실패 시 재시도)─> Service
10 Service: 세션당 공부 기록 1건 자동 게시(썸네일 = Image Blog 이미지)
11 Android/웹 ─GET 기록 목록·상세·영상·이미지 API, 통계 API─> Service
```

## 3. 통신 (프로토콜·포트)

| 방향 | 프로토콜 | 포트 | 상태 |
| --- | --- | --- | --- |
| 웹캠 → Edge | 내장 카메라 (OpenCV `VideoCapture(0)`) | — | [현재] |
| Edge → Service | HTTP REST (로컬 `http://127.0.0.1:8000`) / HTTPS (PA 443) | 8000 / 443 | [현재] 게시·heartbeat, [설계] 세션·업로드 |
| Android → Service | HTTP (에뮬레이터 → `10.0.2.2:8000`) / HTTPS (PA 443) | 8000 / 443 | [현재] |
| 브라우저 → Service | HTTP/HTTPS | 8000 / 443 | [현재] |
| Service → Edge, Service → Android | 없음 (PA 무료: WebSocket·push 불가 → Edge·Android가 polling) | — | [현재] 설계 제약 |

## 4. REST API

**[현재]**

| Method | 경로 | 인증 | 설명 |
| --- | --- | --- | --- |
| GET/POST | `/api_root/Post/` | 없음 | 게시물 목록·등록 (`author` 서버 지정) |
| GET/PUT/PATCH/DELETE | `/api_root/Post/<pk>/` | 없음 | 단건 (익명 삭제 가능 — BEFORE-02) |
| GET/PUT/PATCH | `/api_root/config/` | 없음 | 감시 설정 + Edge 상태 |
| POST | `/api_root/config/edge/` | 없음 | Edge heartbeat |
| GET | `/`, `/post/<pk>/`, `/post/new/`, `/post/<pk>/edit/` | 작성·수정만 로그인 | 웹 블로그 |

**[현재] Phase 1에서 추가 (2026-12-03)** — 위 표의 기존 API는 모두 토큰·세션 인증 필요(익명 401), 데이터는 본인 것만

| Method | 경로 | 요구조건 | 설명 |
| --- | --- | --- | --- |
| POST | `/api-token-auth/` | 2-1 | `username`, `password` → `{"token": ...}` (DRF `obtain_auth_token`). 실패 400 |
| GET | `/api_root/images/` | 2-4, 3-2 | 본인 게시물 중 이미지 있는 것, 최신순. `?q=` 제목·본문 검색. 필드 `id, title, text, created_date, published_date, image, file` |
| GET | `/api_root/images/<id>/` | 2-4 | 단건 |
| GET | `/api_root/images/<id>/file/` | 2-4, 3-2 | 이미지 바이트 (`FileResponse`, 토큰 필요) |
| GET/POST | `/accounts/login/`, POST `/accounts/logout/` | 2-1 | 웹 로그인·로그아웃 |
| POST | `/post/<id>/delete/` | 2-2 | 웹 게시물 삭제 (본인 글) |

**[현재] Phase 2 (F1)에서 추가 (2026-12-03)** — 모두 토큰·세션 인증, 본인 것만

| Method | 경로 | 호출 | 설명 |
| --- | --- | --- | --- |
| POST | `/api_root/sessions/` | Android | 공부 시작 `{subject, title}` → 201 READY. 진행 중 세션이 있으면 409 + 그 세션 |
| GET | `/api_root/sessions/`, `/api_root/sessions/<id>/` | Android·웹 | 목록·상세 (누적값, `timeline`, `study_ratio`, `edge_online`, `preview_url`, `post_id`) |
| GET | `/api_root/sessions/active/` | Android | `{session|null, edge_online, camera_ok}` |
| POST | `/api_root/sessions/<id>/stop/` | Android | READY→CANCELLED, RUNNING→STOPPING (Edge가 15초 이상 끊겨 있으면 서버가 DONE 처리, 공백은 측정 불가) |
| POST | `/api_root/edge/poll/` | Edge (2초, 측정 없을 때) | Edge 접속·카메라 기록, 응답 `{session|null, settings}` |
| POST | `/api_root/sessions/<id>/live/` | Edge (1초) | multipart: 상태·누적값·`timeline`(JSON)·`started_at`, 2초마다 `image`(미리보기). 응답 `{status, stop_requested}` |
| POST | `/api_root/sessions/<id>/finish/` | Edge | 최종값 + `image`(대표 이미지) → DONE, 기록 게시물 1건 (재요청해도 1건) |
| GET | `/api_root/sessions/<id>/preview/` | Android | 최신 미리보기 JPEG |
| GET/PUT | `/api_root/settings/` | Android | `daily_goal_min`, `phone_threshold_sec`(3~120), `away_threshold_sec`(5~600), `phone_alert` |

**[현재] Phase 3 (F2)에서 추가**

| Method | 경로 | 호출 | 설명 |
| --- | --- | --- | --- |
| GET | `/api_root/sessions/?subject=&date=YYYY-MM-DD&q=` | Android·웹 | 기록 목록 필터(날짜는 한국 시간 기준)·검색, 취소 제외 |
| PUT/PATCH | `/api_root/sessions/<id>/` | Android | 과목·제목만 수정 (게시물 제목도 변경) |
| DELETE | `/api_root/sessions/<id>/` | Android | 기록·영상·게시물·사진 삭제 (측정 중 409) |
| POST | `/api_root/sessions/<id>/video/init/` | Edge | `{size}` → `{received}` (이어받을 위치) |
| POST | `/api_root/sessions/<id>/video/chunk/` | Edge | multipart `offset`, `chunk`(≤2MB) → `{received}`, 위치가 다르면 409 |
| POST | `/api_root/sessions/<id>/video/complete/` | Edge | `duration_sec`, `image`(영상 썸네일) → DONE, 게시물 사진 교체 |
| POST | `/api_root/sessions/<id>/video/retry/` | Android | 업로드 재시도 요청 → Edge poll 응답 `retry_uploads` |
| GET | `/api_root/sessions/<id>/video/` | Android·웹 | 영상 (Range 206, 토큰·세션 인증, 본인만) |
| GET | `/records/`, `/records/<id>/`, POST `/records/<id>/delete/` | 웹 | 기록 목록·상세(영상·배속·이벤트 이동·수정)·삭제 |

세션 응답에 `upload_status`(NONE/UPLOADING/DONE/EXPIRED), `upload_progress`, `upload_stalled`, `video_url`, `video_duration_sec`, `thumbnail_url` 추가.

**[현재] Phase 4 (F3)에서 추가**

| Method | 경로 | 호출 | 설명 |
| --- | --- | --- | --- |
| GET | `/api_root/stats/?period=day\|week\|month&date=YYYY-MM-DD` | Android | 통계(`totals`, `previous`, `days`, `by_subject`, `hourly`, `goal`, `calendar`, `empty`). 날짜 생략 시 오늘(한국 시간), 잘못된 값 400 |
| GET | `/stats/?period=&date=` | 웹 | 같은 계산(`blog/stats.build_stats`)을 템플릿으로 표시 |

**[현재] Phase 5 (3-3 UI)에서 추가·변경**

| Method | 경로 | 호출 | 설명 |
| --- | --- | --- | --- |
| GET/PUT | `/api_root/settings/` | Android | 응답에 `username`, `video_storage_used_bytes`, `video_storage_limit_bytes`, `video_count`, `edge_seen_sec` 추가(읽기 전용) |
| GET | `/` | 웹 | 홈 대시보드 (이전에는 게시물 목록) |
| GET | `/posts/` | 웹 | Photo Blog 게시물 목록 (URL 이름 `post_list` 유지, 이전 `/`) |
| GET/POST | `/settings/` | 웹 | 설정 (앱과 같은 `UserSettings`) |

웹 화면의 시각은 `base.html`의 `{% timezone 'Asia/Seoul' %}`로 한국 시간 표시 (저장·계산은 UTC, TS-06).

## 5. 데이터 모델

**[현재]** `Post`(author FK User, title, text, created_date, published_date, image, clip, clip_expired), `MonitorConfig`(pk=1 단일 행).

**[현재] Phase 2** (`blog/models.py`, migration `0004`). F2에서 영상 필드 추가 예정

| 모델 | 주요 필드 | 관계 |
| --- | --- | --- |
| `StudySession` | user, uuid, subject, title, status(READY/RUNNING/STOPPING/DONE/CANCELLED), created_at, started_at, ended_at, stop_requested_at, current_state, total/study/phone/away/unavailable_sec, phone_count, away_count, longest_study_sec, timeline(JSON `[[상태, 시작 초, 끝 초]]`), last_edge_update, preview, post(1:1) | User 1:N |
| `UserSettings` | daily_goal_min(300), phone_threshold_sec(10), away_threshold_sec(30), phone_alert, edge_last_seen, camera_ok | User 1:1 |
| `Post` (기존) | `StudySession.post`로 연결 | 세션 종료 시 대표 이미지로 자동 게시 → Image Blog·이미지 API(2-4)에 표시 |

상태 판단 (Edge `studylens.StudyTracker`): 카메라 장애 → UNAVAILABLE 즉시 / 사람 30초 이상 없음 → AWAY / 사람 박스 안 휴대폰 10초 이상 → PHONE / 그 외 STUDYING. 확정 시 시작 시각 소급, 1.5초 미만 미검출 무시, 복귀 2초. 자세한 근거 `development-log.md` DEV-04.

## 6. 인증 [현재, Phase 1]

- DRF `TokenAuthentication`(Edge·Android) + `SessionAuthentication`(웹 브라우저). 기본 권한 `IsAuthenticated`, 조회 범위는 `author=request.user`(남의 데이터는 404).
- Edge: 시작 시 `STUDYLENS_USERNAME`/`STUDYLENS_PASSWORD` 환경변수로 `POST /api-token-auth/`(강의 코드 흐름) → `Authorization: Token <key>`. 값은 저장소에 두지 않는다.
- Android: 로그인 화면에서 토큰 발급 → 앱 전용 SharedPreferences(`AuthStore`)에 토큰만 저장. 401이면 토큰 삭제 후 로그인 화면.
- 한계: `/media/` 파일 URL 자체는 인증 없이 열림(정적 서빙). 영상 접근 차단은 F2에서 결정.
- 조회용 데모 계정: 권한 낮은 일반 계정, 다른 곳에 쓰지 않는 비밀번호를 `url.txt`에만 기록(사용자 결정 2026-12-02).

## 7. 영상 저장 [현재, Phase 3]

- 녹화: **640×360**(16:9 웹캠 비율 유지, 640×480에서 변경), 10 FPS, H.264(yuv420p), 오디오 없음, 400 kbps → 실측 39초 2.1MB(약 3.3MB/분). 녹화 중에는 조각 MP4, 종료 시 faststart MP4로 합침.
- 저장 위치: Edge `studylens_data/<uuid>/` → 서버 `PRIVATE_MEDIA_ROOT/videos/YYYY/MM/DD/session_<uuid>.mp4` (공개 `/media/` 아님). 둘 다 Git 제외.
- 업로드: 1MB 조각, 서버 offset 기준 이어받기, 실패 시 Edge 보존·15초 재시도, 앱 재시도 버튼 → Edge poll.
- 보관: `VIDEO_STORAGE_LIMIT_MB`(기본 300) 초과 시 오래된 영상 파일만 삭제(EXPIRED), 기록·썸네일 유지.
- **실제 경과 시간 기준 프레임 기록**: 추론은 약 6.8 FPS(BEFORE-01 실측)라 10 FPS 슬롯을 마지막 프레임으로 채워 영상 길이 = 세션 시간. 기존 `0.mp4`는 305초가 68.8초로 기록됨(BEFORE-04).
- Edge 대기열: 업로드 전 영상·메타데이터를 디스크에 저장, 성공 시 삭제, 실패 시 보존·재시도.
- PA 무료 512MB: 영상 보관 상한과 정리 정책 필요.
- **Phase 1.5 실측 (T15-02·03)**: 58MB 업로드 성공(속도 편차 큼), PA 정적 서버는 Range 미지원(항상 200 전체) → 영상은 Range(206)를 처리하는 Django 뷰로 토큰·세션 인증 후 제공한다. `/media/` 정적 매핑은 이미지·썸네일용으로 유지.

## 8. 기존 시스템에서 바뀌는 부분 (5쪽 색 표시 대상)

| 항목 | 기존 | StudyLens |
| --- | --- | --- |
| 게시 단위 | 객체 0→1 변화마다 1건 | 공부 세션 1회당 1건 |
| 인증 | 없음 | 토큰 |
| 영상 | 이벤트 전후 약 6초 클립 | 세션 전체 영상 |
| Edge 동작 시작 | 실행 즉시 상시 감시 | 사용자가 앱에서 공부를 시작했을 때만 측정·녹화 |
| Android | 게시물 사진 뷰어 | 로그인·측정·기록·영상·통계 앱 (하단 내비: 홈·기록·통계·설정, 기존 이미지 목록은 설정에서 진입) |
| 웹 | 상단 헤더 + 게시물 목록 | 사이드바(홈·공부 기록·통계·설정·이미지 블로그) + 홈 대시보드 |

## 9. 설계 대안과 선택 이유 (결정 시 추가)

| 주제 | 선택 | 대안과 버린 이유 |
| --- | --- | --- |
| 서버→Edge 지시 | Edge polling | WebSocket/push: PA 무료에서 불가 |
| 실시간 미리보기 | Edge가 저해상도 JPEG를 1~2초마다 덮어쓰기 업로드, 앱 polling | 영상 스트리밍(RTSP/WebSocket): PA 불가. 앱·브라우저 카메라 직접 사용: 지시서상 금지(카메라는 Edge만) |
| 시간 계산 기준 | Edge의 실제 경과 시간(monotonic) | 프레임 수·Android 타이머: 처리 속도·앱 상태에 따라 오차 |
| 영상 제공 | Range 지원 Django 뷰 (인증) | PA 정적 `/media/`: Range 미지원으로 위치 이동 불가(T15-03), 인증 없이 열림 |
| 영상 업로드 | 1MB 조각 업로드 + 이어받기 | 한 번에 업로드: PA 요청 시간 제한, 진행률 표시 불가, 끊기면 처음부터 |
| 영상 길이 맞춤 | 실제 시간 기준 10fps 반복 기록 | 추론 프레임만 기록: 6.8fps라 영상이 실제보다 짧아짐(BEFORE-04) |
| PA 계정 | 새 무료 계정 `hoyno` | 기존 `hoynola` 교체: 공통평가 02 서비스가 사라지고 디스크를 나눠 씀 |
