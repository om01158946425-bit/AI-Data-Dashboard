import unittest

from app.core.ratelimit import RateLimiter


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


class Limiter(unittest.TestCase):
    def test_blocks_after_limit_and_recovers(self):
        c = Clock()
        rl = RateLimiter(c)
        self.assertEqual([rl.check("k", 3, 60) for _ in range(3)], [None] * 3)
        retry = rl.check("k", 3, 60)
        self.assertIsNotNone(retry)
        self.assertEqual(retry, 60)
        c.t = 30
        self.assertEqual(rl.check("k", 3, 60), 30)  # oldest hit expires in 30 s
        c.t = 61
        self.assertIsNone(rl.check("k", 3, 60))  # window slid

    def test_keys_are_independent(self):
        rl = RateLimiter(Clock())
        for _ in range(2):
            rl.check("a", 2, 10)
        self.assertIsNotNone(rl.check("a", 2, 10))
        self.assertIsNone(rl.check("b", 2, 10))

    def test_blocked_attempts_are_not_recorded(self):
        c = Clock()
        rl = RateLimiter(c)
        rl.check("k", 1, 10)
        for _ in range(50):
            rl.check("k", 1, 10)
        c.t = 11
        self.assertIsNone(rl.check("k", 1, 10))  # spamming while blocked does not extend the block

    def test_purges_old_keys(self):
        c = Clock()
        rl = RateLimiter(c)
        rl.MAX_KEYS = 5
        for i in range(10):
            rl.check(f"k{i}", 1, 10)
        c.t = 100
        rl.check("new", 1, 10)
        self.assertLessEqual(len(rl.hits), 2)


if __name__ == "__main__":
    unittest.main()
