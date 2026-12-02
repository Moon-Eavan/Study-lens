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
| 커밋 | (사용자 확인 후) |
