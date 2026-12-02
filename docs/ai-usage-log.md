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
| AI가 작성·수정한 코드 | 없음 (코드 변경 없음. `.gitignore` 경로 3줄만 `PhotoBlogServer/` → `Service_System/`) |
| 검증 명령 | `python manage.py test blog` (50 OK), DB 조회로 게시물 11건·시각 집계, ffmpeg로 클립 11개·`0.mp4` 길이 측정, `git status`로 이름 변경 245건 확인, `git check-ignore`로 DB·venv·모델·runs 제외 확인 |
| 테스트 입력 | 사용자 본인 웹캠, 5분 시나리오 (`evidence-checklist.md`) |
| 실제 결과 | `test-results.md` BEFORE-01~04 |
| 검증 주체 | Claude 자동 (명령 실행·집계·캡처), 사용자 (카메라 앞 시나리오 동작) |
| 캡처 방식 | Claude가 macOS `screencapture`로 실행 중인 iTerm2·Chrome 화면을 찍고, 이미지를 열어 경로·시각 표시와 가독성 확인 |
| 사용자 직접 확인 필요 | 캡처 파일 내용 최종 확인 (`../Study-lens-docs/captures/`) — 미확인 |
| 사용자 직접 수정 | 없음 |
| 관련 커밋 | (Phase 0 커밋 후 기입) |
| 증빙 ID | B-01 ~ B-08 |
