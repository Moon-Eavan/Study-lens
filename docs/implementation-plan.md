# 구현 계획

새 세션은 이 문서의 "현재 상태"부터 읽고 이어서 진행한다. 체크박스는 실제로 실행·확인한 뒤에만 `[x]`.
마감 **2026-12-08**. 사용자 확인이 필요한 일은 확인 전까지 완료로 보지 않는다.

## 현재 상태 (2026-12-02 24시 무렵)

- **Phase 0 완료**: 적용 전 증빙(B-01~B-08), 폴더 이름 변경·문서 정리, 커밋 `14c2cdb`(사용자).
- **Phase 1 구현·자동 검증 완료 (2026-12-03 새벽)**: 토큰 로그인, 이미지 API, Edge 토큰 게시, Android 로그인·이미지 API. Django 73 OK, Edge·Android 동작 확인(T1-01~06). **커밋 대기(사용자)**, 웹캠·PA 증빙은 PA 배포 후.
- Git: `a7c57f3`(원본 가져오기) → `14c2cdb`(구조·문서 정리). origin(`Moon-Eavan/Study-lens`)에 아직 push 안 됨.
- 다음 작업: Phase 1 커밋(사용자) → Phase 1.5 PA에 StudyLens 배포(사용자 콘솔 작업)·용량/업로드/영상 탐색 점검 → Phase 2 F1.

## 사용자 결정 (2026-12-02)

- 주제 StudyLens 확정 (계획서의 "구역 점유 탐지"에서 변경), 학번 뒤 4자리 `3591`, 마감 12/8
- 저장소 공개. 조회용 데모 계정(권한 낮음, 전용 비밀번호)을 `url.txt`에만 기록
- PythonAnywhere 무료 계정을 StudyLens로 교체해도 됨
- 폴더: `Edge_System/yolov5/`, `Service_System/`, `Client_System/`
- Figma 불일치 항목(브라우저 카메라, 녹화 OFF 스위치, 1080p 옵션, 동작 없는 버튼)은 Claude 판단으로 제거
- 실시간 카메라 미리보기 구현 (Edge 프레임을 서버 경유로 Android에 1~2초 간격 표시)

## 일정

| 날짜 | Phase | 커밋 단위 (PPT 17쪽) |
| --- | --- | --- |
| 12/2 | 0 적용 전 증빙, 구조·문서 정리 | 구조·문서 정리 |
| 12/3 | 1 공통 요구조건 + 1.5 PA 사전 점검 | 공통 요구조건 |
| 12/4 | 2 F1 | F1 상태 판단·시간 측정 / F1 Android·API |
| 12/5 | 3 F2 | F2 녹화·세션 / 업로드·게시 / 조회·타임라인 |
| 12/6 | 4 F3 + 5 UI | F3 API / F3 UI / 오류 수정 |
| 12/7 | 6 PA 배포·통합 | 통합·배포 |
| 12/8 | 7 PPT·제출 | 문서 |

## Phase 0 — 분석, 적용 전 증빙, 구조·문서 정리

- [x] 저장소·문서·코드 분석, PPT 22쪽·Figma Make 소스 확인, 사용자 결정 수령
- [x] `a7c57f3` = `AI-Intrusion-Detection@164d2de` 추적 파일과 동일 확인 (보고서 .docx 제외)
- [x] 기존 Django 테스트 50개 OK (T0-01)
- [x] 적용 전 측정 BEFORE-01~04, 캡처 B-01~B-08 (`test-results.md`, `evidence-checklist.md`)
- [x] 폴더 이름 변경 (`git mv`), `.gitignore` 경로 수정
- [x] 문서 정리: 공통평가 02 문서 → `docs/archive/common-evaluation-02/`, 새 CLAUDE.md·README.md·docs 문서
- [x] 새 경로 venv 재생성 후 Django 테스트 OK (T0-02), YOLO venv import 확인 (T0-04)
- [x] Android 새 경로 빌드 성공 (T0-03, `local.properties`는 Git 제외로 새로 만듦)
- [x] 커밋 `14c2cdb` (사용자). push는 아직 (origin에 원격 브랜치 없음)

## Phase 1 — 공통 요구조건 (2-1, 2-2, 2-3, 2-4, 1-4, 3-1, 3-2)

- [x] DRF Token 인증, `/api-token-auth/`, 기본 권한, 소유자 제한 + 테스트(정상·잘못된 토큰·타인 데이터) — T1-01
- [x] 이미지 목록·획득 API + 테스트 — T1-01, T1-04
- [x] 웹 로그인 화면, Image Blog 관리(삭제 포함) — T1-01 (웹 화면 육안 확인은 증빙 때)
- [x] Edge 토큰 발급·인증 헤더 (`STUDYLENS_USERNAME`/`PASSWORD` 환경변수) — T1-02, T1-03
- [x] Android 로그인 화면, 토큰 저장, 이미지 API 호출 — T1-05
- [x] `.env.example`에 Edge 계정 변수 이름 추가
- [ ] 커밋 (사용자)
- [ ] 본인 계정 생성(사용자)·웹캠 토큰 게시(T1-07)·증빙 C-xx — PA 배포 후 클라우드 화면으로 찍는다

## Phase 1.5 — PythonAnywhere 사전 점검 (F2 위험 확인)

- [ ] PA 디스크 사용량·한도 확인 (사용자 콘솔 `du -sh ~`, Account 페이지)
- [ ] 수십 MB 업로드 요청 성공 여부·소요 시간
- [ ] PA static 서버에서 mp4 탐색(Range) 동작 — Chrome·Android
- [ ] 결과에 따라 영상 서빙 방식(정적 매핑 vs Range 지원 Django 뷰)과 보관 정책 결정

## Phase 2 — F1, Phase 3 — F2, Phase 4 — F3, Phase 5 — UI, Phase 6 — 배포, Phase 7 — PPT

세부 체크리스트는 각 Phase 시작 때 작성한다. 테스트 항목은 사용자 지시서 §13, 증빙은 `evidence-checklist.md`.

## 미해결 문제 / 확인 필요

| 항목 | 상태 |
| --- | --- |
| PA 512MB에서 전체 영상 보관 가능 시간 | Phase 1.5에서 측정 |
| 휴대폰 사용 판단 기준 (박스 위치 관계·연속 N초) | Phase 2에서 실측 후 결정. BEFORE-01에서 휴대폰이 `remote`로 자주 오인됨 → `remote`도 휴대폰 후보로 볼지 검토 |
| 사람 오검출 (걸린 패딩이 `person`, conf 0.25) | F1 AWAY 판정에 영향. 신뢰도·박스 크기 기준 검토 |
| 기존 Android 기능(검색·즐겨찾기·캐시·알림) 유지 범위 | Phase 5 |
| PPT 파일·데모 영상 용량 (GitHub 100MB 한도) | Phase 7 |
