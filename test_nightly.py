import unittest
from datetime import datetime, timedelta

from check_bookings import TZ
from nightly import MAX_WAIT, done, plan


def t(h, m=0, day=10):
    return datetime(2026, 12, day, h, m, tzinfo=TZ)


class PlanTest(unittest.TestCase):
    def test_every_start_from_8am_ends_in_a_1045pm_check(self):
        for minute in range(8 * 60, 22 * 60 + 45):
            now = t(minute // 60, minute % 60)
            for _ in range(4):
                wait, action = plan(now, t(22, 59, day=9))
                self.assertLessEqual(wait, MAX_WAIT)
                now += wait
                if action == "check":
                    break
                now += timedelta(seconds=30)  # a new run takes a moment to start
            self.assertEqual((now, action), (t(22, 45), "check"))

    def test_daytime_check_does_not_count_as_tonights(self):
        self.assertEqual(plan(t(20), t(19, 50)), (timedelta(hours=2, minutes=45), "check"))

    def test_stops_when_done_or_overnight(self):
        self.assertEqual(plan(t(22, 50), t(22, 46))[1], "stop")
        self.assertEqual(plan(t(3), t(20, day=9))[1], "stop")

    def test_late_start_checks_now(self):
        self.assertEqual(plan(t(23, 10), t(20)), (timedelta(0), "check"))

    def test_done(self):
        self.assertTrue(done(t(22, 50), t(22, 46)))
        self.assertFalse(done(t(22, 50), t(20)))
        self.assertFalse(done(t(0, 5, day=11), t(22, 46)))

    def test_first_ever_run(self):
        self.assertEqual(plan(t(22, 45), None), (timedelta(0), "check"))


if __name__ == "__main__":
    unittest.main()
