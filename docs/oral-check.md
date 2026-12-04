# 구두 확인 대비 (PPT 3쪽: 제출 후 본인 코드 질문 4개)

AI가 작성한 코드도 본인 코드로 보고 질문한다. 기능을 구현할 때마다 핵심 동작을 "질문 → 답 → 코드 위치" 형식으로 추가한다.

## 기존 코드 (이전 과제에서 가져옴)

| 질문 | 답 | 코드 위치 |
| --- | --- | --- |
| Change Detection은 어떻게 동작하나? | 프레임마다 클래스별 검출 여부(0/1) 리스트를 만들고, 이전 프레임에 0이던 클래스가 1이 되면 그 클래스를 제목으로 게시한다. 같은 클래스의 여러 객체는 하나로 본다 | `Edge_System/yolov5/changedetection.py` `ChangeDetection.add()` 42, `detect.py` 250·264·293 |
| 기존 시스템의 한계는? | 공부 1회가 게시물 11건으로 흩어지고 시간 정보가 없으며, 2초 노출도 게시되고, 업로드 실패 시 복구되지 않는다 (실측) | `docs/test-results.md` BEFORE-01·03 |

## StudyLens

| 질문 | 답 | 코드 위치 |
| --- | --- | --- |
| 보안키(토큰) 로그인은 어떻게 동작하나? | 클라이언트가 `POST /api-token-auth/`에 아이디·비밀번호를 보내면 DRF `obtain_auth_token`이 사용자별 토큰(40자)을 돌려준다. 이후 요청은 `Authorization: Token <key>` 헤더를 붙이고, `TokenAuthentication`이 토큰으로 사용자를 찾는다. 기본 권한이 `IsAuthenticated`라 토큰이 없거나 틀리면 401 | `Service_System/mysite/settings.py` `REST_FRAMEWORK`, `mysite/urls.py` `api-token-auth/` |
| 다른 사용자의 데이터는 어떻게 막나? | 모든 뷰가 `author=request.user`로 조회 범위를 좁힌다. 남의 글 id로 요청하면 목록에 없으니 404 | `blog/views.py` `BlogImages.get_queryset`, `ImageViewSet.get_queryset`, `post_detail` |
| 이미지 "획득" API는 `/media/` URL과 무엇이 다른가? | `/api_root/images/<id>/file/`은 토큰을 확인하고 본인 이미지만 `FileResponse`로 보낸다. `/media/` URL은 정적 파일이라 인증 없이 열린다(한계) | `blog/views.py` `ImageViewSet.file` |
| Edge는 토큰을 어떻게 얻나? 강의 코드와 다른 점은? | 강의처럼 시작할 때 `/api-token-auth/`에 계정을 보내 토큰을 받는다. 계정은 코드에 쓰지 않고 환경변수 `STUDYLENS_USERNAME`/`STUDYLENS_PASSWORD`로 받고, 헤더는 `JWT ` 대신 `Token `. 실패해도 프로그램을 멈추지 않는다 | `Edge_System/yolov5/changedetection.py` `get_token`, `auth_headers` |
| Android는 토큰을 어디에 두나? | 비밀번호는 저장하지 않고 토큰과 아이디만 앱 전용 SharedPreferences에 둔다. 401이 오면 지우고 로그인 화면으로 | `Client_System/.../AuthStore.java`, `MainActivity.onPostExecute` |

