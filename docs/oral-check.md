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

구현 예정: F1 상태 판단·시간 누적, F2 영상 길이 맞춤·중복 게시 방지, F3 통계 계산 기준
