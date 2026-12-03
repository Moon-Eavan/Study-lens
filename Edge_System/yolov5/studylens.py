# 추가(Phase 2, F1): StudyLens Edge — 공부 상태 판단, 순공부 시간 측정, 서버 보고 (강의자료에 없는 새 파일)
#
# 구성
#   judge_frame()   : 한 프레임의 YOLO 검출 결과 → (사람 있음, 휴대폰 사용 추정)
#   StudyTracker    : 상태 판단·시간 누적 (카메라·서버 없이 단위 테스트 가능한 순수 로직)
#   StudyLensEdge   : detect.py 검출 루프와 서버(Django) 사이의 연결 (세션 polling, 실시간 보고, 종료 보고)
#
# 시간은 프레임 수나 Android 타이머가 아니라 Edge의 실제 경과 시간(time.monotonic)으로 계산한다.
import json
import os
import threading
import time
from datetime import datetime

import cv2
import requests

from studyrecorder import SessionRecorder, extract_thumbnail, finalize  # 추가(Phase 3, F2)
from studyupload import UploadQueue, load_meta, save_meta, session_dir  # 추가(Phase 3, F2)

STUDYING = 'STUDYING'
PHONE = 'PHONE'
AWAY = 'AWAY'
UNAVAILABLE = 'UNAVAILABLE'
STATES = (STUDYING, PHONE, AWAY, UNAVAILABLE)

# --- 프레임 판단 기준 (선택 이유는 docs/development-log.md F1) ---
PERSON_CONF = 0.8          # 사람: 빈 의자의 옷 등이 사람으로 잡히는 오검출을 막기 위해 0.8 이상만 (사용자 실측: 고개 숙여도 사람 0.8 초과, 걸린 옷 오검출 최대 약 0.7 → 0.5에서 변경, TS-04)
PERSON_MIN_AREA = 0.02     # 화면의 2% 미만인 작은 사람 박스는 무시 (멀리 지나가는 사람·오검출)
PHONE_CONF = 0.35          # 휴대폰: 손에 가려 신뢰도가 낮게 나오는 경우가 많아 사람보다 낮게
# 적용 전 측정(BEFORE-01)에서 휴대폰이 remote로 자주 검출되어 remote도 휴대폰 후보로 본다 (환경변수로 변경 가능)
PHONE_CLASSES = tuple(c.strip() for c in os.environ.get('STUDYLENS_PHONE_CLASSES', 'cell phone,remote').split(','))
PERSON_EXPAND = 0.15       # 사람 박스를 상하좌우 15% 넓혀 손에 든 휴대폰까지 포함
PHONE_IN_PERSON = 0.5      # 휴대폰 박스 면적의 50% 이상이 (넓힌) 사람 박스 안에 있어야 "사용 중"으로 추정
BLACK_FRAME_MEAN = 8       # 카메라 장애 시 YOLOv5 LoadStreams는 검은 프레임을 넣는다 → 평균 밝기로 판단

# --- 시간 판단 기준 ---
GAP_TOLERANCE_SEC = 1.5    # 이 시간보다 짧은 순간 미검출은 계속 보이는 것으로 본다 (깜빡임 무시)
RETURN_SEC = 2.0           # 자리 비움에서 사람이 이 시간 이상 연속으로 보여야 복귀 확정
FRAME_STALL_SEC = 3.0      # 검출 루프가 이 시간 동안 프레임을 못 받으면 측정 불가


def _area(box):
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def _intersection(a, b):
    return _area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def _expand(box, ratio, width, height):
    dx, dy = (box[2] - box[0]) * ratio, (box[3] - box[1]) * ratio
    return (max(0, box[0] - dx), max(0, box[1] - dy), min(width, box[2] + dx), min(height, box[3] + dy))


