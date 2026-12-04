"""Verify a Firebase Authentication ID token. Firebase holds the accounts and passwords;
QuoteLens only checks the signed token and uses its user id.

Off unless the FIREBASE_PROJECT_ID setting exists. The project id is public, not a secret.
"""
from __future__ import annotations

import logging
import os

import jwt

KEYS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
_keys = jwt.PyJWKClient(KEYS_URL, cache_keys=True, lifespan=3600, timeout=10)


def _signing_key(token: str):
    return _keys.get_signing_key_from_jwt(token).key


def firebase_user_id(authorization: str) -> str | None:
    """The user id for a valid 'Bearer <ID token>' header, otherwise None."""
    project = os.environ.get("FIREBASE_PROJECT_ID", "")
    scheme, _, token = authorization.partition(" ")
    if not project or scheme.lower() != "bearer" or not token:
        return None
    try:
        claims = jwt.decode(
            token, _signing_key(token), algorithms=["RS256"], audience=project,
            issuer=f"https://securetoken.google.com/{project}",
            options={"require": ["exp", "iat", "aud", "iss", "sub"]},
        )
    except jwt.PyJWTError as error:
        logging.warning("Rejected a sign-in token: %s", type(error).__name__)
        return None
    subject = claims["sub"]
    # The prefix keeps these apart from other kinds of user id in Cosmos and Blob paths.
    return f"fb_{subject}" if isinstance(subject, str) and subject.isalnum() else None
