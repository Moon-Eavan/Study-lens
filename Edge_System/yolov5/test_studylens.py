# 추가(Phase 2, F1): studylens.py 상태 판단·시간 누적 단위 테스트 (카메라·서버 없이 실행)
#   cd Edge_System/yolov5 && venv/bin/python -m unittest test_studylens -v
import random
import unittest

from studylens import AWAY, PHONE, STUDYING, UNAVAILABLE, StudyTracker, judge_frame

FPS_STEP = 0.15  # 실측 처리 속도 약 6.8fps (BEFORE-01)


def run(tracker, start, end, **frame):
    """start~end초 동안 같은 관찰(frame)이 매 프레임 들어온다고 보고 update를 반복한다."""
    t = start
    while t < end - 1e-9:
        tracker.update(t, **frame)
        t += FPS_STEP
    tracker.update(end, **frame)


def flicker(tracker, start, end, on_sec, off_sec, **frame_on):
    """frame_on 관찰이 on_sec 보이고 off_sec 안 보이기를 반복 (검출 깜빡임)."""
    t = start
    while t < end:
        run(tracker, t, min(t + on_sec, end), **frame_on)
        t += on_sec
        if t >= end:
            break
        run(tracker, t, min(t + off_sec, end), person=frame_on.get('person', True))
        t += off_sec


def assert_sum(test, totals):
    parts = totals['study_sec'] + totals['phone_sec'] + totals['away_sec'] + totals['unavailable_sec']
    test.assertAlmostEqual(parts, totals['total_sec'], places=1)


class StudyTrackerTests(unittest.TestCase):
    def setUp(self):
        self.tracker = StudyTracker(phone_threshold_sec=10, away_threshold_sec=30)

    def test_person_only_is_all_study(self):
        run(self.tracker, 0, 120, person=True)
        t = self.tracker.totals()
        self.assertEqual(t['state'], STUDYING)
        self.assertAlmostEqual(t['study_sec'], 120, places=1)
        self.assertEqual((t['phone_count'], t['away_count']), (0, 0))
        self.assertAlmostEqual(t['longest_study_sec'], 120, places=1)

    def test_phone_use_over_threshold_is_counted_from_first_sight(self):
        run(self.tracker, 0, 30, person=True)
        run(self.tracker, 30, 45, person=True, phone_use=True)
        run(self.tracker, 45, 60, person=True)
        t = self.tracker.totals()
        self.assertAlmostEqual(t['phone_sec'], 15, delta=0.2)   # 확정 후 처음 보인 30초 시점부터 계산
        self.assertEqual(t['phone_count'], 1)
        self.assertAlmostEqual(t['study_sec'], 45, delta=0.2)
        self.assertAlmostEqual(t['longest_study_sec'], 30, delta=0.2)
        assert_sum(self, t)

    def test_brief_phone_below_threshold_stays_study(self):
        # 예외 사례: 2초 노출 (기존 시스템은 즉시 게시했던 입력, BEFORE-01 #11)
        run(self.tracker, 0, 30, person=True)
        run(self.tracker, 30, 32, person=True, phone_use=True)
        run(self.tracker, 32, 60, person=True)
        t = self.tracker.totals()
        self.assertEqual(t['phone_sec'], 0)
        self.assertEqual(t['phone_count'], 0)
        self.assertAlmostEqual(t['study_sec'], 60, places=1)

    def test_phone_flicker_within_tolerance_is_one_phone_period(self):
        # 휴대폰 검출이 1초 보이고 0.6초 끊기기를 반복해도 하나의 휴대폰 사용 구간
        run(self.tracker, 0, 20, person=True)
        flicker(self.tracker, 20, 40, 1.0, 0.6, person=True, phone_use=True)
        run(self.tracker, 40, 50, person=True)
        t = self.tracker.totals()
        self.assertEqual(t['phone_count'], 1)
        self.assertGreater(t['phone_sec'], 18)
        assert_sum(self, t)

    def test_absence_over_threshold_is_away_from_last_seen(self):
        run(self.tracker, 0, 60, person=True)
        run(self.tracker, 60, 100, person=False)
        run(self.tracker, 100, 120, person=True)
        t = self.tracker.totals()
        self.assertAlmostEqual(t['away_sec'], 40, delta=0.3)
        self.assertEqual(t['away_count'], 1)
        self.assertAlmostEqual(t['study_sec'], 80, delta=0.3)
        assert_sum(self, t)

    def test_short_absence_below_threshold_stays_study(self):
        run(self.tracker, 0, 30, person=True)
        run(self.tracker, 30, 50, person=False)   # 20초 < 30초
        run(self.tracker, 50, 60, person=True)
        t = self.tracker.totals()
        self.assertEqual(t['away_sec'], 0)
        self.assertAlmostEqual(t['study_sec'], 60, places=1)

    def test_single_false_person_in_empty_room_does_not_break_away(self):
        run(self.tracker, 0, 10, person=True)
        run(self.tracker, 10, 50, person=False)
        run(self.tracker, 50, 50.3, person=True)  # 0.3초 오검출 (복귀 기준 2초 미만)
        run(self.tracker, 50.3, 70, person=False)
        self.assertEqual(self.tracker.state, AWAY)
        self.assertAlmostEqual(self.tracker.totals()['away_sec'], 60, delta=0.5)

    def test_camera_failure_is_unavailable_and_recovers(self):
        run(self.tracker, 0, 20, person=True)
        run(self.tracker, 20, 30, camera_ok=False)
        self.assertEqual(self.tracker.state, UNAVAILABLE)
        run(self.tracker, 30, 40, person=True)
        t = self.tracker.totals()
        self.assertAlmostEqual(t['unavailable_sec'], 10, delta=0.2)
        self.assertEqual(t['state'], STUDYING)
        assert_sum(self, t)

    def test_five_minute_scenario_matches_ground_truth(self):
        # 적용 전 측정과 같은 시나리오: 공부 120 / 휴대폰 60 / 자리 비움 60 / 공부 60 (4:30에 2초 노출)
        run(self.tracker, 0, 120, person=True)
        run(self.tracker, 120, 180, person=True, phone_use=True)
        run(self.tracker, 180, 240, person=False)
        run(self.tracker, 240, 270, person=True)
        run(self.tracker, 270, 272, person=True, phone_use=True)
        run(self.tracker, 272, 300, person=True)
        t = self.tracker.totals()
        self.assertAlmostEqual(t['study_sec'], 180, delta=0.5)
        self.assertAlmostEqual(t['phone_sec'], 60, delta=0.5)
        self.assertAlmostEqual(t['away_sec'], 60, delta=0.5)
        self.assertEqual((t['phone_count'], t['away_count']), (1, 1))
        self.assertAlmostEqual(t['longest_study_sec'], 120, delta=0.5)
        assert_sum(self, t)

    def test_many_state_changes_keep_sum_and_order(self):
        rng = random.Random(3591)
        t = 0.0
        for _ in range(200):
            duration = rng.uniform(0.5, 40)
            frame = rng.choice([dict(person=True), dict(person=True, phone_use=True), dict(person=False),
                                dict(camera_ok=False)])
            run(self.tracker, t, t + duration, **frame)
            t += duration
        totals = self.tracker.totals()
        assert_sum(self, totals)
        previous_end = 0.0
        for state, start, end in totals['timeline']:
            self.assertAlmostEqual(start, previous_end, places=1)  # 빈틈·겹침 없음
            self.assertGreaterEqual(end, start)
            previous_end = end
        studies = [end - start for state, start, end in totals['timeline'] if state == STUDYING]
        self.assertAlmostEqual(totals['longest_study_sec'], max(studies), places=1)

    def test_resume_after_edge_restart_counts_gap_as_unavailable(self):
        tracker = StudyTracker(10, 30, timeline=[[STUDYING, 0, 100]], resume_at=130)
        run(tracker, 130, 150, person=True)
        t = tracker.totals()
        self.assertAlmostEqual(t['unavailable_sec'], 30, places=1)
        self.assertAlmostEqual(t['study_sec'], 120, places=1)
        self.assertAlmostEqual(t['total_sec'], 150, places=1)


