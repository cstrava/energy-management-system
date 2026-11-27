import base64
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sys import path
from uuid import uuid4

import bcrypt
import jwt


ROOT = Path(__file__).resolve().parents[1]
path[:0] = [str(ROOT / "auth-service"), str(ROOT / "meter")]
os.environ.setdefault("APP_JWT_SECRET", base64.b64encode(bytes(32)).decode("ascii"))

from passwords import hash_password, matches_password
from security import ISSUER, SECRET, claims_for, identity, issue_token


class AuthCompatibilityTests(unittest.TestCase):
    def test_legacy_spring_bcrypt_hash(self):
        legacy_hash = bcrypt.hashpw("Parolă-de-test".encode(), bcrypt.gensalt(rounds=4, prefix=b"2a"))
        self.assertTrue(matches_password("Parolă-de-test", legacy_hash.decode()))
        self.assertFalse(matches_password("another password", legacy_hash.decode()))

    def test_long_utf8_password_distinguishes_suffixes(self):
        password = "Ț" * 79 + "a"
        stored = hash_password(password)
        self.assertTrue(matches_password(password, stored))
        self.assertFalse(matches_password("Ț" * 79 + "b", stored))

    def test_existing_user_token_claims(self):
        user = uuid4()
        token = jwt.encode({
            "iss": ISSUER, "sub": str(user), "username": "demo-user", "role": "CLIENT",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=20),
        }, SECRET, algorithm="HS256")
        self.assertEqual(identity(token, {"CLIENT"})[0], user)
        with self.assertRaises(jwt.InvalidTokenError):
            identity(token, {"ADMIN"})

    def test_service_token_has_audience_and_cannot_open_a_user_session(self):
        token = issue_token("auth-service", "SERVICE", aud=["user-service"])
        self.assertEqual(claims_for(token, "user-service")["sub"], "auth-service")
        with self.assertRaises(jwt.InvalidTokenError):
            claims_for(token, "device-service")
        with self.assertRaises(jwt.InvalidTokenError):
            identity(token, {"ADMIN", "CLIENT"})