| F1 공부 상태는 어떻게 판단하나? | 프레임마다 사람(신뢰도 0.5 이상, 화면 2% 이상)과 휴대폰 후보(cell phone·remote, 0.35 이상)를 찾고, 휴대폰 박스의 절반 이상이 사람 박스(15% 넓힘) 안에 있으면 "사용 추정". 카메라 장애 → 측정 불가, 사람이 30초 이상 없음 → 자리 비움, 휴대폰 사용 추정이 10초 이상 → 휴대폰, 나머지는 공부 | `Edge_System/yolov5/studylens.py` `judge_frame`, `StudyTracker.update` |
| 순간적인 오검출은 어떻게 막나? | 기준 시간(10초·30초) 이상 이어져야 상태를 바꾸고, 1.5초 미만 끊김은 무시하며, 자리 비움에서 돌아올 때는 사람이 2초 이상 보여야 한다. 2초 휴대폰 노출은 공부로 남는다(테스트 `test_brief_phone_below_threshold_stays_study`) | 같은 파일 상수 35–37행 |
| 시간은 무엇으로 재나? 앱과 서버 값이 어떻게 같나? | Edge가 `time.monotonic()` 경과 시간으로 상태 구간을 기록하고 합계를 계산해 1초마다 서버에 보낸다. 앱과 웹은 서버 값을 그대로 보여줄 뿐 직접 세지 않는다. 구간이 0초부터 빈틈없이 이어져 전체 = 네 상태의 합 | `StudyTracker.totals`, `LiveSessionActivity.render` |
| 최장 연속 공부 시간은? | STUDYING 구간 중 가장 긴 구간의 길이 (전체 순공부 합이 아님) | `StudyTracker.totals` |
| Edge가 꺼지면? | 측정 중 Edge가 꺼졌다 켜지면 서버의 시작 시각·구간을 받아 이어서 측정하고, 꺼져 있던 시간은 측정 불가로 넣는다. Edge가 꺼진 채로 사용자가 종료하면 서버가 마지막 보고 이후를 측정 불가로 더해 마무리한다 | `StudyLensEdge._begin`, `blog/study.py` `finalize_without_edge` |
| 세션당 게시물이 하나인 이유·방법은? | 종료 보고(finish)에서만 게시하고, 세션에 게시물이 이미 연결돼 있으면 새로 만들지 않는다. 같은 종료 보고가 다시 와도 DONE 상태면 그대로 응답 | `blog/study.py` `publish_record`, `views.py` `_edge_report` |

| F2 영상 길이를 세션 시간과 어떻게 맞추나? | YOLO는 초당 약 6.8장만 처리하지만, 녹화 스레드가 `경과 시간 × 10`장이 될 때까지 최신 프레임을 반복해 쓴다. 그래서 10fps 영상의 n초 위치 = 세션 n초. 영상 화면의 `REC` 경과 시간으로 확인(20초 위치 → `REC 00:00:19`) | `Edge_System/yolov5/studyrecorder.py` `SessionRecorder._write_until` |
| Edge가 중간에 꺼지면 영상은? | 조각 MP4로 녹화해서 꺼져도 그때까지는 남는다. 다시 켜지면 다음 조각을 쓰고, 종료 때 조각 사이 공백만큼 검은 화면을 넣어 합쳐 시간 위치를 유지한다 | `studyrecorder.finalize`, `studylens._start_recording`, `_recover_orphans` |
| 업로드는 어떻게 하고 실패하면? | 1MB씩 나눠 보내고 서버는 받은 크기를 기억한다. 끊기면 서버가 알려준 위치부터 이어서 보낸다. 실패하면 Edge 폴더의 원본을 지우지 않고 15초마다 다시 시도하며, 앱의 재시도 버튼은 Edge polling으로 즉시 재시도시킨다. 완료 후에만 Edge 사본 삭제 | `studyupload.UploadQueue._upload`, `blog/video.py` `append_chunk` |
| 영상 위치 이동은 어떻게 되나? PA 정적 파일로는 왜 안 되나? | 플레이어가 `Range: bytes=a-b`로 일부만 요청하면 서버가 206으로 그 부분만 보낸다. PA 정적 서버는 Range를 무시하고 항상 전체를 보내서(T15-03) 위치 이동이 안 되므로 Django 뷰로 직접 처리한다. 이 뷰는 토큰·로그인으로 본인 영상만 준다 | `blog/video.py` `range_response`, `views.py` `video_file` |
| 감지 이벤트를 누르면? | 세션 타임라인의 휴대폰·자리 비움 구간 시작 초로 `seekTo(초×1000)` 후 재생 | `RecordDetailActivity.seekToEvent`, `record_detail.html` 스크립트 |
| 같은 세션이 두 번 게시되지 않는 이유는? | 게시는 종료 보고 때 한 번만 하고, 영상 완료(complete)는 게시물을 새로 만들지 않고 사진만 교체한다. 이미 DONE이면 그대로 응답 | `study.publish_record`, `video_complete` |