class JudgeFrameTests(unittest.TestCase):
    W, H = 1280, 720
    PERSON = ('person', 0.9, (400, 100, 900, 720))

    def test_phone_in_hand_in_front_of_person_is_phone_use(self):
        self.assertEqual(judge_frame([self.PERSON, ('cell phone', 0.6, (600, 300, 700, 450))], self.W, self.H),
                         (True, True))

    def test_phone_far_from_person_is_not_phone_use(self):
        # 책상 구석에 놓인 휴대폰
        self.assertEqual(judge_frame([self.PERSON, ('cell phone', 0.8, (1100, 600, 1250, 700))], self.W, self.H),
                         (True, False))

    def test_phone_without_person_is_not_phone_use(self):
        self.assertEqual(judge_frame([('cell phone', 0.8, (600, 300, 700, 450))], self.W, self.H), (False, False))

    def test_remote_is_treated_as_phone_candidate(self):
        self.assertTrue(judge_frame([self.PERSON, ('remote', 0.5, (600, 300, 700, 450))], self.W, self.H)[1])

    def test_low_confidence_or_tiny_person_is_ignored(self):
        self.assertEqual(judge_frame([('person', 0.3, (400, 100, 900, 720))], self.W, self.H), (False, False))
        self.assertEqual(judge_frame([('person', 0.9, (10, 10, 60, 60))], self.W, self.H), (False, False))

    def test_low_confidence_phone_is_ignored(self):
        self.assertFalse(judge_frame([self.PERSON, ('cell phone', 0.2, (600, 300, 700, 450))], self.W, self.H)[1])


if __name__ == '__main__':
    unittest.main()
