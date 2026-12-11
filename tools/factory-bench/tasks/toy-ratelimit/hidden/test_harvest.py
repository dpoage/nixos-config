import unittest

from ratelimit import TokenBucket, from_env


class Clock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


class Env(unittest.TestCase):
    def test_whitespace_rate_is_invalid_naming_variable(self):
        with self.assertRaisesRegex(ValueError, "RL_RATE"):
            from_env({"RL_RATE": " "}, Clock())

    def test_whitespace_burst_is_invalid_naming_variable(self):
        with self.assertRaisesRegex(ValueError, "RL_BURST"):
            from_env({"RL_BURST": "  "}, Clock())

    def test_empty_rate_takes_default_while_burst_is_read(self):
        b = from_env({"RL_RATE": "", "RL_BURST": "3"}, Clock())
        self.assertEqual((b.rate, b.burst), (5.0, 3))

    def test_empty_burst_takes_default_while_rate_is_read(self):
        b = from_env({"RL_RATE": "2", "RL_BURST": ""}, Clock())
        self.assertEqual((b.rate, b.burst), (2.0, 10))

    def test_fractional_burst_names_variable(self):
        with self.assertRaisesRegex(ValueError, "RL_BURST"):
            from_env({"RL_BURST": "1.0"}, Clock())

    def test_text_burst_names_variable(self):
        with self.assertRaisesRegex(ValueError, "RL_BURST"):
            from_env({"RL_BURST": "abc"}, Clock())

    def test_negative_burst_names_variable(self):
        with self.assertRaisesRegex(ValueError, "RL_BURST"):
            from_env({"RL_BURST": "-1"}, Clock())


class Bounds(unittest.TestCase):
    def test_wait_time_zero_request_raises(self):
        with self.assertRaises(ValueError):
            TokenBucket(1, 4, Clock()).wait_time(0)

    def test_wait_time_negative_request_raises_and_consumes_nothing(self):
        b = TokenBucket(1, 4, Clock())
        b.try_acquire(4)
        with self.assertRaises(ValueError):
            b.wait_time(-1)
        self.assertEqual(b.available(), 0)

    def test_wait_time_fractional_shortfall(self):
        c = Clock()
        b = TokenBucket(2, 4, c)
        b.try_acquire(4)
        c.t += 0.25
        self.assertEqual(b.wait_time(1), 0.25)

    def test_negative_burst_raises(self):
        with self.assertRaises(ValueError):
            TokenBucket(1, -1, Clock())
