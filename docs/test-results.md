# 테스트 결과

PASS / FAIL / NOT TESTED로 기록한다. 실행하지 않은 테스트는 NOT TESTED. 예상값·가상 수치를 실제 측정값으로 적지 않는다.
"수행" 칸: `자동`(Claude가 명령으로 실행·판정) / `사용자`(사용자가 직접 동작·확인) / `자동+사용자`(Claude가 실행, 사용자가 카메라 앞 동작).

## 0. 기존 코드 베이스라인 (Phase 0)

| ID | 관련 | 목적 | 실행 | 결과 | 판정 | 수행 | 커밋 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T0-01 | 공통 | 가져온 Django 코드가 이 저장소에서 동작하는지 | `python manage.py test blog` | `Ran 50 tests ... OK` (2026-12-02) | PASS | 자동 | `a7c57f3` |
| T0-02 | 공통 | 폴더 이동 후 Django 동작 | `Service_System/`에서 venv 재생성 후 `python manage.py test blog` | `OK` (2026-12-02) | PASS | 자동 | `14c2cdb` |
| T0-03 | 공통 | 폴더 이동 후 Android 빌드 | `Client_System/`에서 `./gradlew assembleDebug` (Android Studio JBR) | BUILD 성공, `app-debug.apk` 생성 (deprecated API 경고만) | PASS | 자동 | `14c2cdb` |
| T0-04 | 공통 | 폴더 이동 후 YOLO 환경 | `Edge_System/yolov5/venv` 재생성, `import torch, numpy, cv2` | torch 2.2.2, numpy 1.26.4 | PASS | 자동 | `14c2cdb` |

## 1. 적용 전 측정 (기존 시스템, 7쪽 필요성 / 14쪽 F1·F2·F3 적용 전)

### BEFORE-01 — 5분 공부 시나리오 (2026-12-02 23:30:18 ~ 23:35:23 KST)

- 코드: `a7c57f3` 그대로 (수정 없음). 로컬 Django `127.0.0.1:8000`(새 DB, 게시물 0건에서 시작) + `detect.py --source 0`
- 서버 감시 설정 기본값: 전체 클래스, 신뢰도 0.5, 재등록 대기 0초. `detect.py` 자체 `conf_thres=0.25`
- 환경: MacBook Pro (Intel x86_64) 내장 웹캠, Python 3.9.5, torch 2.2.2 CPU
- 입력: 본인 웹캠. 시나리오와 정답은 `docs/evidence-checklist.md` "적용 전 공통 시나리오"
- 수행: 자동+사용자 (Claude가 서버·`detect.py` 실행·종료(305초 후 SIGINT), 사용자가 카메라 앞에서 시나리오 동작)
- 원시 자료(저장소 밖): `../Study-lens-docs/logs/B-01_detect.log`, DB 조회 결과

**게시 이벤트** (시각 = 첫 프레임 23:30:17 기준 경과, `published_date`)

| # | 경과 | 제목 | text | 시나리오 구간 |
| --- | --- | --- | --- | --- |
| 1 | 0:00 | person | person | 공부 시작 |
| 2 | 2:02 | remote | remote, cell phone | 휴대폰 사용 |
| 3 | 2:05 | remote | remote, cell phone | 휴대폰 사용 |
| 4 | 2:08 | cell phone | cell phone | 휴대폰 사용 |
| 5 | 2:18 | cell phone | cell phone | 휴대폰 사용 |
| 6 | 3:03 | remote | remote, person | 자리 비움 시작(일어나는 동작) |
| 7 | 3:07 | person | person | 자리 비움 |
| 8 | 3:12 | refrigerator | refrigerator, chair, toilet, person | 자리 비움 (빈 방 오검출) |
| 9 | 3:15 | knife | knife, person | 자리 비움 (오검출) |
| 10 | 3:59 | person | person, refrigerator | 복귀 |
| 11 | 4:14 | remote | remote, cell phone | 짧은 휴대폰 노출 (예외 사례) |

