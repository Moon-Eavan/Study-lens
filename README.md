# StudyLens

YOLOv5 객체 탐지로 **순공부 시간**을 측정하고, 공부 시작부터 종료까지 **전체 영상**을 녹화해 공부 기록으로 자동 게시하며, 누적 기록을 **통계**로 보여주는 Edge–Service–Client 서비스입니다.
모바일/웹서비스 기말 프로젝트입니다. 공통평가 02 [AI-Intrusion-Detection](https://github.com/Moon-Eavan/AI-Intrusion-Detection)을 기반으로 확장합니다.

> **진행 상태 (2026-12-03):** 공통 요구조건, F1(순공부 시간 측정, 웹캠 실측 완료), F2(세션 전체 영상 녹화·업로드·재생, 자동 검증 완료) 구현, F2 웹캠 실측 완료, F3(통계) 구현. 다음은 Figma UI 정리와 최종 배포. 상세: [`docs/implementation-plan.md`](docs/implementation-plan.md)

- 서비스 URL: `https://hoyno.pythonanywhere.com` (StudyLens, 2026-12-03 배포)
- 소스코드: `https://github.com/Moon-Eavan/Study-lens`

## 폴더 구조

```text
Study-lens/
├── Edge_System/yolov5/   # Edge: YOLOv5(upstream e128e59, AGPL-3.0) + changedetection.py 등
├── Service_System/       # Service: Django 4.2 + DRF (mysite / blog)
├── Client_System/        # Client: Android Java (com.example.photoviewer)
├── docs/                 # 요구조건·아키텍처·계획·기록 문서 (과거 자료는 docs/archive/)
├── tools/                # 공통평가 01 Raw Socket 도구
├── FinalTerm 보고서.pptx # 최종 보고서 (제출 시)
└── url.txt               # 서비스 URL, Git 주소, 조회용 계정 (제출 시)
```

## 필요한 환경변수 (값은 저장소에 두지 않음)

| 이름 | 사용처 | 설명 |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Service | Django 비밀키. `DJANGO_DEBUG=False`일 때 필수 |
| `DJANGO_DEBUG` | Service | `True`(기본, 로컬) / `False`(배포) |
| `CLIP_STORAGE_LIMIT_MB` | Service | 이전 과제 이벤트 클립 보관 상한(MB, 기본 200) |
| `VIDEO_STORAGE_LIMIT_MB` | Service | 세션 영상 보관 상한(MB, 기본 300). 넘으면 오래된 영상 파일부터 삭제 |
| `PHOTOBLOG_HOST` | Edge | 서버 주소 (로컬 `http://127.0.0.1:8000`, 클라우드 `https://hoyno.pythonanywhere.com`) |
| `STUDYLENS_USERNAME`, `STUDYLENS_PASSWORD` | Edge | 서비스 계정. 시작 시 `/api-token-auth/`로 토큰을 받아 게시에 사용 |

목록은 [`.env.example`](.env.example).

## 실행 방법

### Service (Django)

```bash
cd Service_System
python3.9 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver          # http://127.0.0.1:8000/ (localhost는 ALLOWED_HOSTS에 없음)
python manage.py test blog          # 테스트
```

### Edge (YOLOv5)

```bash
cd Edge_System/yolov5
python3.9 -m venv venv && source venv/bin/activate
pip install -r requirements.txt -c <(echo "numpy<2")
pip install imageio imageio-ffmpeg -c <(echo "numpy<2")
export STUDYLENS_USERNAME=<서비스 아이디>
read -s STUDYLENS_PASSWORD && export STUDYLENS_PASSWORD   # 화면에 표시되지 않게 입력
PHOTOBLOG_HOST=http://127.0.0.1:8000 python detect.py --source 0
```

macOS에서 `Failed to open 0`이면 시스템 설정 → 개인정보 보호 및 보안 → 카메라에서 터미널 앱을 허용합니다. `yolov5s.pt`는 첫 실행 때 자동으로 내려받습니다(Git 제외).

### Client (Android)

1. Android Studio에서 `Client_System/`을 엽니다.
2. 서버 주소는 `app/src/main/java/com/example/photoviewer/ApiConfig.java`의 `BASE_URL` 한 곳에서 바꿉니다 (에뮬레이터 → 로컬 서버: `http://10.0.2.2:8000`).
3. 명령줄 빌드: `./gradlew assembleDebug`

## 출처와 라이선스

- `Edge_System/yolov5/`: [ultralytics/yolov5](https://github.com/ultralytics/yolov5) `e128e595` — AGPL-3.0 (`Edge_System/yolov5/LICENSE`). 강의 Ch08 코드와 추가 코드는 파일 안 주석으로 구분합니다.
- Django·Android 기반 코드: 공통평가 01 [Mobile-Webservice](https://github.com/Moon-Eavan/Mobile-Webservice), 공통평가 02 [AI-Intrusion-Detection](https://github.com/Moon-Eavan/AI-Intrusion-Detection) `164d2de` (가져온 커밋 `a7c57f3`).

## 보안

비밀번호·토큰·`SECRET_KEY`·키 파일은 저장소에 올리지 않습니다. Git 제외: `venv/`, `.env`, `db.sqlite3`, `media/`, `runs/`, `*.pt`, Android `build/`·`local.properties`.

## 주요 API (요약)

| Method | 경로 | 설명 |
| --- | --- | --- |
| POST | `/api-token-auth/` | 아이디·비밀번호 → 토큰 |
| GET/POST | `/api_root/Post/` | 게시물 목록·등록 (토큰, 본인 것만) |
| GET | `/api_root/images/`, `/api_root/images/<id>/`, `/api_root/images/<id>/file/` | 이미지 목록·단건·파일 (토큰, 본인 것만) |
| POST/GET | `/api_root/sessions/…` | 공부 세션 시작·실시간 상태·종료·영상 업로드·영상 재생(Range) |
| GET | `/api_root/stats/?period=day\|week\|month&date=` | 공부 통계 (웹 `/stats/`와 같은 계산) |
| GET/PUT | `/api_root/settings/` | 일일 목표·감지 기준·알림, Edge 연결·저장 공간 (앱·웹 설정 공유) |

웹 화면: `/`(홈), `/records/`(공부 기록), `/stats/`(통계), `/settings/`(설정), `/posts/`(이미지 블로그), `/accounts/login/`

전체 목록: [`docs/architecture.md`](docs/architecture.md)
