# 요구조건 (FinalTerm 보고서 v2.0 기준)

PPT 4쪽(요구조건)·8쪽(조건대비표)·12쪽(자유 기능 총괄표)의 원본 자료. 줄 번호는 **기재 시점 기준**이며, 최종 보고서 작성 전에 최신 코드로 다시 확인한다.
상태: `구현됨`(코드 있음, 검증 ID 있음) / `일부` / `미구현` / `계획`. 판정 칸은 채점자 몫이라 다루지 않는다.

## 1. 공통 요구조건

현재 = 2026-12-02 Phase 0 분석 결과 (`a7c57f3` 코드를 새 폴더 경로로 표기).

| 번호 | 원문 | 현재 상태 | 대체 | 기존 재사용 | 구현 위치 (파일 · 함수/클래스 · 줄) | 해야 할 일 | 테스트 | 증빙 | 커밋 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1-1 | YoloV5 pretrained model 사용 (대체 가능) | 구현됨 | X | O (upstream) | `Edge_System/yolov5/detect.py` · `run()` · 174 `DetectMultiBackend(weights=yolov5s.pt)` | 유지 | BEFORE-01 | B-01 | `a7c57f3` |
| 1-2 | MS COCO 80가지 객체 검출 (대체 가능) | 구현됨 | X | O (upstream) | `detect.py` · `names = model.names`(80개), `monitorconfig.py` · `MonitorConfig.__init__` 14 (`available_classes`) | 유지. F1은 person·cell phone 중심으로 판단하되 80클래스 검출은 그대로 | 계획 | 계획 | |
| 1-3 | 한 종류의 객체를 동일 객체로 보는 Change Detection (대체 가능) | 구현됨 (클래스 단위 0→1) | 계획: 확장 | O (강의 코드) | `Edge_System/yolov5/changedetection.py` · `ChangeDetection.add()` 42, `detect.py` 250·264·293 | F1 상태 변화 감지(STUDYING/PHONE/AWAY/UNAVAILABLE 전이)로 확장. 기존 0→1 로직을 지울지 유지할지 Phase 2에서 결정하고 이유 기록 | 계획 | 계획 | |
| 1-4 | 게시를 위한 HTTP REST API 사용 | 일부 (토큰 없음) | X | O | `changedetection.py` · `upload()` 91, `requests.post` 110 | 토큰 인증 헤더 추가, 세션 결과 업로드 | BEFORE-02 | B-07 | |
| 1-5 | 자유 기능 | — | — | — | — | F1, F2 | | | |
| 2-1 | 사용자 보안 기능 (보안키를 이용한 로그인) | **미구현** (인증 설정·`/api-token-auth/` 없음, 익명 POST 201·DELETE 204 확인) | — | X | — | DRF Token 인증, 토큰 발급 API, 웹 로그인, 권한(본인 데이터만) | BEFORE-02 | B-07 | |
| 2-2 | Image Blog 및 관리 기능 | 일부 (웹 목록·상세·작성·수정 있음, 삭제 없음, API 권한 없음) | X | O (공통평가 01) | `Service_System/blog/views.py` · `post_list` 68, `post_detail` 73, `post_new` 79, `post_edit` 94 | 로그인 사용자 기준 관리, 삭제, 공부 기록 게시물로 확장 | T0-01 | 계획 | |
| 2-3 | 게시를 위한 HTTP REST API 제공 | 일부 (인증 없음) | X | O | `blog/views.py` · `BlogImages(ModelViewSet)` 15, `blog/urls.py` router `Post` | 인증 적용 | T0-01 | B-03 | |
| 2-4 | Image 목록, 획득을 위한 HTTP REST API 제공 (신규) | 미구현 (일반 GET만, 응답에 `id` 없음) | — | X | — | 이미지 목록 API·이미지 획득 API 신규 (썸네일 포함, 인증) | 계획 | 계획 | |
| 2-5 | 자유 기능 | — | — | — | — | F1, F2, F3 | | | |
| 3-1 | Image list view 기능 | 구현됨 (RecyclerView) | X | O (공통평가 01) | `Client_System/.../MainActivity.java`, `ImageAdapter.java` · `onBindViewHolder` 45 | 새 UI(공부 기록 목록)로 이식 | 계획 | 계획 | |
| 3-2 | Image 목록, 획득을 위한 HTTP REST API 사용 (신규) | 미구현 (`/api_root/Post/` 토큰 없이 호출, `MainActivity` `FetchPostsTask` 426) | — | 일부 | — | 2-4 API를 토큰으로 호출 | 계획 | 계획 | |
| 3-3 | 공통+추가 기능 사용자 시나리오 및 UI (신규) | 미구현 | — | X | — | Figma 기반 로그인·홈·측정·기록·통계·설정 | 계획 | 계획 | |
| 3-4 | 자유 기능 | — | — | — | — | F1, F2, F3 | | | |

