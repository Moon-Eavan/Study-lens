# AI 활용 기록 (PPT 19쪽)

PPT 표 4칸(사용한 도구 / 맡긴 범위 / 결과를 검증한 방법 / 본인이 직접 고친 부분과 이유)으로 옮길 수 있게 작성한다.
- **검증 주체**를 반드시 구분한다: `Claude 자동`(Claude가 명령 실행·판정) / `사용자`(사용자가 직접 실행·확인).
- "본인이 직접 고친 부분"에는 사용자가 실제로 수정한 내용만 적는다. Claude가 바꾼 코드를 사용자가 고쳤다고 쓰지 않는다. 확인 전에는 `미확인`.
- AI가 작성한 코드도 구두 확인 질문 대상이므로, 핵심 내용은 `oral-check.md`에 설명을 남긴다.

## PPT 19쪽 요약 표 (작업이 쌓이면 갱신)

| 사용한 도구 | 맡긴 범위 (파일·기능) | 결과를 검증한 방법 | 본인이 직접 고친 부분과 이유 |
| --- | --- | --- | --- |
| Figma Make | StudyLens UI 프로토타입 (로그인·홈·측정·결과·기록·상세·통계·설정 화면, React 코드) | 미확인 — 사용자 기재 필요 | 미확인 |
| ChatGPT | 기능 설계·프로토타입 검토 (사용자 언급) | 미확인 — 사용자 기재 필요 | 미확인 |
| Claude Code (Claude Opus 5.5) | 아래 상세 기록 참고 | 아래 상세 기록 참고 | 아래 상세 기록 참고 |

## 상세 기록

