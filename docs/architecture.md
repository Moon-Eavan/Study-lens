# 아키텍처

> 상태 표기: **[현재]** = 코드에 있음(`a7c57f3` 기준), **[설계]** = 구현 전 계획. 구현하면 [현재]로 바꾸고 실제 경로·필드명으로 고친다.
> PPT 5쪽 시스템 구성도는 이 문서의 [현재] 내용으로만 그린다. 바뀐 부분은 색으로 표시한다.

## 1. 구성

| 시스템 | 실행 위치 | 기술 | 역할 |
| --- | --- | --- | --- |
| Edge | 노트북 (macOS, Intel) | Python 3.9, YOLOv5s(COCO 80), OpenCV, requests, imageio-ffmpeg | 노트북 내장 웹캠 입력, 객체 검출, 공부 상태 판단·시간 측정, 세션 전체 녹화, 결과 업로드 |
| Service | 로컬 `127.0.0.1:8000` → PythonAnywhere `https://hoynola.pythonanywhere.com` | Django 4.2, DRF 3.16, SQLite | 인증, 세션 관리, 공부 기록·영상·이미지 저장, 웹 UI, 통계 |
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

**[설계]** (이름·필드는 구현 때 확정)

| Method | 경로 | 요구조건 | 설명 |
| --- | --- | --- | --- |
| POST | `/api_root/sessions/` | F1·F2 | 공부 시작 (과목·제목) |
| GET | `/api_root/sessions/active/` | F1 | Edge·Android가 현재 세션 조회 |
| POST | `/api_root/sessions/<id>/live/` | F1 | Edge 상태·누적값·미리보기 |
| POST | `/api_root/sessions/<id>/stop/` | F1·F2 | 공부 종료 요청 |
| POST | `/api_root/sessions/<id>/upload/` | F2 | 영상·썸네일·구간·집계 (세션 UUID 멱등) |
| GET/PUT/DELETE | `/api_root/sessions/`, `/api_root/sessions/<id>/` | F2 | 기록 목록(과목·날짜·검색)·상세·수정·삭제 |
| GET | `/api_root/stats/?period=day|week|month&date=` | F3 | 통계 |
| GET/PUT | `/api_root/settings/` | F1·F3 | 일일 목표, 휴대폰·자리 비움 판단 기준 |

## 5. 데이터 모델

**[현재]** `Post`(author FK User, title, text, created_date, published_date, image, clip, clip_expired), `MonitorConfig`(pk=1 단일 행).

**[설계]**

| 모델 | 주요 필드 | 관계 |
| --- | --- | --- |
| `StudySession` | user, uuid(Edge 멱등 키), subject, title, status(READY/RUNNING/STOPPING/UPLOADING/DONE/FAILED), started_at, ended_at, 누적(study/phone/away/unavailable 초, phone/away 횟수, 최장 연속 공부), 현재 상태, 마지막 Edge 갱신, video, thumbnail | User 1:N |
| `StateSegment` | session, state, start_sec, end_sec (영상 기준 경과 초) | Session 1:N (타임라인·이벤트 이동) |
| `UserSettings` | daily_goal_min, phone_threshold_sec, away_threshold_sec, phone_alert | User 1:1 |
| `Post` (기존) | + session(1:1, 선택) | 세션 종료 시 썸네일로 자동 게시 → Image Blog·이미지 API와 연결 |

## 6. 인증 [현재, Phase 1]

- DRF `TokenAuthentication`(Edge·Android) + `SessionAuthentication`(웹 브라우저). 기본 권한 `IsAuthenticated`, 조회 범위는 `author=request.user`(남의 데이터는 404).
- Edge: 시작 시 `STUDYLENS_USERNAME`/`STUDYLENS_PASSWORD` 환경변수로 `POST /api-token-auth/`(강의 코드 흐름) → `Authorization: Token <key>`. 값은 저장소에 두지 않는다.
- Android: 로그인 화면에서 토큰 발급 → 앱 전용 SharedPreferences(`AuthStore`)에 토큰만 저장. 401이면 토큰 삭제 후 로그인 화면.
- 한계: `/media/` 파일 URL 자체는 인증 없이 열림(정적 서빙). 영상 접근 차단은 F2에서 결정.
- 조회용 데모 계정: 권한 낮은 일반 계정, 다른 곳에 쓰지 않는 비밀번호를 `url.txt`에만 기록(사용자 결정 2026-12-02).

## 7. 영상 저장 [설계]

- 녹화: 640×480, 10 FPS, H.264(yuv420p, faststart), 오디오 없음, 목표 400 kbps → 약 3MB/분, 180MB/시간. 실측 후 조정하고 이유 기록.
- **실제 경과 시간 기준 프레임 기록**: 추론은 약 6.8 FPS(BEFORE-01 실측)라 10 FPS 슬롯을 마지막 프레임으로 채워 영상 길이 = 세션 시간. 기존 `0.mp4`는 305초가 68.8초로 기록됨(BEFORE-04).
- Edge 대기열: 업로드 전 영상·메타데이터를 디스크에 저장, 성공 시 삭제, 실패 시 보존·재시도.
- PA 무료 512MB: 영상 보관 상한과 정리 정책 필요(Phase 1.5에서 실제 사용량·요청 크기 제한·Range 재생 확인).

## 8. 기존 시스템에서 바뀌는 부분 (5쪽 색 표시 대상)

| 항목 | 기존 | StudyLens |
| --- | --- | --- |
| 게시 단위 | 객체 0→1 변화마다 1건 | 공부 세션 1회당 1건 |
| 인증 | 없음 | 토큰 |
| 영상 | 이벤트 전후 약 6초 클립 | 세션 전체 영상 |
| Edge 동작 시작 | 실행 즉시 상시 감시 | 사용자가 앱에서 공부를 시작했을 때만 측정·녹화 |
| Android | 게시물 사진 뷰어 | 로그인·측정·기록·영상·통계 앱 |

## 9. 설계 대안과 선택 이유 (결정 시 추가)

| 주제 | 선택 | 대안과 버린 이유 |
| --- | --- | --- |
| 서버→Edge 지시 | Edge polling | WebSocket/push: PA 무료에서 불가 |
| 실시간 미리보기 | Edge가 저해상도 JPEG를 1~2초마다 덮어쓰기 업로드, 앱 polling | 영상 스트리밍(RTSP/WebSocket): PA 불가. 앱·브라우저 카메라 직접 사용: 지시서상 금지(카메라는 Edge만) |
| 시간 계산 기준 | Edge의 실제 경과 시간(monotonic) | 프레임 수·Android 타이머: 처리 속도·앱 상태에 따라 오차 |
