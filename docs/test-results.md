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
| T1-01 | 2-1·2-2·2-3·2-4 | Django 자동 테스트 | `cd Service_System && venv/bin/python manage.py test blog` | `Ran 73 tests ... OK` (2026-12-03). 토큰 발급(정상 200·같은 토큰·잘못된 비밀번호 400), 익명·잘못된 토큰 401, 남의 글 목록 제외·상세/삭제 404, 본인 삭제 204, 이미지 API 목록(본인·이미지 있는 것만·최신순)·검색·단건·파일 바이트(image/png)·읽기 전용(405), 웹 로그인 필요·본인 글만·남의 글 수정/삭제 404·삭제는 POST만 | PASS | 자동 | |
| T1-02 | 1-4·2-1 | Edge 토큰 발급·게시 | 임시 서버 복사본(포트 8765, 실제 DB 미사용) + 테스트 계정 `edge3591`, 샘플 이미지로 만든 10초 영상 `detect.py --source test10s.mp4` | 정상 비밀번호: `토큰 발급 성공`, heartbeat 연결, 게시 2건 `<Response [201]>` | PASS | 자동 | |
| T1-03 | 2-1 (예외) | Edge 잘못된 계정 | 같은 조건, `STUDYLENS_PASSWORD=wrong` / 환경변수 없음 | 토큰 발급 400 → heartbeat 401, 게시 `<Response [401]>`, 검출은 계속 / 환경변수 없음 안내 출력 후 401 | PASS | 자동 | |
| T1-04 | 2-4 (예외) | 이미지 API 사용자 분리 | 위 서버에서 curl: `edge3591` 토큰으로 목록·파일, `other3591` 토큰, 토큰 없음 | `edge3591` 목록 2건·파일 200 image/jpeg 48,462B / `other3591` 목록 `[]`·같은 파일 404 / 토큰 없음 401 | PASS | 자동 | |
| T1-05 | 3-1·3-2·2-1 | Android 로그인·이미지 API | 에뮬레이터(Medium Phone API 36), 앱을 8765 서버로 빌드 | 빈 칸 → "아이디와 비밀번호를 입력해 주세요", 잘못된 비밀번호 → 서버 400·"아이디 또는 비밀번호를 다시 확인" 표시, 정상 → 목록 화면, 동기화 → `GET /api_root/images/`·`/images/2/file/`·`/images/1/file/` 200, 사진 2장 표시, 상세 사진도 `/file/` 200, 로그아웃 → 재실행 시 로그인 화면 | PASS | 자동 | |
| T1-06 | 공통 | 빌드 | `./gradlew assembleDebug` | 성공 (deprecated API 경고만) | PASS | 자동 | |
| T1-07 | 1-4 | 본인 웹캠으로 토큰 게시 (증빙용) | 사용자 계정 + `detect.py --source 0` | — | NOT TESTED | 사용자 | |
| T1-08 | 2-1~2-4, 3-1~3-2 | PythonAnywhere에서 동일 동작 | 배포 후 | — | NOT TESTED | 사용자+자동 | |

T1-02~T1-05의 입력은 자동 검증용 샘플 이미지(`bus.jpg`, `zidane.jpg`)다. PPT 증빙은 본인 웹캠 입력으로 따로 찍는다(T1-07).
