# 문제 해결 기록 (PPT 18쪽)

실제로 발생한 오류만 기록한다. 고치기 전에 화면을 캡처한다(수정 전 캡처 ID). 해결 여부는 같은 조건으로 다시 확인한 뒤에만 "해결".
PPT에는 이 중 직접 겪은 오류 1건 이상을 골라 증상·원인·해결·확인 4칸으로 옮긴다.

| ID | 날짜 | 관련 기능 | 증상 | 원인·확인 방법 | 해결 (파일·함수·줄) | 확인 | 수정 전/후 캡처 | 커밋 | 상태 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TS-01 | 2026-12-03 | 저장소 제출 (Git push) | `git push -u origin main` 결과 `error: RPC failed; HTTP 400 curl 22 The requested URL returned error: 400`, `send-pack: unexpected disconnect while reading sideband packet`, `fatal: the remote end hung up unexpectedly` 뒤에 `Everything up-to-date`가 출력되어 성공한 것처럼 보였으나, GitHub API 조회 결과 `Git Repository is empty`(push 안 됨) | 원격 주소가 HTTPS(`https://github.com/Moon-Eavan/Study-lens.git`)였고 HTTPS push가 HTTP 400으로 끊김. 이전 과제 저장소는 SSH 주소로 push가 성공했던 것을 `git remote -v`로 비교해 확인. GitHub API(`/repos/.../commits`)로 원격이 비어 있음을 확인 | 코드 변경 없음. `git remote set-url origin git@github.com:Moon-Eavan/Study-lens.git`(SSH) 후 `git push -u origin main` (사용자 실행) | GitHub API 응답에 `303bbeb`, `14c2cdb`, `a7c57f3` 3개 커밋, `git status`에 `main...origin/main` 동기화 | 수정 전: 사용자가 터미널 출력 텍스트를 전달(화면 캡처 없음) / 수정 후: 없음 | — | 해결 |
| TS-02 | 2026-12-03 | PythonAnywhere 배포 (영상·이미지 파일 제공) | 새 PA 계정에 배포 후 업로드한 영상 `https://hoyno.pythonanywhere.com/media/blog_clip/2026/12/02/test_20min.mp4`가 `404 Not Found`(Django 기본 404 페이지). 같은 시점 `/static/blog/css/style.css`는 200 | Bash 콘솔 `ls -la ~/Study-lens/Service_System/media/blog_clip/2026/12/02/`로 파일 존재(58,368,519B) 확인, Web 탭 Static files 표에서 `/media/` → `/home/hoyno/Study-lens/Service_System/media` 매핑도 올바름 확인. 404 응답이 Django 404 화면 → 요청이 정적 파일 서버가 아닌 Django까지 전달됨 → `/media/` 매핑이 아직 적용되지 않은 상태로 판단 (PA는 Static files 변경 후 Reload해야 반영) | 코드 변경 없음. PA Web 탭 Reload (사용자) | 같은 URL `200 video/mp4 58,368,519B`, 브라우저에서 20:00 영상 재생 화면 | 수정 전 `TS-02_1_PA_media404_수정전.png`, 설정 `TS-02_2_PA_StaticFiles_설정.png` / 수정 후 `TS-02_3_PA_media재생_수정후.png` | — | 해결 |

| TS-03 | 2026-12-03 | F1 자리 비움 판단 | 측정 준비 중 웹캠 화면에서 벽에 걸린 패딩이 `person 0.57`로 검출(적용 전 측정 로그의 `2 persons`도 같은 원인). 사람 판단 기준 0.5를 넘어, 사용자가 자리를 비워도 "사람 있음"으로 판단될 상황 | Edge 시작 직후 OpenCV 화면 확인(`TS-03_1` 캡처). 적용 전 로그(B-01)에서 사용자 1명인데 `2 persons`가 반복된 것과 일치 | 코드 변경 없음. 사용자가 패딩을 치움(환경 조치). 코드 대응(사람 신뢰도 기준 상향, 움직이지 않는 사람 박스 무시)은 미적용 — F1 한계로 기록 | 패딩 제거 후 로그가 `1 person`, AFTER-01에서 자리 비움 53초 정상 판단 | 수정 전 `TS-03_1_외투_person0.57_오검출.png` / 수정 후 `F1-01_2_Edge로그_앱결과.png` | — | 환경 조치로 회피 (코드 미해결) |

## 프로젝트 코드 오류가 아닌 작업 중 문제 (참고, PPT 대상 아님)

| 날짜 | 내용 | 조치 |
| --- | --- | --- |
| 2026-12-02 | B-01 측정 후 iTerm 스크롤백 한도로 터미널 시작 부분(`echo 3591`, 시작 `date`)이 사라짐 | 긴 실행은 시작 직후 시작 화면을 먼저 캡처하도록 `evidence-checklist.md`에 규칙 추가 |
| 2026-12-02 | iTerm에 보낸 한 줄 명령에서 URL 뒤 `;`가 zsh에 의해 `\;`로 바뀌어 `curl`이 뒤 명령을 인자로 받음(`curl: option --source: is unknown`) | URL을 따옴표로 감싸고 명령을 줄 단위로 나눠 재실행 (B-06_2 화면 윗부분에 남아 있음) |