**측정값**

| 항목 | 값 |
| --- | --- |
| 실제 경과 시간 | 305초 (시나리오 300초) |
| 생성 게시물 | **11건** (공부 1회에 대해) |
| 게시물에 담긴 시간·상태 정보 | 없음 (필드: author, title, text, created_date, published_date, image, clip, clip_expired) |
| 프로그램이 계산한 순공부 시간 | 계산 불가 (기능 없음). 일반 타이머 기준이면 300초 전체가 공부 |
| 정답 순공부 / 휴대폰 / 자리 비움 | 180초 / 60초 / 60초 |
| 클립 | 11개, 길이 3.3~6.2초, **합계 64.8초 = 세션 300초의 21.6%** |
| 휴대폰 사용 60초 동안 게시 | 4건 (`remote`·`cell phone`이 번갈아 검출되며 반복 등록) |
| 휴대폰을 `remote`로 오인한 게시 | 4건 (#2·3·6·11의 제목) |
| 자리 비움 중 오검출 클래스 | refrigerator, chair, toilet, knife (#8·9·10) |
| 짧은 휴대폰 노출(약 2초) | 즉시 1건 게시 (#11) — 연속 감지 기준 없음 |
| 검출 프레임 | 2,063프레임, 평균 추론 101.7ms (약 6.8 FPS) |
| 사람 오검출 | 시작 직후 사람 1명인데 `2 persons` (오른쪽 걸린 패딩), 기본 `conf_thres=0.25` 출력 |

**관찰한 기존 방식의 한계** (7쪽 "기존 방식의 한계" 초안)

1. 객체가 새로 나타날 때(0→1)마다 게시하므로 공부 1회가 11개 조각 게시물로 흩어지고, 순공부·휴대폰·자리 비움 시간을 알 수 없다.
2. 클립은 이벤트 전후 약 6초라 5분 중 21.6%만 영상으로 남고, 공부 전체를 다시 볼 수 없다.
3. 2초짜리 휴대폰 노출도 바로 게시된다(연속 감지 기준 없음). 휴대폰이 `remote`로 자주 오인된다.
4. 사람이 없을 때 배경 물체 오검출(refrigerator, toilet, knife 등)이 게시물로 남는다.
5. 게시물에 시간 정보가 없어 일·주·월 통계를 낼 수 없다.

### BEFORE-02 — 기존 API 인증 (2-1 비교)

| 요청 | 결과 | 시각 |
| --- | --- | --- |
| 토큰 없이 `POST /api_root/Post/` (title `B-07 무인증 게시 3591`) | `HTTP 201` | 2026-12-02 23:38:40 |
| 토큰 없이 `DELETE /api_root/Post/12/` (위에서 만든 테스트 글) | `HTTP 204` | 2026-12-02 23:38:40 |

판정: 기존 시스템은 인증 없이 게시·삭제가 된다 (2-1 미충족 확인). 수행: 자동.

### BEFORE-03 — 서버 중단 시 이벤트 처리 (F2 업로드 실패 적용 전)

- 2026-12-02 23:47:48 ~ 23:48:51 KST. 로컬 Django 서버를 종료(`server check: 000`)한 상태에서 `detect.py --source 0` 약 50초 실행 → 서버 재시작 → 웹 목록 확인
- 수행: 자동+사용자 (Claude가 서버 중단·실행·종료·재시작, 사용자가 카메라 앞에서 착석·휴대폰 노출)

| 항목 | 값 |
| --- | --- |
| 발생 이벤트 | 5건 (person 2, remote/cell phone 3) |
| 전송 결과 | 5건 모두 `ChangeDetection: 전송 실패 ... Connection refused` |
| 재시도 | 없음 (코드에 재전송 로직 없음: `changedetection.py` `upload()`의 `except requests.RequestException`에서 출력만) |
| 서버 재시작 후 목록 | 11건 그대로 (실패한 5건은 서버에 도착하지 않음) |
| Edge 디스크 | 사진·클립 파일은 `runs/detect/exp2/detected/…`에 남지만, 제목·text·시각(이벤트 메타데이터)은 메모리에만 있다가 사라져 재전송할 수 없음 |

판정: 기존 시스템은 업로드 실패 시 기록이 서버에 남지 않고 복구되지 않는다.

### BEFORE-04 — 기존 `detect.py`가 저장하는 실행 영상 (F2 적용 전)

upstream `detect.py`는 웹캠 입력을 `runs/detect/expN/0.mp4`로 저장한다 (로컬 전용, 게시·세션과 연결 없음).

| 항목 | 값 |
| --- | --- |
| 실제 실행 시간 (BEFORE-01) | 305초 (23:30:18 ~ 23:35:23), 처리 프레임 2,063개 |
| 저장 영상 `runs/detect/exp/0.mp4` | **68.8초**, 30fps로 기록, 1280×720 mp4v, 40MB |
| 원인 | 실제 처리 속도(약 6.8fps)와 무관하게 30fps로 프레임을 기록 → 영상이 실제보다 약 4.4배 빨리 재생됨 |
| 의미 | 영상 시각과 실제 시각이 맞지 않아 "감지 이벤트 → 영상 위치 이동"에 쓸 수 없고, 서버 업로드·게시도 없다. F2는 실제 경과 시간 기준으로 프레임을 기록해야 한다 |

수행: 자동 (ffmpeg로 길이 확인, 캡처 B-08).

## 2. 공통 요구조건 (Phase 1)

| ID | 관련 | 목적 | 실행 | 결과 | 판정 | 수행 | 커밋 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1-01 | 2-1·2-2·2-3·2-4 | Django 자동 테스트 | `cd Service_System && venv/bin/python manage.py test blog` | `Ran 73 tests ... OK` (2026-12-03). 토큰 발급(정상 200·같은 토큰·잘못된 비밀번호 400), 익명·잘못된 토큰 401, 남의 글 목록 제외·상세/삭제 404, 본인 삭제 204, 이미지 API 목록(본인·이미지 있는 것만·최신순)·검색·단건·파일 바이트(image/png)·읽기 전용(405), 웹 로그인 필요·본인 글만·남의 글 수정/삭제 404·삭제는 POST만 | PASS | 자동 | `303bbeb` |
| T1-02 | 1-4·2-1 | Edge 토큰 발급·게시 | 임시 서버 복사본(포트 8765, 실제 DB 미사용) + 테스트 계정 `edge3591`, 샘플 이미지로 만든 10초 영상 `detect.py --source test10s.mp4` | 정상 비밀번호: `토큰 발급 성공`, heartbeat 연결, 게시 2건 `<Response [201]>` | PASS | 자동 | `303bbeb` |
| T1-03 | 2-1 (예외) | Edge 잘못된 계정 | 같은 조건, `STUDYLENS_PASSWORD=wrong` / 환경변수 없음 | 토큰 발급 400 → heartbeat 401, 게시 `<Response [401]>`, 검출은 계속 / 환경변수 없음 안내 출력 후 401 | PASS | 자동 | `303bbeb` |
| T1-04 | 2-4 (예외) | 이미지 API 사용자 분리 | 위 서버에서 curl: `edge3591` 토큰으로 목록·파일, `other3591` 토큰, 토큰 없음 | `edge3591` 목록 2건·파일 200 image/jpeg 48,462B / `other3591` 목록 `[]`·같은 파일 404 / 토큰 없음 401 | PASS | 자동 | `303bbeb` |
| T1-05 | 3-1·3-2·2-1 | Android 로그인·이미지 API | 에뮬레이터(Medium Phone API 36), 앱을 8765 서버로 빌드 | 빈 칸 → "아이디와 비밀번호를 입력해 주세요", 잘못된 비밀번호 → 서버 400·"아이디 또는 비밀번호를 다시 확인" 표시, 정상 → 목록 화면, 동기화 → `GET /api_root/images/`·`/images/2/file/`·`/images/1/file/` 200, 사진 2장 표시, 상세 사진도 `/file/` 200, 로그아웃 → 재실행 시 로그인 화면 | PASS | 자동 | `303bbeb` |
| T1-06 | 공통 | 빌드 | `./gradlew assembleDebug` | 성공 (deprecated API 경고만) | PASS | 자동 | `303bbeb` |
| T1-07 | 1-4 | 본인 웹캠으로 토큰 게시 (증빙용) | 사용자 계정 + `detect.py --source 0` | — | NOT TESTED | 사용자 | |
| T1-08 | 2-1~2-4, 3-1~3-2 | PythonAnywhere에서 동일 동작 | 배포 후 | — | NOT TESTED | 사용자+자동 | |

T1-02~T1-05의 입력은 자동 검증용 샘플 이미지(`bus.jpg`, `zidane.jpg`)다. PPT 증빙은 본인 웹캠 입력으로 따로 찍는다(T1-07).

## 3. PythonAnywhere 사전 점검 (Phase 1.5, 2026-12-03)

배포: 새 무료(Beginner) 계정 `hoyno` → `https://hoyno.pythonanywhere.com` (공통평가 02 서비스 `hoynola`는 그대로 유지). 코드 `303bbeb`, 가상환경 `studylens-venv`(Python 3.10), `DEBUG=False`. 배포 작업은 사용자, 외부 확인은 Claude(curl).

| ID | 목적 | 실행 | 결과 | 판정 | 수행 |
| --- | --- | --- | --- | --- | --- |
| T15-01 | 배포 기본 동작 | curl `/`, `/accounts/login/`, `/api_root/`·`/images/`·`/Post/`, `/static/…css`, 없는 주소, `/api-token-auth/` 틀린 계정 | `/` 302 → 로그인, 로그인 200, API 401(토큰 없음), static 200, 없는 주소 404(디버그 화면 아님), 토큰 발급 실패 400 | PASS | 자동 |
| T15-02 | 영상 크기 업로드 | 데모 계정 `demo3591` 토큰으로 `POST /api_root/Post/` multipart `clip` (640×480, 10fps, H.264 400kbps 테스트 패턴 영상) | 5분 14.6MB: 201, 246초(약 59KB/s) / 20분 58.4MB: 201, 24.5초(약 2.4MB/s). 크기 제한 없이 성공, 속도 편차 큼 | PASS | 자동 |
| T15-03 | 정적 파일 Range 지원 | `curl -r` 로 `/static/` CSS와 `/media/` 영상 일부 요청 | 둘 다 `200` + 파일 전체(`Content-Length` 전체 크기). `206 Partial Content` 없음 → **PA 정적 서버는 Range 미지원** | 확인(제약) | 자동 |
| T15-04 | `/media/` 제공 | 업로드 직후 영상 URL | 처음 404 → Reload 후 200 video/mp4, 브라우저 재생 (TS-02) | PASS (수정 후) | 자동+사용자 |
| T15-05 | 정리 | 테스트 게시물 2건 `DELETE` | 204, 목록 `[]`, 파일 URL 404 (파일도 삭제됨) | PASS | 자동 |

**결정 (F2 설계 반영)**
- 영상 길이 3MB/분 기준, 20분 영상 업로드는 가능. 업로드 시간이 수십 초~수 분으로 들쑥날쑥 → 진행 표시·실패 시 Edge 보존·재시도 필요.
- 재생 위치 이동·이벤트 위치 이동을 위해 영상은 `/media/` 정적 URL이 아니라 **Range를 처리하는 Django 뷰(토큰·세션 인증)** 로 제공한다. 이 방식은 다른 사용자의 영상 접근 차단도 함께 해결한다.
- 디스크 512MB(무료): 영상 보관 상한을 설정값으로 두고 넘으면 오래된 영상부터 정리 (이전 과제 클립 보관 정책 방식 재사용 검토).

## 4. F1 순공부 시간 측정 (Phase 2)

| ID | 목적 | 실행 | 결과 | 판정 | 수행 |
| --- | --- | --- | --- | --- | --- |
| T2-01 | 상태 판단·시간 누적 로직 | `cd Edge_System/yolov5 && venv/bin/python -m unittest test_studylens` (프레임 간격 0.15초로 시나리오 재생) | 17개 OK: 사람만 120초=공부 120 / 휴대폰 15초(기준 10초)=PHONE 15·처음 본 시각부터 / 2초 노출=공부 유지(예외 사례) / 깜빡이는 휴대폰=1회 / 40초 부재(기준 30)=AWAY 40 / 20초 부재=공부 유지 / 빈 방 0.3초 오검출은 복귀 아님 / 카메라 장애 10초=측정 불가 10 / **5분 시나리오: 순공부 180·휴대폰 60·자리 비움 60(정답과 ±0.5초)** / 무작위 200구간에서 합계=전체·구간 연속 / Edge 재시작 공백=측정 불가 / 프레임 판단 6종(손에 든 휴대폰, 책상 위 휴대폰, 사람 없음, remote, 낮은 신뢰도·작은 사람) | PASS | 자동 |
| T2-02 | 세션·설정 API | `manage.py test blog` | 93개 OK (세션 시작·409 중복·입력 검증·측정값 위조 불가·Edge poll·live(READY→RUNNING, 합계 불일치·구간 오류·최장>순공부 400)·미리보기 본인만·남의 세션 404·종료→finish→게시물 1건·재요청 중복 없음·이미지 API에 표시·시작 전 취소·Edge 끊김 종료 시 공백을 측정 불가로·익명 401·설정 기본값·범위 검증·live가 Edge 연결 상태 갱신) | PASS | 자동 |
| T2-03 | Edge↔서버 연동 | 임시 서버(8765) + 샘플 이미지 40초 영상 `detect.py`, curl로 시작·종료 | 세션 READY → Edge 자동 시작(`StudyLens: 공부 시작 …`) → RUNNING·미리보기 저장 → 종료 요청 → Edge `종료 요청 받음`·`공부 종료 … 기록 게시물 1` → 세션 DONE, 이미지 API에 `[자료구조] F1 연동 시험 3591`. 처음 실행에서 측정 중 `edge_online=False` 발견 → live 보고 때도 연결 상태 갱신하도록 수정 후 테스트 추가 | PASS (수정 후) | 자동 |
| T2-04 | Android 흐름 | 에뮬레이터 + 임시 서버 + 120초 영상 Edge: 로그인 → 공부 시작(제목 `F1 app test 3591`) → 실시간 화면 → 종료 확인 → 결과 | 시작 화면에 실제 Edge 상태(실행 전 "연결 안 됨") / 측정 화면에 Edge 미리보기·순공부 타이머 1초 갱신·상태 `공부 중` / 종료 후 결과 화면 `1분 16초`, 비율 100%(사람만 나오는 영상), 게시물 #2 — Edge 로그 `전체 76초 = 순공부 76`과 일치 | PASS | 자동 |
| T2-05 | **적용 후 5분 시나리오 (본인 웹캠, BEFORE-01과 같은 조건)** | 사용자 계정·PA 서버·에뮬레이터 앱 | — | NOT TESTED | 자동+사용자 |
| T2-06 | 연결 장애 (실측) | Edge 강제 종료 후 재시작 / 측정 중 종료 | — | NOT TESTED | 자동+사용자 |
| T2-07 | 직접 측정 시간과 프로그램 측정 오차 | 스톱워치 vs Edge 전체·상태별 시간 | — | NOT TESTED | 사용자 |
