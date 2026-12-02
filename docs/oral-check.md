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

구현 예정: F2 영상 길이 맞춤·중복 게시 방지·Range 재생, F3 통계 계산 기준