def judge_frame(detections, width, height):
    """detections: [(클래스명, 신뢰도, (x1, y1, x2, y2)), ...] → (person, phone_use)

    휴대폰이 화면에 보이는 것만으로 사용을 확정할 수 없으므로, 사람 박스(넓힌 영역) 안에
    휴대폰 박스가 절반 이상 들어온 경우만 "사용 추정" 후보로 본다. (책상 구석에 놓인 휴대폰은 제외)
    """
    frame_area = float(width * height)
    persons = [box for name, conf, box in detections
               if name == 'person' and conf >= PERSON_CONF and _area(box) >= PERSON_MIN_AREA * frame_area]
    phones = [box for name, conf, box in detections if name in PHONE_CLASSES and conf >= PHONE_CONF]
    phone_use = False
    for phone in phones:
        phone_area = _area(phone)
        if phone_area <= 0:
            continue
        for person in persons:
            if _intersection(phone, _expand(person, PERSON_EXPAND, width, height)) / phone_area >= PHONE_IN_PERSON:
                phone_use = True
                break
    return bool(persons), phone_use


class StudyTracker:
    """공부 상태 판단과 상태별 시간 누적.

    - 모든 시각은 세션 시작 기준 경과 초(elapsed)다. 구간 [상태, 시작, 끝]이 0초부터 빈틈없이 이어지므로
      전체 = 순공부 + 휴대폰 + 자리 비움 + 측정 불가 가 항상 성립한다 (상태 시간이 겹치지 않음).
    - 판단 조건이 연속으로 유지되면 상태를 확정하고, 시작 시각은 조건이 처음 시작된 때로 되돌려 기록한다.
      예) 휴대폰 사용이 10초 이어져 PHONE이 확정되면 처음 보인 시각부터 PHONE. 순간 오검출(10초 미만)은 공부로 남는다.
    """

    def __init__(self, phone_threshold_sec=10, away_threshold_sec=30, timeline=None, resume_at=0.0):
        self.phone_threshold = float(phone_threshold_sec)
        self.away_threshold = float(away_threshold_sec)
        self.segments = [list(seg) for seg in (timeline or [])]
        last_end = self.segments[-1][2] if self.segments else 0.0
        if resume_at > last_end + 0.01:
            # Edge가 꺼져 있던 시간(마지막 보고 ~ 재시작)은 측정할 수 없었으므로 측정 불가
            self.segments.append([UNAVAILABLE, last_end, resume_at])
            last_end = resume_at
        self.segments.append([STUDYING, last_end, last_end])
        self.elapsed = last_end
        self.last_person = last_end   # 마지막으로 사람이 보인 시각
        self.person_since = None      # 사람이 연속으로 보이기 시작한 시각
        self.last_phone = None        # 마지막으로 휴대폰 사용 후보가 보인 시각
        self.phone_since = None       # 휴대폰 사용 후보가 연속으로 보이기 시작한 시각
        self.changes = []             # (경과 초, 이전 상태, 새 상태) — 로그 출력용

    @property
    def state(self):
        return self.segments[-1][0]

    def _switch(self, new_state, at):
        current = self.segments[-1]
        if new_state == current[0]:
            return
        at = min(max(at, current[1]), self.elapsed)  # 이미 닫힌 구간은 바꾸지 않는다
        if at <= current[1] and len(self.segments) > 1 and self.segments[-2][0] == new_state:
            # 현재 구간이 0초가 되면 앞 구간과 합친다 (같은 상태 구간이 나뉘지 않게)
            self.segments.pop()
            self.segments[-1][2] = self.elapsed
        else:
            current[2] = at
            if at <= current[1]:
                self.segments.pop()
            self.segments.append([new_state, at, self.elapsed])
        self.changes.append((at, current[0], new_state))

    def update(self, elapsed, camera_ok=True, person=False, phone_use=False):
        """프레임(또는 카메라 장애 확인) 한 번마다 호출한다."""
        elapsed = max(elapsed, self.elapsed)
        self.elapsed = elapsed
        self.segments[-1][2] = elapsed

        if not camera_ok:
            self._switch(UNAVAILABLE, elapsed)
            self.last_person, self.person_since, self.last_phone, self.phone_since = elapsed, None, None, None
            return self.state
        if self.state == UNAVAILABLE:
            self._switch(STUDYING, elapsed)  # 카메라 복구: 다음 프레임부터 다시 판단
            self.last_person = elapsed

        if person:
            if self.person_since is None or elapsed - self.last_person > GAP_TOLERANCE_SEC:
                self.person_since = elapsed
            self.last_person = elapsed
        if phone_use:
            if self.phone_since is None or elapsed - self.last_phone > GAP_TOLERANCE_SEC:
                self.phone_since = elapsed
            self.last_phone = elapsed
        elif self.phone_since is not None and elapsed - self.last_phone > GAP_TOLERANCE_SEC:
            self.phone_since = None

        absent = elapsed - self.last_person
        if absent >= self.away_threshold:
            self._switch(AWAY, self.last_person)
        elif self.state == AWAY:
            if (self.person_since is not None and absent <= GAP_TOLERANCE_SEC
                    and elapsed - self.person_since >= RETURN_SEC):
                self._switch(STUDYING, self.person_since)
        elif self.phone_since is not None and elapsed - self.phone_since >= self.phone_threshold:
            self._switch(PHONE, self.phone_since)
        elif self.state == PHONE and (self.last_phone is None or elapsed - self.last_phone > GAP_TOLERANCE_SEC):
            self._switch(STUDYING, self.last_phone if self.last_phone is not None else elapsed)
        return self.state

    def advance(self, elapsed):
        """새 판단 근거 없이 시간만 진행한다 (보고 직전 경과 시간을 현재로 맞출 때)."""
        self.elapsed = max(elapsed, self.elapsed)
        self.segments[-1][2] = self.elapsed

    def totals(self):
        sums = {state: 0.0 for state in STATES}
        counts = {state: 0 for state in STATES}
        longest = 0.0
        for state, start, end in self.segments:
            duration = max(0.0, end - start)
            sums[state] += duration
            if duration > 0:
                counts[state] += 1
            if state == STUDYING:
                longest = max(longest, duration)
        return {
            'state': self.state,
            'total_sec': round(self.elapsed, 2),
            'study_sec': round(sums[STUDYING], 2),
            'phone_sec': round(sums[PHONE], 2),
            'away_sec': round(sums[AWAY], 2),
            'unavailable_sec': round(sums[UNAVAILABLE], 2),
            'phone_count': counts[PHONE],
            'away_count': counts[AWAY],
            'longest_study_sec': round(longest, 2),
            'timeline': [[s, round(a, 2), round(b, 2)] for s, a, b in self.segments],
        }