| 사람 신뢰도 기준을 왜 0.8로 했나? | 웹캠 실측에서 빈 의자의 옷이 `person 0.53`으로 잡혀 자리 비움이 판정되지 않았다(TS-04). 직접 테스트해 보니 고개를 숙여도 사람은 0.8보다 높았고 걸린 옷 같은 오검출은 높아도 약 0.7이어서, 둘 사이인 0.8로 정했다. 너무 높이면 고개를 숙였을 때 사람을 놓칠 수 있지만, 자리 비움은 30초 연속 부재여야 해서 순간적인 미검출은 영향이 적다 | `studylens.py` 28행 `PERSON_CONF` |
| 영상 위 상태 표시와 이벤트 시각이 다른 이유는? | 녹화 화면에는 그 순간의 확정 상태를 찍는다. 휴대폰은 10초 이어져야 확정되고, 확정되면 시작 시각을 처음 본 순간으로 소급한다. 그래서 휴대폰을 든 직후 화면은 STUDYING, 이벤트는 41.8초부터 | `StudyTracker._switch`, `StudyLensEdge._overlay` |

| 통계는 어디서 어떻게 계산하나? 앱과 웹 값이 같은 이유는? | 서버 `blog/stats.py`의 `build_stats` 한 함수가 DB의 종료 세션 측정값을 합산한다. 앱(`/api_root/stats/`)과 웹(`/stats/`)이 같은 함수 결과를 그대로 보여 주므로 같다. 기록을 수정·삭제하면 다음 조회 때 다시 계산되어 바로 반영된다 | `blog/stats.py` `build_stats` |
| 일평균·목표 달성률은? | 일평균 = 순공부 합 ÷ 일수(지난 기간은 전체 일수, 이번 주처럼 진행 중이면 오늘까지). 목표 달성률 = 날짜별로 순공부 ÷ 일일 목표(최대 100%)의 평균 | 같은 함수 |
| 시간대별 패턴은 어떻게 나누나? | 세션 시작 시각 + 타임라인의 공부 구간을 실제 시각으로 펼친 뒤 시(0~23) 경계에서 잘라 더한다. 23:50에 시작해 20분 공부하면 23시 10분, 0시 10분 | `blog/stats.py` `_hourly` |
| 차트 라이브러리는? | 쓰지 않았다. Android는 Canvas로 막대·도넛·선·캘린더를 직접 그리고, 웹은 CSS 막대로 그린다 | `StatsCharts.java`, `stats.html` |

| Figma 디자인을 어떻게 옮겼나? React 코드를 그대로 썼나? | Figma Make의 React 코드는 화면 구성·색만 참고하고, Android는 Java/XML(VectorDrawable 아이콘, Canvas 차트), 웹은 Django 템플릿·CSS로 새로 만들었다. 라이브러리를 추가하지 않았다. 동작 없는 버튼(비밀번호 찾기·개인정보 처리방침·영상 전체 삭제 등)과 예시 숫자는 뺐다 | `HomeActivity.java`, `templates/blog/home.html` |
| 홈·설정 화면의 값은 어디서 오나? | 홈의 오늘·이번 주 값은 통계와 같은 `stats.build_stats` 결과, Edge·웹캠 상태는 `UserSettings`(Edge가 1~2초마다 갱신), 저장 공간은 본인 업로드 완료 영상의 실제 크기 합. 앱 설정과 웹 설정은 같은 `UserSettings`에 저장되고 Edge는 다음 공부를 시작할 때 이 기준을 받는다 | `serializers.UserSettingsSerializer`, `context_processors.sidebar_storage` |
| 하단 내비게이션은 어떻게 만들었나? | 화면마다 같은 `include_bottom_nav.xml`을 넣고 `BottomNav.attach`가 현재 탭 색을 바꾸고 클릭 시 해당 Activity를 연다. 이미 열려 있으면 새로 만들지 않고 앞으로 가져온다(`FLAG_ACTIVITY_REORDER_TO_FRONT`) | `study/BottomNav.java` |
| 웹 시각이 9시간 다르게 나왔던 이유는? | 서버 `TIME_ZONE`이 UTC라 템플릿이 UTC로 표시했다(TS-06). 저장·계산은 UTC로 두고, `base.html`을 `{% timezone 'Asia/Seoul' %}`로 감싸 화면 표시만 한국 시간으로 바꿨다. 통계 날짜 계산은 원래부터 한국 시간 기준 | `templates/blog/base.html` 1행 |

