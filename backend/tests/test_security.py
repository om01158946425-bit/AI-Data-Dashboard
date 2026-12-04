try:
    from . import _env  # noqa: F401  (python -m unittest tests.test_x)
except ImportError:
    import _env  # noqa: F401  (python -m unittest discover -s tests)

import unittest

from app.core.security import create_token, decode_token, hash_password, verify_password


class Security(unittest.TestCase):
    def test_password_hash(self):
        h = hash_password("correct horse")
        self.assertTrue(verify_password("correct horse", h))
        self.assertFalse(verify_password("wrong", h))
        self.assertNotEqual(h, hash_password("correct horse"))  # random salt
        self.assertFalse(verify_password("x", "garbage"))
        self.assertNotIn("correct horse", h)

    def test_token(self):
        t = create_token("user-1")
        self.assertEqual(decode_token(t), "user-1")
        self.assertIsNone(decode_token(t + "x"))
        self.assertIsNone(decode_token(create_token("user-1", minutes=-1)))  # expired
        self.assertIsNone(decode_token("not a token"))


if __name__ == "__main__":
    unittest.main()
