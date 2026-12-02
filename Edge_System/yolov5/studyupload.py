# 추가(Phase 3, F2): 세션 영상 업로드 대기열 (강의자료에 없는 새 파일)
#
# - 세션마다 studylens_data/<세션 uuid>/ 폴더에 녹화 조각·최종 영상·썸네일·meta.json을 둔다 (Git 제외).
# - 업로드는 1MB 조각으로 나눠 보내고, 서버가 알려준 받은 크기(received)부터 이어서 보낸다.
# - 실패하면 원본을 지우지 않고 15초 뒤 다시 시도한다. 앱의 "업로드 재시도"는 Edge polling으로 즉시 재시도.
# - 업로드가 끝난 세션 폴더만 지운다. Edge를 다시 켜도 meta.json을 읽어 남은 업로드를 이어 간다.
import json
import os
import shutil
import threading
import time

import requests

CHUNK_BYTES = 1024 * 1024
RETRY_SEC = 15
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'studylens_data')


def session_dir(uuid_hex):
    path = os.path.join(DATA_DIR, uuid_hex)
    os.makedirs(path, exist_ok=True)
    return path


def load_meta(path):
    try:
        with open(os.path.join(path, 'meta.json')) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save_meta(path, meta):
    tmp = os.path.join(path, 'meta.json.tmp')
    with open(tmp, 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(path, 'meta.json'))  # 쓰는 도중 꺼져도 meta.json이 깨지지 않게


class UploadQueue:
    def __init__(self, host, headers):
        self.host = host
        self.headers = headers
        self.next_try = {}      # uuid → 다음 시도 시각
        self.wake = threading.Event()
        os.makedirs(DATA_DIR, exist_ok=True)
        threading.Thread(target=self._run, daemon=True).start()

    def retry_now(self, uuid_hex):
        if self.next_try.get(uuid_hex, 0) > time.time():
            print('StudyLens: 앱에서 업로드 재시도 요청 -', uuid_hex[:8])
        self.next_try[uuid_hex] = 0
        self.wake.set()

    def enqueue(self, path):
        self.next_try[os.path.basename(path)] = 0
        self.wake.set()

    def pending(self):
        result = []
        for name in sorted(os.listdir(DATA_DIR)):
            path = os.path.join(DATA_DIR, name)
            meta = load_meta(path) if os.path.isdir(path) else None
            if meta and meta.get('state') == 'ready':
                result.append((path, meta))
        return result

    def _run(self):
        while True:
            for path, meta in self.pending():
                if self.next_try.get(meta['uuid'], 0) <= time.time():
                    self._upload(path, meta)
            self.wake.wait(timeout=5)
            self.wake.clear()

    def _url(self, meta, action):
        return '{0}/api_root/sessions/{1}/video/{2}/'.format(self.host, meta['session_id'], action)

    def _upload(self, path, meta):
        video = os.path.join(path, meta['video'])
        size = os.path.getsize(video)
        try:
            res = requests.post(self._url(meta, 'init'), json={'size': size}, headers=self.headers, timeout=15)
            res.raise_for_status()
            offset = res.json()['received']
            print('StudyLens: 영상 업로드 시작 [{0}] {1:.1f}MB, {2:.0f}%부터'.format(
                meta['title'], size / 1048576.0, offset * 100.0 / size))
            last_print = -1
            with open(video, 'rb') as f:
                while offset < size:
                    f.seek(offset)
                    data = f.read(CHUNK_BYTES)
                    res = requests.post(self._url(meta, 'chunk'), data={'offset': offset},
                                        files={'chunk': ('chunk.bin', data, 'application/octet-stream')},
                                        headers=self.headers, timeout=60)
                    if res.status_code == 409:  # 서버와 위치가 어긋남 → 서버가 받은 곳부터
                        offset = res.json()['received']
                        continue
                    res.raise_for_status()
                    offset = res.json()['received']
                    percent = int(offset * 100 / size)
                    if percent // 25 != last_print:
                        last_print = percent // 25
                        print('StudyLens: 영상 업로드 {0}% ({1:.1f}/{2:.1f}MB)'.format(
                            percent, offset / 1048576.0, size / 1048576.0))
            files = None
            thumb = os.path.join(path, meta.get('thumbnail', ''))
            if meta.get('thumbnail') and os.path.exists(thumb):
                files = {'image': ('thumbnail.jpg', open(thumb, 'rb'), 'image/jpeg')}
            try:
                res = requests.post(self._url(meta, 'complete'), data={'duration_sec': meta.get('duration_sec', 0)},
                                    files=files, headers=self.headers, timeout=60)
            finally:
                if files:
                    files['image'][1].close()
            res.raise_for_status()
        except (requests.RequestException, OSError, ValueError, KeyError) as e:
            self.next_try[meta['uuid']] = time.time() + RETRY_SEC
            meta['last_error'] = str(e)[:300]
            save_meta(path, meta)
            print('StudyLens: 영상 업로드 실패 - 원본은 Edge에 보존, {0}초 뒤 재시도 ({1})'.format(RETRY_SEC, str(e)[:120]))
            return
        print('StudyLens: 영상 업로드 완료 [{0}] {1:.1f}MB, {2:.0f}초 영상 → 서버 저장, Edge 사본 삭제'.format(
            meta['title'], size / 1048576.0, meta.get('duration_sec', 0)))
        shutil.rmtree(path, ignore_errors=True)
        self.next_try.pop(meta['uuid'], None)
