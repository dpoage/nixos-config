import unittest

from jobrun.events import KINDS, Exit, Finished, Heartbeat, Retried, Scheduled, Started


class ExitTests(unittest.TestCase):
    def test_code_zero_is_valid(self):
        self.assertEqual(Exit("code", 0).text(), "code:0")

    def test_signal_zero_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "^exit.value"):
            Exit("signal", 0)

    def test_unknown_exit_kind_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "^exit.kind"):
            Exit("exit", 1)

    def test_bool_is_not_an_int(self):
        with self.assertRaisesRegex(ValueError, "^exit.value"):
            Exit("code", True)


class FieldTests(unittest.TestCase):
    def test_job_bounds(self):
        Heartbeat("a" * 64, 0)
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("a" * 65, 0)
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("", 0)
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("a\nb", 0)

    def test_at_must_be_non_negative_int(self):
        Heartbeat("a", 0)
        with self.assertRaisesRegex(ValueError, "^at"):
            Heartbeat("a", -1)
        with self.assertRaisesRegex(ValueError, "^at"):
            Heartbeat("a", None)

    def test_scheduled_due_must_be_non_negative(self):
        Scheduled("a", 0, 0)
        with self.assertRaisesRegex(ValueError, "^due"):
            Scheduled("a", 0, -1)

    def test_started_attempt_at_least_one(self):
        Started("a", 0, 1)
        with self.assertRaisesRegex(ValueError, "^attempt"):
            Started("a", 0, 0)

    def test_retried_attempt_at_least_two(self):
        Retried("a", 0, 2, "")
        with self.assertRaisesRegex(ValueError, "^attempt"):
            Retried("a", 0, 1, "")

    def test_finished_needs_exit(self):
        Finished("a", 0, Exit("code", 0))
        with self.assertRaisesRegex(ValueError, "^exit"):
            Finished("a", 0, "code:0")

    def test_base_kinds_lead_in_display_order(self):
        self.assertEqual(KINDS[:6], ("scheduled", "started", "heartbeat", "finished", "retried", "cancelled"))
        self.assertEqual(len(set(KINDS)), len(KINDS))


if __name__ == "__main__":
    unittest.main()
