# 구현 계획

새 세션은 이 문서의 "현재 상태"부터 읽고 이어서 진행한다. 체크박스는 실제로 실행·확인한 뒤에만 `[x]`.
마감 **2026-12-08**. 사용자 확인이 필요한 일은 확인 전까지 완료로 보지 않는다.

## 현재 상태 (2026-12-02 24시 무렵)

- **Phase 0 완료**: 적용 전 증빙(B-01~B-08), 폴더 이름 변경·문서 정리, 커밋 `14c2cdb`(사용자).
- **Phase 1 구현·자동 검증 완료 (2026-12-03 새벽)**: 토큰 로그인, 이미지 API, Edge 토큰 게시, Android 로그인·이미지 API. Django 73 OK, Edge·Android 동작 확인(T1-01~06). 커밋 `303bbeb`·push 완료. 웹캠·PA 증빙은 PA 배포 후.
- Git: `a7c57f3`(원본 가져오기) → `14c2cdb`(구조·문서 정리). origin(`git@github.com:Moon-Eavan/Study-lens.git`, SSH)에 push 완료 (`303bbeb`까지).
- **Phase 1.5 완료**: `https://hoyno.pythonanywhere.com` 배포·점검 (T15-01~05).
- **Phase 2 F1 구현·자동 검증 완료 (2026-12-03 새벽)**: Edge 상태 판단(`studylens.py`), 세션 API, Android 시작·측정·결과 화면. 테스트 서버 93 OK, Edge 단위 17 OK, 연동·앱 흐름 확인(T2-01~04).
- **F1 웹캠 실측 완료 (AFTER-01)**.
- **Phase 3 F2 구현·자동 검증 완료 (2026-12-03 02시)**: 서버 111 OK, Edge 20 OK, 녹화→업로드→재생 연동·업로드 실패 재시도·Android 기록 화면 확인(T3-01~05).
- 다음 작업: F2 커밋·push → PA 반영 → 웹캠 실측(T3-06~08, F1-02 함께) → Phase 4 F3.

## 사용자 결정 (2026-12-02)

- 주제 StudyLens 확정 (계획서의 "구역 점유 탐지"에서 변경), 학번 뒤 4자리 `3591`, 마감 12/8
- 저장소 공개. 조회용 데모 계정(권한 낮음, 전용 비밀번호)을 `url.txt`에만 기록
- PythonAnywhere: 처음엔 기존 계정 교체로 정했으나, 새 무료 계정(`hoyno`)을 만들어 배포하기로 변경 (2026-12-03, 공통평가 02 서비스 유지·512MB 전체 사용)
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
- [x] 커밋 `303bbeb`·push (사용자). HTTPS push가 HTTP 400으로 실패해 SSH로 변경 (TS-01)
- [ ] 본인 계정 생성(사용자)·웹캠 토큰 게시(T1-07)·증빙 C-xx — PA 배포 후 클라우드 화면으로 찍는다

## Phase 1.5 — PythonAnywhere 배포·사전 점검 ✅ (2026-12-03)

- [x] 새 무료 계정 `hoyno`에 StudyLens 배포 (사용자 결정: 공통평가 02 계정 `hoynola`는 유지). 관리자 계정 `hoyno3591`, 데모 계정 `demo3591`(사용자 생성)
- [x] 디스크 한도 512MB (Beginner) 확인 (사용자)
- [x] 58MB 업로드 성공, 속도 편차 큼 (T15-02)
- [x] 정적 서버 Range 미지원 확인 (T15-03) → 영상은 Range 지원 Django 뷰로 제공하기로 결정
- [x] `/media/` 404 → Reload로 해결 (TS-02)
- [x] 테스트 업로드 삭제 (T15-05)

## Phase 2 — F1 순공부 시간 측정

- [x] Edge 상태 판단·시간 누적 (`studylens.py`) + 단위 테스트 17개 (T2-01)
- [x] 세션·설정 모델·API + 테스트 (T2-02)
- [x] Edge↔서버 연동 (T2-03), Android 시작·측정·결과 화면 (T2-04)
- [x] 커밋 `b028ccd`(Edge·Service), `bac5930`(Client), push (사용자)
- [x] PA 반영 (사용자) — 새 세션 API 401 응답으로 확인
- [x] 웹캠 적용 후 5분 시나리오 AFTER-01 (T2-05): 순공부 196·휴대폰 58(1회)·자리 비움 53(1회)·합계 306 일치, 2초 노출 미판정. 패딩 오검출은 사용자가 치워 회피(TS-03)
- [ ] 연결 장애 실측 (T2-06), 측정 중 상태별 앱 화면 (F1-02) — F2 웹캠 테스트 때 함께

## Phase 3 — F2 세션 전체 영상

- [x] Edge 녹화(실제 시간 기준)·합치기·썸네일 (`studyrecorder.py`) + 테스트 3개 (T3-01)
- [x] 업로드 대기열 (조각·이어받기·보존·재시도, `studyupload.py`) (T3-03, T3-04)
- [x] 서버 조각 업로드·Range 재생·보관 정책·목록 필터·수정·삭제 + 테스트 (T3-02)
- [x] Android 기록 목록·상세(영상·배속·이벤트 이동)·결과 화면 업로드 카드 (T3-05), 웹 기록 목록·상세
- [ ] 커밋 (사용자)
- [ ] PA 반영 (사용자: `git pull` → `migrate` → Reload)
- [ ] 웹캠 + PA 실측: 전체 녹화·업로드·재생·이벤트 위치 (T3-06~08), 측정 중 상태별 앱 화면 (F1-02), 연결 장애 (T2-06)

## Phase 4 — F3, Phase 5 — UI, Phase 6 — 배포, Phase 7 — PPT

세부 체크리스트는 각 Phase 시작 때 작성한다. 테스트 항목은 사용자 지시서 §13, 증빙은 `evidence-checklist.md`.

## 미해결 문제 / 확인 필요

| 항목 | 상태 |
| --- | --- |
| PA 512MB에서 전체 영상 보관 가능 시간 | 400kbps 기준 약 3MB/분 → 이론상 약 2.5시간 분량. 보관 상한·정리 정책을 F2에서 구현 |
| 휴대폰 사용 판단 기준 (박스 위치 관계·연속 N초) | Phase 2에서 실측 후 결정. BEFORE-01에서 휴대폰이 `remote`로 자주 오인됨 → `remote`도 휴대폰 후보로 볼지 검토 |
| 사람 오검출 (걸린 패딩이 `person`, conf 0.25) | F1 AWAY 판정에 영향. 신뢰도·박스 크기 기준 검토 |
| 기존 Android 기능(검색·즐겨찾기·캐시·알림) 유지 범위 | Phase 5 |
| PPT 파일·데모 영상 용량 (GitHub 100MB 한도) | Phase 7 |
