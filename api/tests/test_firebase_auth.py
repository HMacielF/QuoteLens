import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from quotelens import firebase_auth

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def project(monkeypatch):
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "demo-project")
    monkeypatch.setattr(firebase_auth, "_signing_key", lambda token: KEY.public_key())


def header(key=KEY, **changes):
    now = int(time.time())
    claims = {"aud": "demo-project", "iss": "https://securetoken.google.com/demo-project",
              "sub": "abc123", "iat": now, "exp": now + 600, **changes}
    return "Bearer " + jwt.encode(claims, key, algorithm="RS256")


def test_valid_token_gives_a_prefixed_user_id():
    assert firebase_auth.firebase_user_id(header()) == "fb_abc123"


@pytest.mark.parametrize("bad", [
    dict(aud="another-project"), dict(iss="https://securetoken.google.com/another-project"),
    dict(exp=1), dict(sub=""), dict(sub="../x"), dict(key=OTHER),
])
def test_wrong_tokens_are_rejected(bad):
    assert firebase_auth.firebase_user_id(header(**bad)) is None


def test_junk_and_missing_setting_are_rejected(monkeypatch):
    for value in ("", "Bearer ", "Bearer junk", "Basic abc"):
        assert firebase_auth.firebase_user_id(value) is None
    monkeypatch.delenv("FIREBASE_PROJECT_ID")
    assert firebase_auth.firebase_user_id(header()) is None
