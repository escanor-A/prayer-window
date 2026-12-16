"""Tests for the time maths. No network needed.

    python -m unittest -v test_prayer_window
"""

import unittest
from datetime import date, datetime, time

from prayer_window import collisions, overlap_minutes, sessions_for, to_time


def dt(hour, minute=0):
    return datetime.combine(date(2026, 12, 16), time(hour, minute))


class TimeParsingTests(unittest.TestCase):
    def test_plain_time(self):
        self.assertEqual(to_time("14:42"), time(14, 42))

    def test_time_with_a_suffix(self):
        self.assertEqual(to_time("14:42 (EET)"), time(14, 42))


class OverlapTests(unittest.TestCase):
    def test_no_overlap_before(self):
        self.assertEqual(overlap_minutes(dt(9), dt(10), dt(14), dt(14, 30)), 0)

    def test_full_window_inside_a_session(self):
        self.assertEqual(overlap_minutes(dt(14), dt(15, 30), dt(14, 42), dt(15, 12)), 30)

    def test_partial_overlap(self):
        self.assertEqual(overlap_minutes(dt(14), dt(14, 50), dt(14, 42), dt(15, 12)), 8)

    def test_session_ending_at_the_prayer_does_not_collide(self):
        self.assertEqual(overlap_minutes(dt(13), dt(14, 42), dt(14, 42), dt(15, 12)), 0)


class CollisionTests(unittest.TestCase):
    def setUp(self):
        self.times = {"Asr": time(14, 42), "Maghrib": time(17, 1)}

    def test_finds_the_collision(self):
        sessions = [{"day": "Wednesday", "start": "14:00", "end": "15:30", "title": "Lecture"}]
        found = collisions(sessions, self.times, date(2026, 12, 16), 30)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["prayer"], "Asr")
        self.assertEqual(found[0]["overlap_minutes"], 30)

    def test_clean_session_is_not_reported(self):
        sessions = [{"day": "Wednesday", "start": "09:00", "end": "10:30", "title": "Lab"}]
        self.assertEqual(collisions(sessions, self.times, date(2026, 12, 16), 30), [])

    def test_backwards_session_is_rejected(self):
        sessions = [{"day": "Wednesday", "start": "15:00", "end": "14:00", "title": "Broken"}]
        with self.assertRaises(ValueError):
            collisions(sessions, self.times, date(2026, 12, 16), 30)


class WeekdayTests(unittest.TestCase):
    def test_matches_the_weekday(self):
        rows = [
            {"day": "Wednesday", "start": "09:00", "end": "10:00", "title": "A"},
            {"day": "Thursday", "start": "09:00", "end": "10:00", "title": "B"},
            {"day": "*", "start": "21:00", "end": "22:00", "title": "Every day"},
        ]
        picked = sessions_for(rows, date(2026, 12, 16))  # a Wednesday
        self.assertEqual([row["title"] for row in picked], ["A", "Every day"])


if __name__ == "__main__":
    unittest.main()
