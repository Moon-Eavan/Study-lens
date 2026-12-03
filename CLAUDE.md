# StudyLens — 작업 지침

모바일/웹서비스 **기말 프로젝트** (마감 2026-12-08). YOLO로 순공부 시간을 측정하고(F1), 공부 세션 전체를 녹화·자동 게시하며(F2), 통계로 분석한다(F3).
공통평가 02 `Moon-Eavan/AI-Intrusion-Detection`(`164d2de`)을 가져와(`a7c57f3`) 확장한다. **원본 저장소는 수정하지 않는다.**

- `Edge_System/yolov5/`: YOLOv5 upstream `e128e59`(AGPL-3.0, LICENSE 유지) + 강의·이전 과제 코드 + StudyLens Edge
- `Service_System/`: Django 4.2 + DRF (project `mysite`, app `blog`). PythonAnywhere 무료 계정에 배포
- `Client_System/`: Android Java + XML (`com.example.photoviewer`, 이름 유지)
- 요구 기준: 루트 `FinalTerm 보고서` PPT 양식 v2.0 (22쪽). 학번 뒤 4자리 `3591`

## 먼저 읽을 문서

| 목적 | 문서 |
| --- | --- |
| **현재 단계·다음 작업·미해결 문제** | `docs/implementation-plan.md` |
| 요구조건(1-1~3-4, F1~F3)별 구현 위치 | `docs/requirements.md` |
| 구성·API·모델·인증·영상 저장 | `docs/architecture.md` |
| 캡처 목록과 촬영 시점 | `docs/evidence-checklist.md` |
| 기록 문서 | `development-log`, `test-results`, `troubleshooting`, `ai-usage-log`, `report-draft`, `oral-check` (모두 `docs/`) |
| 공통평가 02 자료(과거) | `docs/archive/common-evaluation-02/` — 현재 지침 아님 |
| 강의 원문 정리 | `docs/reference/ch08.md` |

## 반드시 지킬 것 (PPT 작성 규칙 포함)

1. 비밀번호·토큰·`SECRET_KEY`·키 파일은 커밋하지 않는다. 환경변수로 관리하고 `.env.example`에는 이름만 쓴다. `db.sqlite3`, `media/`, `runs/`, `*.pt`, `venv/`, 실제 녹화 영상도 커밋하지 않는다.
2. 자유 기능은 F1~F3 3개뿐이다. 공통평가 01·02와 강의 코드에 있던 기능(검색·정렬·즐겨찾기·오프라인 캐시·알림·업로드, 원격 감시 설정, 이벤트 클립)을 새 기능으로 분류하지 않는다. 이 외 기능을 임의로 추가하지 않는다.
3. YOLO 80클래스 검출·Change Detection·Image Blog·이미지 API 등 공통 요구 기능을 제거하지 않는다. 대체할 때는 이유·기존·신규·위치·검증을 `requirements.md`에 적는다.
4. 증빙은 실행 중인 화면만(로그 파일 화면·재구성 이미지 불가), 캡처마다 주소창/터미널 경로/계정/시각 중 2개 이상. 긴 실행은 시작 화면을 먼저 캡처한다. 캡처는 저장소 밖 `../Study-lens-docs/captures/`.
5. 테스트 데이터 제목에 `3591`을 넣는다. 본인 웹캠 입력으로 검증한다(`bus.jpg`만으로 검증 금지).
6. 실행하지 않은 테스트는 NOT TESTED. 예상값을 측정값으로 쓰지 않는다. Claude의 자동 검증과 사용자 직접 검증을 구분하고, 사용자가 실제로 한 수정만 "직접 수정"으로 적는다.
7. 오류가 나면 고치기 전에 화면을 캡처하고 `troubleshooting.md`에 기록한다(PPT 18쪽).
8. 커밋·push·배포는 사용자 확인 후. 이력 재작성·force push 금지. 커밋 메시지는 한국어 + 접두어(`feat:`/`fix:`/`docs:`) — 2026-12-04 사용자 요청으로 영어에서 변경. 문서도 한국어.
9. 작업 단위마다 `implementation-plan.md`, `development-log.md`(실제 diff 기준, 함수·줄 번호), 해당되는 `test-results`·`ai-usage-log`·`troubleshooting`·`evidence-checklist`·`requirements`·`architecture`·`README.md`를 갱신하고, 종료 보고에 갱신한 문서를 적는다.
10. Figma Make(React) 코드는 참고용이다. Android는 Java/XML, 웹은 Django Templates/CSS/JS로 구현하고 프레임워크·라이브러리를 늘리지 않는다. 브라우저·에뮬레이터가 웹캠을 직접 열지 않는다(카메라는 Edge만).

## 환경·코드 사실 (이전 과제에서 확인, 계속 유효)

- Python 3.9.5 (Intel Mac x86_64). venv는 `Service_System/venv`, `Edge_System/yolov5/venv` (YOLO는 `numpy<2`, `imageio`·`imageio-ffmpeg` 필요)
- 서버 주소: Edge는 `PHOTOBLOG_HOST` 환경변수, Android는 `ApiConfig.BASE_URL` 한 곳 (에뮬레이터→로컬은 `http://10.0.2.2:8000`)
- `ALLOWED_HOSTS`에 `localhost` 없음 → 브라우저는 `127.0.0.1:8000`. `USE_TZ=True`, `TIME_ZONE='UTC'` → 시간대 없는 `datetime.now()`를 보내지 않는다
- `SECRET_KEY`/`DEBUG`는 `DJANGO_SECRET_KEY`/`DJANGO_DEBUG` 환경변수 (PA는 WSGI 파일에서 지정, 키 값은 어디에도 적지 않음)
- Android `HttpURLConnection`은 PATCH 미지원 → PUT/POST 사용. 에뮬레이터 quickboot에 예전 앱이 남을 수 있어 `adb install -r`로 설치
- PythonAnywhere: 새 무료 계정 `hoyno` → `https://hoyno.pythonanywhere.com`, 코드 `/home/hoyno/Study-lens/Service_System`, venv `studylens-venv`(3.10). 512MB·웹앱 1개·WebSocket 없음(polling). 정적 서버 Range 미지원 → 영상은 Django Range 뷰로. Static files 변경 후 Reload 필수(TS-02). 갱신: PA 콘솔 `git pull` → `migrate`·`collectstatic` → Reload (사용자). 공통평가 02 계정 `hoynola`는 건드리지 않음
- 서비스 계정: 관리자 `hoyno3591`(비공개), 조회용 `demo3591`(비밀번호는 저장소 밖 `../Study-lens-docs/demo_account.txt`, 제출 때 `url.txt`에만)
- 기존 `detect.py`는 `--conf-thres` 없이 실행(서버 설정이 필터). 웹캠 실행은 iTerm2(카메라 권한 있음)에서. macOS 화면 캡처·iTerm·Chrome 조작 권한 있음(손쉬운 사용)
- iTerm에 명령을 보낼 때 URL 바로 뒤 `;`는 zsh가 `\;`로 바꾼다 → URL은 따옴표로 감싸고 명령은 줄을 나눈다

## 종료 보고 형식

완료한 작업 / 관련 요구조건·F 번호 / 새로 작성한 파일 / 수정한 파일·주요 함수 / 기존 코드와의 차이·이유 / 실행한 테스트와 실제 결과 / 발생한 오류·해결 / 갱신한 문서 / 사용자가 직접 검증할 항목 / 필요한 캡처와 절차 / 권장 커밋 메시지 / 남은 문제·다음 작업
