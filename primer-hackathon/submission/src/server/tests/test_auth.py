from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from server.auth import AuthContext, create_access_token


class AuthTests(unittest.TestCase):
    def test_signed_token_restores_investor_role(self) -> None:
        token = create_access_token("user-1", "investor", "test-secret")
        with patch.dict(
            os.environ,
            {
                "FOMO_SHIELD_ACCESS_TOKEN": token,
                "FOMO_SHIELD_AUTH_SECRET": "test-secret",
            },
            clear=False,
        ):
            auth = AuthContext.from_environment()
        self.assertTrue(auth.authenticated)
        self.assertEqual(auth.role, "investor")
        self.assertEqual(auth.subject, "user-1")

    def test_invalid_signature_fails_closed(self) -> None:
        token = create_access_token("operator-1", "operator", "right-secret")
        with patch.dict(
            os.environ,
            {
                "FOMO_SHIELD_ACCESS_TOKEN": token,
                "FOMO_SHIELD_AUTH_SECRET": "wrong-secret",
            },
            clear=False,
        ):
            auth = AuthContext.from_environment()
        self.assertFalse(auth.authenticated)
        self.assertEqual(auth.role, "public")
        self.assertIsNotNone(auth.error)


if __name__ == "__main__":
    unittest.main()