### 확인되지 않은 사항

- 1-2 "80가지 객체 검출" 증빙 방법: 웹캠 실행 화면 + 모델 `names` 80개 출력 화면 (Phase 1에서 확정)
- 2-1 "보안키를 이용한 로그인"의 해석: 강의 코드의 토큰(`/api-token-auth/`) 방식으로 구현 예정
- 2-4·3-2 "획득"의 범위: 목록 + 단건 조회 + 이미지 파일 응답으로 구현 예정

## 2. 자유 기능 (최대 3개)

| 번호 | 기능 이름 | 해결하는 문제 (한 줄) | 관련 시스템 | 적용 전 측정 (실측) |
| --- | --- | --- | --- | --- |
| F1 | YOLO 기반 순공부 시간 측정 | 일반 타이머는 휴대폰 사용·자리 비움까지 공부 시간으로 센다 | Edge / Service / Client | 5분 시나리오(정답 순공부 180초)에서 기존 시스템은 시간을 계산하지 못하고 게시물 11건만 생성, 2초 휴대폰 노출도 즉시 게시 (BEFORE-01) |
| F2 | 공부 세션 기반 전체 영상 자동 기록 | 기존 변화 기반 게시로는 공부 1회를 하나의 영상·기록으로 관리할 수 없다 | Edge / Service / Client | 300초 중 클립 64.8초(21.6%)만 남음, 서버 중단 시 5건 모두 유실·재전송 없음, 기존 자체 저장 영상은 305초 실행이 68.8초로 기록됨 (BEFORE-01·03·04) |
| F3 | 공부 패턴 분석 및 통계 시각화 | 개별 기록만으로는 누적 시간과 습관을 파악할 수 없다 | Service / Client | 게시물에 시간·상태 필드가 없어 통계 불가 (BEFORE-01, B-03) |

세부 기능 목록과 상태 정의는 사용자 지시서 §7을 따르며, 구현 결과는 `development-log.md`·`test-results.md`에 기록한다.

## 3. 자유 기능으로 세지 않는 기존 기능

| 출처 | 기능 | 현재 처리 |
| --- | --- | --- |
| 공통평가 01 (Android) | 검색, 정렬, 즐겨찾기, 오프라인 캐시(Room), 15분 주기 새 게시물 알림(WorkManager), 직접 업로드 | 유지 여부는 Phase 5 UI 이식 때 결정. 새 기능으로 기재하지 않음 |
| 공통평가 02 ID 10 기능 A | 원격 감시 설정(`MonitorConfig`, 대상 클래스·신뢰도·재등록 대기, Edge heartbeat·온라인 표시) | Edge 연결 상태 확인 기반으로 재사용. F1의 일부로 새로 만든 부분만 F1에 기재 |
| 공통평가 02 ID 10 기능 B | 이벤트 클립 녹화 + 보관 정책(감지 전후 약 6초 mp4, 용량 FIFO) | F2와 구분: B는 이벤트 조각 클립, F2는 세션 전체 영상 1개 + 세션 기록 1건. 인코딩·파일 정리 코드 재사용 부분을 명시 |
| 강의 Ch08 | `ChangeDetection` 0→1 게시, `detect.py` 훅 5곳 | 1-3·1-4 공통 기능 |
| upstream YOLOv5 | `runs/detect/expN/0.mp4` 실행 영상 저장 | F2와 구분: 로컬 전용·시간 불일치(BEFORE-04) |