class StudyLensEdge:
    """detect.py와 서버 사이의 연결. 검출 루프는 update()만 호출하고, 통신은 백그라운드 스레드가 한다."""

    IDLE_POLL_SEC = 2.0   # 세션이 없을 때 서버에 측정할 세션이 있는지 확인하는 간격
    LIVE_SEC = 1.0        # 측정 중 실시간 보고 간격
    PREVIEW_EVERY = 2     # 실시간 보고 2번에 1번 미리보기 JPEG 첨부 (약 2초 간격)
    PREVIEW_SIZE = (320, 240)

    def __init__(self, host, headers):
        self.host = host
        self.headers = headers
        self.lock = threading.Lock()
        self.session = None        # 서버 세션 dict
        self.tracker = None
        self.mono_start = None     # 측정 시작 monotonic 시각 (재개 시 오프셋 반영)
        self.started_at = None
        self.last_frame_mono = None
        self.camera_ok = None
        self.latest_frame = None   # 박스·상태가 그려진 최신 프레임
        self.finishing = False
        self.live_count = 0
        self.printed_changes = 0
        # 추가(Phase 3, F2): 세션 전체 녹화와 업로드 대기열
        self.recorder = SessionRecorder()
        self.uploads = UploadQueue(host, headers)
        self.session_path = None   # studylens_data/<uuid>/
        self.meta = None
        self.video_done = None     # 종료 처리 중 만든 (영상 길이, 썸네일 바이트) — 종료 보고 재시도 때 재사용
        threading.Thread(target=self._run, daemon=True).start()

    # ----- 검출 루프 쪽 (detect.py에서 프레임마다 호출) -----
    def update(self, det, names, image):
        height, width = image.shape[:2]
        camera_ok = float(image.mean()) > BLACK_FRAME_MEAN
        detections = []
        if det is not None and len(det):
            for *xyxy, conf, cls in det.tolist():
                detections.append((names[int(cls)], float(conf), tuple(xyxy)))
        person, phone_use = judge_frame(detections, width, height)
        with self.lock:
            self.camera_ok = camera_ok
            self.last_frame_mono = time.monotonic()
            if self.tracker is not None and not self.finishing:
                self.tracker.update(self._elapsed(), camera_ok, person, phone_use)
                self._print_changes()
                state = self.tracker.state
            else:
                state = None
            self.latest_frame = self._overlay(image.copy(), state)
            recording = self.tracker is not None and not self.finishing
        if recording:
            self.recorder.push(self.latest_frame)  # 추가(Phase 3, F2): 녹화기는 실제 시간 기준으로 이 프레임을 기록

    def _elapsed(self):
        return time.monotonic() - self.mono_start

    def _overlay(self, image, state):
        if state is None:
            return image
        colors = {STUDYING: (104, 157, 45), PHONE: (45, 133, 233), AWAY: (147, 132, 123), UNAVAILABLE: (79, 61, 220)}
        # 수정(Phase 3, F2): 영상 위치와 세션 경과 시간이 같은지 확인할 수 있게 경과 시간(REC)도 표시
        text = 'REC {0}  {1}  {2}'.format(time.strftime('%H:%M:%S', time.gmtime(self._elapsed())), state,
                                         time.strftime('%H:%M:%S'))
        cv2.rectangle(image, (0, 0), (image.shape[1], 34), (20, 20, 20), -1)
        cv2.putText(image, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colors[state], 2, cv2.LINE_AA)
        return image

    def _print_changes(self):
        for at, old, new in self.tracker.changes[self.printed_changes:]:
            print('StudyLens: 상태 변화 감지 {0} → {1} ({2:.1f}초 시점부터)'.format(old, new, at))
        self.printed_changes = len(self.tracker.changes)

    # ----- 통신 스레드 -----
    def _run(self):
        while True:
            try:
                if self.session is None:
                    self._poll()
                    time.sleep(self.IDLE_POLL_SEC)
                else:
                    self._check_stall()
                    self._report()
                    time.sleep(self.LIVE_SEC)
            except Exception as e:  # 통신 스레드가 죽으면 측정이 멈추므로 모든 예외를 기록하고 계속한다
                print('StudyLens: 통신 오류 -', e)
                time.sleep(self.IDLE_POLL_SEC)

    def _poll(self):
        try:
            res = requests.post(self.host + '/api_root/edge/poll/', json={'camera_ok': bool(self.camera_ok)},
                                headers=self.headers, timeout=5)
            res.raise_for_status()
            data = res.json()
        except (requests.RequestException, ValueError) as e:
            print('StudyLens: 서버 확인 실패 -', e)
            return
        for uuid_hex in data.get('retry_uploads') or []:
            self.uploads.retry_now(uuid_hex)  # 추가(Phase 3, F2): 앱의 업로드 재시도 요청
        if data.get('session'):
            self._begin(data['session'], data.get('settings') or {})
        else:
            self._recover_orphans()

    def _begin(self, session, settings):
        resume_at = 0.0
        timeline = None
        if session.get('started_at'):
            # 이미 측정 중이던 세션 (Edge 재시작): 서버에 저장된 구간을 이어받고, 끊긴 시간은 측정 불가로
            started = datetime.fromisoformat(session['started_at'].replace('Z', '+00:00'))
            resume_at = max(0.0, (datetime.now().astimezone() - started).total_seconds())
            timeline = session.get('timeline') or []
            self.started_at = started
        else:
            self.started_at = datetime.now().astimezone()
        with self.lock:
            self.tracker = StudyTracker(settings.get('phone_threshold_sec', 10), settings.get('away_threshold_sec', 30),
                                        timeline=timeline, resume_at=resume_at)
            self.mono_start = time.monotonic() - resume_at
            self.session = session
            self.finishing = False
            self.printed_changes = 0
        print('StudyLens: 공부 시작 [{0}] {1} (세션 {2}, 휴대폰 {3}초·자리 비움 {4}초 기준{5})'.format(
            session['subject'], session['title'], session['id'], self.tracker.phone_threshold,
            self.tracker.away_threshold, ', {0:.0f}초부터 이어서 측정'.format(resume_at) if resume_at else ''))
        self._start_recording(session, resume_at)

    # ----- 추가(Phase 3, F2): 녹화 -----
    def _start_recording(self, session, start_sec):
        uuid_hex = session['uuid'].replace('-', '')
        self.session_path = session_dir(uuid_hex)
        meta = load_meta(self.session_path) or {
            'uuid': uuid_hex, 'session_id': session['id'], 'title': session['title'],
            'subject': session['subject'], 'state': 'recording', 'parts': []}
        part = os.path.join(self.session_path, 'part_{0:03d}.mp4'.format(len(meta['parts'])))
        meta['parts'].append({'file': part, 'start_sec': round(start_sec, 2), 'duration_sec': None})
        save_meta(self.session_path, meta)
        self.meta = meta
        self.video_done = None
        self.recorder.start(part, self.latest_frame)
        print('StudyLens: 녹화 시작 ({0}, 세션 {1:.0f}초 시점부터)'.format(os.path.basename(part), start_sec))

    def _finalize_video(self, path, meta, timeline):
        """녹화 조각을 하나의 영상으로 합치고 썸네일을 뽑는다. 실패해도 측정 기록은 게시되게 (None, None)."""
        try:
            duration = finalize(meta['parts'], os.path.join(path, 'final.mp4'), path)
        except Exception as e:
            print('StudyLens: 영상 합치기 실패 - 녹화 조각은 Edge에 보존 ({0})'.format(e))
            return None, None
        # 대표 이미지: 가장 긴 공부 구간의 가운데 장면 (없으면 영상 가운데)
        studies = [seg for seg in (timeline or []) if seg[0] == STUDYING]
        at = (max(studies, key=lambda seg: seg[2] - seg[1]) if studies else [None, 0, duration])
        thumbnail = extract_thumbnail(os.path.join(path, 'final.mp4'), (at[1] + at[2]) / 2.0)
        if thumbnail:
            with open(os.path.join(path, 'thumbnail.jpg'), 'wb') as f:
                f.write(thumbnail)
        meta.update(video='final.mp4', thumbnail='thumbnail.jpg' if thumbnail else '', duration_sec=round(duration, 2))
        save_meta(path, meta)
        print('StudyLens: 녹화 종료 - 영상 {0:.1f}초, {1:.1f}MB (조각 {2}개)'.format(
            duration, os.path.getsize(os.path.join(path, 'final.mp4')) / 1048576.0, len(meta['parts'])))
        return duration, thumbnail

    def _recover_orphans(self):
        """Edge가 꺼진 사이 서버에서 끝난 세션(녹화 중이던 조각만 남음)을 합쳐 업로드 대기열에 넣는다."""
        from studyupload import DATA_DIR
        for name in os.listdir(DATA_DIR):
            path = os.path.join(DATA_DIR, name)
            meta = load_meta(path) if os.path.isdir(path) else None
            if not meta or meta.get('state') != 'recording':
                continue
            print('StudyLens: 이전 실행에서 끝나지 않은 녹화 발견 [{0}] - 영상으로 합쳐 업로드'.format(meta['title']))
            duration, _ = self._finalize_video(path, meta, None)
            meta['state'] = 'ready' if duration else 'encode_failed'
            save_meta(path, meta)
            if duration:
                self.uploads.enqueue(path)

    def _check_stall(self):
        # 검출 루프가 멈추면(카메라 응답 없음 등) update()가 호출되지 않으므로 여기서 측정 불가로 기록한다
        with self.lock:
            if (self.tracker is not None and not self.finishing and self.last_frame_mono is not None
                    and time.monotonic() - self.last_frame_mono > FRAME_STALL_SEC):
                self.camera_ok = False
                self.tracker.update(self._elapsed(), camera_ok=False)
                self._print_changes()

    def _payload(self):
        data = self.tracker.totals()
        data['started_at'] = self.started_at.isoformat()
        return data

    def _jpeg(self, size=None, quality=70):
        frame = self.latest_frame
        if frame is None:
            return None
        if size is not None:
            frame = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
        return buf.tobytes() if ok else None

    def _post(self, action, data, image_bytes, image_name):
        url = '{0}/api_root/sessions/{1}/{2}/'.format(self.host, self.session['id'], action)
        form = {k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in data.items()}
        files = {'image': (image_name, image_bytes, 'image/jpeg')} if image_bytes else None
        res = requests.post(url, data=form, files=files, headers=self.headers, timeout=15)
        res.raise_for_status()
        return res.json()

    def _report(self):
        with self.lock:
            if self.tracker is None:
                return
            self.tracker.advance(self._elapsed())
            data = self._payload()
            self.live_count += 1
            preview = self._jpeg(self.PREVIEW_SIZE) if self.live_count % self.PREVIEW_EVERY == 0 else None
            finishing = self.finishing
        if finishing:
            self._finish()
            return
        try:
            result = self._post('live', data, preview, 'preview.jpg')
        except (requests.RequestException, ValueError) as e:
            print('StudyLens: 실시간 보고 실패 (측정은 계속) -', e)
            return
        if result.get('stop_requested'):
            with self.lock:
                self.finishing = True
            print('StudyLens: 공부 종료 요청 받음 - 측정 마무리')
            self._finish()

    def _finish(self):
        with self.lock:
            self.tracker.advance(self._elapsed())
            data = self._payload()
            data['state'] = ''
        if self.video_done is None:
            # 추가(Phase 3, F2): 녹화 종료 → 조각 합치기 → 썸네일 (종료 보고가 실패해 재시도할 때는 다시 하지 않음)
            part_duration = self.recorder.stop()
            self.meta['parts'][-1]['duration_sec'] = round(part_duration, 2)
            save_meta(self.session_path, self.meta)
            self.video_done = self._finalize_video(self.session_path, self.meta, data['timeline'])
        duration, thumbnail = self.video_done
        data['has_video'] = bool(duration)  # 추가(TS-05): 업로드할 녹화 영상이 있는지 서버에 알림
        if thumbnail is None:
            thumbnail = self._jpeg((640, 480), quality=85)  # 영상이 없으면 마지막 화면
        try:
            result = self._post('finish', data, thumbnail, 'thumbnail.jpg')
        except (requests.RequestException, ValueError) as e:
            print('StudyLens: 종료 보고 실패, 다시 시도 -', e)
            return
        session = result.get('session') or {}
        print('StudyLens: 공부 종료 [{0}] 전체 {1:.0f}초 = 순공부 {2:.0f} + 휴대폰 {3:.0f}({4}회) + 자리 비움 {5:.0f}({6}회) + 측정 불가 {7:.0f}초, 최장 연속 {8:.0f}초, 기록 게시물 {9}'.format(
            session.get('title', ''), data['total_sec'], data['study_sec'], data['phone_sec'], data['phone_count'],
            data['away_sec'], data['away_count'], data['unavailable_sec'], data['longest_study_sec'],
            session.get('post_id')))
        if duration:
            # 추가(Phase 3, F2): 측정 기록 게시 후 영상 업로드 (실패하면 Edge에 보존하고 재시도)
            self.meta['state'] = 'ready'
            save_meta(self.session_path, self.meta)
            for part in self.meta['parts']:
                if os.path.exists(part['file']):
                    os.remove(part['file'])
            self.uploads.enqueue(self.session_path)
        with self.lock:
            self.session = None
            self.tracker = None
            self.finishing = False
