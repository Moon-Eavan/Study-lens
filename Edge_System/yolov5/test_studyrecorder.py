# 추가(Phase 3, F2): studyrecorder.py 녹화 길이·조각 합치기·썸네일 테스트 (실제 ffmpeg 인코딩, 약 10초 소요)
#   cd Edge_System/yolov5 && venv/bin/python -m unittest test_studyrecorder -v
import os
import tempfile
import time
import unittest

import numpy as np

from studyrecorder import FPS, SessionRecorder, extract_thumbnail, finalize, probe_duration


def frame(value):
    img = np.zeros((720, 1280, 3), dtype=np.uint8)
    img[:] = value
    return img


def record(path, seconds, push_fps=5):
    """push_fps 속도로(YOLO처럼 느리게) 프레임을 넣으며 seconds초 녹화한다."""
    rec = SessionRecorder()
    rec.start(path, frame(80))
    end = time.monotonic() + seconds
    value = 0
    while time.monotonic() < end:
        rec.push(frame(value % 255))
        value += 40
        time.sleep(1.0 / push_fps)
    return rec.stop()


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='studylens_rec_test_')

    def test_video_length_matches_wall_time_even_with_slow_frames(self):
        path = os.path.join(self.dir, 'part.mp4')
        duration = record(path, 3.0, push_fps=5)
        self.assertAlmostEqual(duration, 3.0, delta=0.25)          # 녹화기가 센 길이
        self.assertAlmostEqual(probe_duration(path), 3.0, delta=0.25)  # 실제 파일 길이 (10fps 기준)
        import cv2
        cap = cv2.VideoCapture(path)
        self.assertEqual(int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), 640)
        self.assertEqual(int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), 360)  # 16:9 비율 유지
        self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FPS), FPS, delta=0.5)
        cap.release()

    def test_parts_with_gap_are_joined_on_session_timeline(self):
        # 0~2초 녹화 → Edge 꺼짐(2~4초 공백) → 4~6초 녹화 : 최종 영상 6초, 4초 위치에 두 번째 조각
        first = os.path.join(self.dir, 'part_000.mp4')
        second = os.path.join(self.dir, 'part_001.mp4')
        d1 = record(first, 2.0)
        d2 = record(second, 2.0)
        parts = [{'file': first, 'start_sec': 0.0, 'duration_sec': d1},
                 {'file': second, 'start_sec': 4.0, 'duration_sec': None}]  # 비정상 종료처럼 길이 기록 없음
        out = os.path.join(self.dir, 'final.mp4')
        total = finalize(parts, out, self.dir)
        self.assertAlmostEqual(total, 6.0, delta=0.4)
        # 공백 구간(3초 위치)은 검은 화면
        import cv2
        cap = cv2.VideoCapture(out)
        cap.set(cv2.CAP_PROP_POS_MSEC, 3000)
        ok, img = cap.read()
        cap.release()
        self.assertTrue(ok)
        self.assertLess(float(img.mean()), 5)

    def test_thumbnail_is_jpeg(self):
        path = os.path.join(self.dir, 'part.mp4')
        record(path, 1.5)
        data = extract_thumbnail(path, 0.7)
        self.assertTrue(data and data[:2] == b'\xff\xd8')


if __name__ == '__main__':
    unittest.main()