| 영상에 휴대폰이 `remote`로 표시되는데 제대로 판단한 건가? | 기본 YOLOv5(COCO 80클래스)는 휴대폰 뒷면(케이스·카메라 렌즈)이 보이면 리모컨으로 자주 헷갈린다(적용 전 측정 BEFORE-01에서 확인). 그래서 `cell phone`과 `remote`를 모두 휴대폰 후보로 보고, 박스 절반 이상이 사람 박스 안(손에 듦)에 10초 이상 있어야 휴대폰 사용으로 확정한다. 시나리오 SCN-01에서 `remote 0.83`으로 표시됐지만 96.3~121.6초가 휴대폰 25초·1회로 기록됨. 한계: 진짜 리모컨을 10초 넘게 들고 있어도 휴대폰으로 판단(기본 모델로는 구분 불가, 공부 책상에서는 드문 상황으로 받아들임) | `Edge_System/yolov5/studylens.py` `judge_frame` |

| 측정 중 Edge(노트북 프로그램)가 꺼지면? | 서버에는 마지막 보고까지의 구간이 남는다. 앱은 "Edge 연결 끊김 · 측정 불가 · 연결 확인 중"을 보여 준다. Edge를 다시 켜면 서버에서 진행 중 세션과 타임라인을 받아 "N초부터 이어서 측정"하고, 끊긴 시간(마지막 보고~재시작)은 측정 불가로 넣는다. 실측(T6-05): 45초에 강제 종료, 76초에 재시작 → 측정 불가 33초, 전체 162 = 순공부 129 + 33. 영상도 조각 2개 사이를 공백 화면으로 채워 162초로 맞춘다 | `studylens.py` `StudyTracker.__init__`(resume_at), `StudyLensEdge._begin` |
| 업로드 중 인터넷이 끊기면? 실제로 해 봤나? | 업로드 시작 직후 맥 Wi-Fi를 1분 25초 끄고 확인했다(T6-06). Edge는 `업로드 실패 - 원본은 Edge에 보존, 15초 뒤 재시도`를 내고 `final.mp4`·썸네일·meta를 지우지 않는다. Wi-Fi가 돌아오자 다시 보내 `업로드 완료` 후에만 Edge 사본을 지웠다. 이번에는 서버가 받은 조각이 없어 0%부터 다시 보냈고, 중간부터 이어 받는 것은 서버 테스트(T3-02)로 확인했다 | `studyupload.UploadQueue._upload` |
| 그때 앱 화면은? | 처음에는 결과 화면이 요청 한 번 실패한 뒤 다시 확인하지 않아, 업로드가 끝나도 "영상 정리 중 0%"에 멈췄다(TS-09). 실패해도 화면이 보이는 동안 3초마다 다시 확인하도록 고쳐, 기록 상세에서 Wi-Fi 복구 후 스스로 갱신되는 것을 확인했다 | `SessionResultActivity.load`, `RecordDetailActivity.load` |
| 공통 요구조건은 배포 서버에서도 확인했나? | PythonAnywhere에서 curl로 토큰 발급(잘못된 비밀번호 400, 토큰 없음·잘못된 토큰 401), 게시 API 201, 이미지 목록·획득 API 200(JPEG)을 확인했고, 웹에서 게시물 수정·삭제, 앱 이미지 목록까지 같은 데이터로 확인했다(T6-02, T6-03) | `mysite/urls.py` `api-token-auth/`, `blog/views.py` `ImageViewSet` |