### AI-01 — 2026-12-02 · Phase 0 분석·적용 전 측정·구조 정리 (관련: 공통 전체, F1~F3 적용 전)

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | 저장소·문서·코드 분석, PPT 양식 v2.0 텍스트 추출, Figma Make 소스(`App.tsx`, `index.css`) 읽기, 적용 전 측정 진행(서버·`detect.py` 실행/종료, 화면 캡처), 측정값 집계, 폴더 이름 변경(`git mv`), 문서 작성(CLAUDE.md, README.md, docs/*) |
| AI가 작성·수정한 코드 | 없음 (코드 변경 없음. `.gitignore` 경로 5줄만 `PhotoBlogServer/` → `Service_System/`) |
| 검증 명령 | `python manage.py test blog` (50 OK), DB 조회로 게시물 11건·시각 집계, ffmpeg로 클립 11개·`0.mp4` 길이 측정, `git status`로 이름 변경 245건 확인, `git check-ignore`로 DB·venv·모델·runs 제외 확인 |
| 테스트 입력 | 사용자 본인 웹캠, 5분 시나리오 (`evidence-checklist.md`) |
| 실제 결과 | `test-results.md` BEFORE-01~04 |
| 검증 주체 | Claude 자동 (명령 실행·집계·캡처), 사용자 (카메라 앞 시나리오 동작) |
| 캡처 방식 | Claude가 macOS `screencapture`로 실행 중인 iTerm2·Chrome 화면을 찍고, 이미지를 열어 경로·시각 표시와 가독성 확인 |
| 사용자 직접 확인 필요 | 캡처 파일 내용 최종 확인 (`../Study-lens-docs/captures/`) — 미확인 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `14c2cdb` (커밋은 사용자가 직접 실행) |
| 증빙 ID | B-01 ~ B-08 |

### AI-02 — 2026-12-03 · Phase 1 공통 요구조건 (2-1, 2-2, 2-3, 2-4, 1-4, 3-1, 3-2)

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | `Service_System/mysite/settings.py`·`urls.py`, `blog/views.py`·`serializers.py`·`urls.py`·`tests.py`·템플릿(토큰 인증, 이미지 API, 웹 로그인·삭제), `Edge_System/yolov5/changedetection.py`·`monitorconfig.py`(토큰 발급·헤더), `Client_System` `AuthStore`·`LoginActivity`·`MainActivity` 등(로그인, 이미지 API 사용) |
| AI가 작성·수정한 코드 | `development-log.md` DEV-03 표 전체 (신규 파일 4개, 수정 파일 22개) |
| 검증 명령 | `manage.py test blog`(73 OK), 임시 서버 8765 + `detect.py`(정상·잘못된 비밀번호·환경변수 없음), curl로 사용자별 이미지 API, `gradlew assembleDebug`, `adb`로 에뮬레이터 로그인·동기화·상세·로그아웃 조작과 `screencap` 확인 |
| 테스트 입력 | 자동 검증은 샘플 이미지로 만든 10초 영상과 테스트 계정 `edge3591`·`other3591`(임시 DB, 비밀번호는 임의 생성·저장소 밖) |
| 실제 결과 | `test-results.md` T1-01~T1-06 PASS |
| 검증 주체 | Claude 자동. 사용자 직접 검증은 아직 없음 (T1-07·T1-08 NOT TESTED) |
| 사용자 직접 확인 필요 | 본인 계정으로 웹 로그인·Android 로그인, 웹캠 게시 — 미확인 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `303bbeb` (커밋·push는 사용자) |

### AI-03 — 2026-12-03 · PythonAnywhere 배포 안내·점검 (Phase 1.5)

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | PA 배포 절차 안내(명령·Web 탭 설정·WSGI 내용), 외부 동작 확인(curl), 영상 업로드·Range 점검, 404 원인 확인(캡처·콘솔 화면 확인), 테스트 데이터 삭제, 데모 계정 비밀번호 생성 |
| AI가 작성·수정한 코드 | 없음 (설정 안내만) |
| 사용자가 직접 한 작업 | 새 PA 계정 가입, 콘솔에서 clone·설치·migrate·createsuperuser·collectstatic, Web 탭·WSGI 설정, 데모 계정 생성, Reload |
| 검증 | `test-results.md` T15-01~05, `troubleshooting.md` TS-02 |
| 검증 주체 | Claude 자동(curl·화면 캡처 확인), 사용자(PA 설정·Reload) |
| 사용자 직접 수정 | 없음 (코드 수정 없음) |
| 관련 커밋 | 다음 커밋 (문서만) |

### AI-04 — 2026-12-03 · Phase 2 F1 순공부 시간 측정

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | F1 전체 설계·구현: `Edge_System/yolov5/studylens.py`(상태 판단·시간 누적·서버 보고), `test_studylens.py`, `changedetection.py`·`detect.py` 연결, `Service_System/blog` 세션·설정 모델·API·테스트, `Client_System` 공부 시작·실시간·결과 화면(Figma Make 디자인을 Java/XML로 옮김) |
| AI가 작성·수정한 코드 | `development-log.md` DEV-04 표 |
| 검증 명령 | `python -m unittest test_studylens`(17 OK), `manage.py test blog`(93 OK), 임시 서버 + 샘플 영상 `detect.py` 연동, `gradlew assembleDebug`, `adb`로 에뮬레이터 조작·화면 확인 |
| 테스트 입력 | 상태 시나리오(프레임 0.15초 간격 재생), 샘플 이미지 영상(자동 검증용) |
| 실제 결과 | T2-01~T2-04 PASS. 연동 중 `edge_online` 오류를 발견해 수정 |
| 검증 주체 | Claude 자동(T2-01~04). 본인 웹캠 실측 AFTER-01(T2-05)은 사용자 동작 + Claude 실행·캡처 |
| 사용자 직접 검증 | 2026-12-03 사용자가 `manage.py test blog`와 `python -m unittest test_studylens`를 직접 실행해 결과 확인 (사용자 보고). AFTER-01을 사용자가 직접 수행(앱 로그인·시작·종료, 카메라 앞 동작). 패딩 오검출을 보고 사용자가 패딩을 치움(코드 수정 아님) |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `b028ccd`, `bac5930` (커밋·push는 사용자) |

### AI-05 — 2026-12-03 · Phase 3 F2 세션 전체 영상

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | F2 전체: `Edge_System/yolov5/studyrecorder.py`·`studyupload.py`·`studylens.py` 녹화 연결, `Service_System/blog/video.py`·세션 영상 API·웹 기록 화면·테스트, `Client_System` 기록 목록·상세(영상)·결과 업로드 카드 |
| AI가 작성·수정한 코드 | `development-log.md` DEV-05 표 |
| 검증 명령 | `python -m unittest test_studyrecorder`(실제 인코딩), `manage.py test blog`(111 OK), 임시 서버 + 샘플 영상 연동, 서버 중단 업로드 재시도, ffmpeg·OpenCV로 영상 길이·20초 위치 화면 확인, curl Range, 에뮬레이터 adb 조작(재생·이동·배속·수정·삭제) |
| 실제 결과 | T3-01~T3-05 PASS |
| 검증 주체 | Claude 자동. 본인 웹캠·PA 실측(T3-06~08)은 아직 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `6a4f9e9` (사용자) |

### AI-06 — 2026-12-04 · F2 웹캠 실측, 오검출 수정(TS-04), 영상 없음 표시 수정(TS-05)

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | 실측 진행(Edge 실행·자동 캡처·로그 분석), 오류 원인 분석(TS-04 로그 프레임 집계, TS-05 상태 판단 코드), TS-05 코드 수정(`models.py` `video_expected`, `serializers.py`, `views.py`, `studylens.py` `has_video`, Android `UploadStatus`·`RecordDetailActivity`·`SessionResultActivity`, 웹 템플릿), `PERSON_CONF` 주석 갱신 |
| **사용자가 직접 고친 부분** | **`Edge_System/yolov5/studylens.py` 28행 `PERSON_CONF = 0.5` → `0.8`.** 이유: 빈 의자의 옷이 사람으로 잡혀 자리 비움이 판정되지 않음(TS-04). 사용자가 직접 테스트해 값을 정함 — 사용자 실측: 고개를 숙여도 사람 신뢰도는 0.8보다 높았고, 걸려 있는 옷 같은 오검출은 높아도 약 0.7이어서 그 사이인 0.8로 정함 (사용자 보고, 2026-12-04) |
| 검증 | Claude 자동: 단위 테스트 17개(사용자 수정 후), 서버 112개(TS-05 테스트 추가). 사용자 동작 + Claude 캡처: 수정 후 재측정 F2-02에서 자리 비움 41초 판정, 이벤트 선택 시 휴대폰 장면 재생 |
| 사용자 직접 확인 필요 | TS-05 수정 후 PA 앱 화면 — 미확인 |
| 관련 커밋 | `fd1fd86` (사용자) |

### AI-07 — 2026-12-04 · Phase 4 F3 통계

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | `Service_System/blog/stats.py`(통계 계산), 통계 API·웹 페이지·테스트, `Client_System` `StatsActivity`·`StatsCharts`(Canvas 차트) |
| 검증 | `manage.py test blog`(122 OK, 손으로 계산한 기대값과 비교하는 테스트 10개), 에뮬레이터에서 시험 데이터로 화면 확인 |
| 검증 주체 | Claude 자동(T4-01~03). T4-04는 사용자가 앱·웹에 로그인하고 Claude가 손 합산과 비교·캡처 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `517cd50` (사용자) |

### AI-08 — 2026-12-04 · Phase 5 Figma UI (3-3), 웹 시각 오류(TS-06)

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5), Figma MCP(Figma Make 코드 읽기) |
| 맡긴 범위 | Figma Make(React) 화면을 Android Java/XML·Django 템플릿/CSS로 다시 구현: Android 홈·하단 내비·설정·로그인, 웹 사이드바·홈·설정·로그인, 설정 API 실제 저장 공간 필드, 웹 통계 이전 기간 문구, 웹 시각 한국 시간 표시 |
| 검증 | `manage.py test blog` 131 OK(새 테스트 8개: 설정 실제 값, 웹 홈 실제 값·본인 기록만, `/posts/` 이동, 사이드바 저장 공간, 웹 설정 저장·범위 거부, 이전 기간 문구, KST 표시), `assembleDebug`, 에뮬레이터·Chrome에서 로컬 시험 서버로 화면 확인, 앱에서 목표를 3시간으로 바꾸고 서버 응답 `daily_goal_min: 180`·웹 설정·홈 반영 확인 |
| 검증 주체 | Claude 자동 (T5-01~05, T5-08). T5-07(PA)은 사용자가 앱·웨일에 로그인하고 Claude가 값 비교·캡처 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | `80d30d5` (사용자) |

### AI-09 — 2026-12-04 · 사용자 시나리오 촬영(SCN-01), TS-07 수정

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | Edge 실행·adb로 앱 조작·시간 맞춰 자동 캡처(스크립트), 웹 화면 조작·캡처, 웹·앱 값 비교, `format_duration` 반올림 수정 |
| 검증 | 화면 값과 Edge 로그·API 응답 대조(전체 200초 = 114+25+60, 오늘 302초 = 188+114), 웹 2배속은 두 캡처의 영상 시각 차이(4초 → 9초), 테스트 133 OK |
| 검증 주체 | 사용자: 로그인, 웹캠 앞에서 공부·휴대폰 보기·자리 비우기. Claude: 조작·캡처·값 비교 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | (사용자 커밋 후 기입) |

### AI-10 — 2026-12-05 · Phase 6 PythonAnywhere 통합·예외 증빙, TS-08·TS-09 수정

| 항목 | 내용 |
| --- | --- |
| 도구 | Claude Code (Claude Opus 5.5) |
| 맡긴 범위 | 공통 요구조건 PythonAnywhere 확인(curl·웹 조작), 웹캠 세션 3회의 Edge 실행·앱 조작·자동 캡처(스크립트), Edge 강제 종료(Ctrl+C), 업로드 시작 순간 맥 Wi-Fi 끄기/켜기(`networksetup`, 사용자 동의), 기록 삭제·통계 비교, 앱 오류 2건(TS-08·TS-09) 원인 분석·수정 |
| 검증 | API 응답 코드·바이트 수, Edge 로그와 앱·웹 화면 값 대조(91초, 162 = 129 + 33, 4분 33초 → 3분 41초), logcat, 수정 후 같은 조건 재시험(TS-09 기록 상세) |
| 검증 주체 | 사용자: 비밀번호 입력(`read -s`), 웹캠 앞 공부. Claude: 조작·캡처·값 비교 |
| 사용자 직접 수정 | 없음 |
| 한계 | 결과 화면의 TS-09 수정은 실제 재현 시험 전(NOT TESTED). 스톱워치 오차 시험(T2-07) 미실행 |
| 관련 커밋 | (사용자 커밋 후 기입) |
