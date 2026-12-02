# 추가(Phase 3, F2): 공부 세션 전체 녹화 (강의자료에 없는 새 파일)
#
# - 실제 경과 시간 기준으로 초당 10장을 기록한다. YOLO 처리 속도(약 6.8fps, BEFORE-01)가 느려도
#   빈 칸은 직전 프레임으로 채워 "영상 길이 = 세션 시간"을 맞춘다.
#   (기존 detect.py의 runs/.../0.mp4는 305초 실행이 68.8초로 저장됨 — BEFORE-04)
# - 녹화 파일은 조각 MP4(fragmented)로 써서 Edge가 갑자기 꺼져도 그때까지의 영상이 남는다.
# - Edge 재시작으로 녹화가 끊기면 다음 조각을 이어 쓰고, 종료 때 끊긴 시간만큼 검은 화면을 넣어 하나로 합친다.
import os
import subprocess
import threading
import time

import cv2
import imageio
import imageio_ffmpeg
import numpy as np

FPS = 10
WIDTH = 640                 # 높이는 카메라 비율에 맞춤 (16:9 웹캠 → 640×360)
BITRATE = '400k'
STALE_SEC = 3.0             # 이 시간 넘게 새 프레임이 없으면 검은 화면(측정 불가 구간)
ENCODE_PARAMS = ['-preset', 'veryfast', '-g', str(FPS * 2)]
FRAGMENTED = ['-movflags', '+frag_keyframe+empty_moov+default_base_moof']


def target_size(frame_shape):
    height, width = frame_shape[:2]
    out_h = int(round(WIDTH * height / width / 2.0)) * 2  # H.264는 짝수 크기
    return WIDTH, out_h


class SessionRecorder:
    def __init__(self):
        self.lock = threading.Lock()
        self.writer = None
        self.thread = None
        self.running = False
        self.latest = None
        self.latest_mono = 0.0
        self.size = None
        self.written = 0
        self.part_start = 0.0

    def start(self, path, first_frame=None):
        self.path = str(path)
        self.written = 0
        self.running = True
        self.size = target_size(first_frame.shape) if first_frame is not None else (WIDTH, 360)
        self.writer = imageio.get_writer(self.path, fps=FPS, codec='libx264', pixelformat='yuv420p',
                                         bitrate=BITRATE, macro_block_size=2, ffmpeg_log_level='error',
                                         output_params=ENCODE_PARAMS + FRAGMENTED)
        self.part_start = time.monotonic()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def push(self, frame_bgr):
        with self.lock:
            self.latest = frame_bgr
            self.latest_mono = time.monotonic()

    def _frame(self):
        with self.lock:
            frame, mono = self.latest, self.latest_mono
        if frame is None or time.monotonic() - mono > STALE_SEC:
            return np.zeros((self.size[1], self.size[0], 3), dtype=np.uint8)
        frame = cv2.resize(frame, self.size, interpolation=cv2.INTER_AREA)
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    def _write_until(self, seconds):
        target = int(seconds * FPS)
        frame = None
        while self.written < target:
            if frame is None:
                frame = self._frame()
            self.writer.append_data(frame)  # 처리 속도가 느린 구간은 같은 프레임을 반복해 시간을 맞춘다
            self.written += 1

    def _loop(self):
        while self.running:
            try:
                self._write_until(time.monotonic() - self.part_start)
            except Exception as e:  # 녹화 실패가 측정을 멈추지 않게
                print('StudyLens: 녹화 오류 -', e)
                self.running = False
                return
            time.sleep(0.02)

    def stop(self):
        """녹화를 멈추고 이 조각의 길이(초)를 돌려준다."""
        if self.writer is None:
            return 0.0
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=5)
        try:
            self._write_until(time.monotonic() - self.part_start)
        finally:
            self.writer.close()
            self.writer = None
        return self.written / float(FPS)


def probe_duration(path):
    """조각 파일의 실제 길이(초). Edge가 비정상 종료돼 길이 기록이 없는 조각에 쓴다."""
    try:
        frames, _ = imageio_ffmpeg.count_frames_and_secs(str(path))
        return frames / float(FPS)
    except Exception:
        return 0.0


def _ffmpeg(args):
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error'] + args
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _black_clip(path, seconds, size):
    _ffmpeg(['-f', 'lavfi', '-i', 'color=c=black:s={0}x{1}:r={2}'.format(size[0], size[1], FPS),
             '-t', '{0:.1f}'.format(seconds), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-b:v', BITRATE]
            + ENCODE_PARAMS + FRAGMENTED + [str(path)])


def finalize(parts, out_path, work_dir):
    """조각들을 세션 시간 순서대로 합친다. parts: [{'file', 'start_sec', 'duration_sec'}].
    조각 사이 공백(Edge가 꺼져 있던 시간)은 검은 화면으로 채워 영상 시각 = 세션 경과 시각을 유지한다."""
    parts = [p for p in sorted(parts, key=lambda p: p['start_sec']) if os.path.exists(p['file'])]
    if not parts:
        raise RuntimeError('녹화 조각이 없습니다')
    size = None
    cap = cv2.VideoCapture(parts[0]['file'])
    ok, frame = cap.read()
    cap.release()
    size = (frame.shape[1], frame.shape[0]) if ok else (WIDTH, 360)
    entries, cursor = [], 0.0
    for i, part in enumerate(parts):
        duration = part.get('duration_sec') or probe_duration(part['file'])
        gap = part['start_sec'] - cursor
        if gap > 0.15:
            filler = os.path.join(work_dir, 'gap_{0}.mp4'.format(i))
            _black_clip(filler, gap, size)
            entries.append(filler)
        entries.append(part['file'])
        cursor = part['start_sec'] + duration
    list_file = os.path.join(work_dir, 'concat.txt')
    with open(list_file, 'w') as f:
        for entry in entries:
            f.write("file '{0}'\n".format(os.path.abspath(entry).replace("'", "'\\''")))
    _ffmpeg(['-f', 'concat', '-safe', '0', '-i', list_file, '-c', 'copy', '-movflags', '+faststart', str(out_path)])
    return probe_duration(out_path)


def extract_thumbnail(video_path, at_sec, quality=85):
    """영상의 at_sec 위치 프레임을 JPEG 바이트로 (게시물 대표 이미지)."""
    cap = cv2.VideoCapture(str(video_path))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, at_sec) * 1000)
    ok, frame = cap.read()
    if not ok:
        cap.set(cv2.CAP_PROP_POS_MSEC, 0)
        ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    return buf.tobytes() if ok else None
