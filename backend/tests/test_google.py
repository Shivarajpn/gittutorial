import time
import uuid
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth import google
from app.config import settings

BASE = "/api/v1/auth"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def google_keys(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "talkmint-client")
    fake = SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=KEY.public_key())
    )
    monkeypatch.setattr(google, "_keys", fake)


def make_token(key=KEY, **changes) -> str:
    now = int(time.time())
    claims = {
        "iss": "https://accounts.google.com", "aud": "talkmint-client", "iat": now,
        "exp": now + 3600, "sub": uuid.uuid4().hex, "email": f"{uuid.uuid4().hex}@Example.com",
        "email_verified": True, "name": "Ravi", **changes,
    }
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, "RS256")


def sign_in(client, token, **extra):
    return client.post(f"{BASE}/google", json={"id_token": token, **extra})


def test_new_user_must_confirm_age_then_can_return(client):
    token = make_token(sub="returning", email="Ravi@Example.com")
    first = sign_in(client, token)
    assert (first.status_code, first.json()["detail"]) == (409, "signup_required")
    created = sign_in(client, token, is_adult=True, native_language="kn")
    assert created.status_code == 200
    headers = {"Authorization": f"Bearer {created.json()['access_token']}"}
    me = client.get(f"{BASE}/me", headers=headers).json()
    assert (me["email"], me["name"], me["native_language"], me["has_password"]) == (
        "ravi@example.com", "Ravi", "kn", False)
    # Google accounts are matched by ID, so a changed email still finds the same user.
    again = sign_in(client, make_token(sub="returning", email="new@example.com"))
    headers = {"Authorization": f"Bearer {again.json()['access_token']}"}
    assert client.get(f"{BASE}/me", headers=headers).json()["id"] == me["id"]
    # There is no password that opens a Google account.
    login = client.post(f"{BASE}/login", json={"email": "ravi@example.com", "password": ""})
    assert login.status_code == 401


@pytest.mark.parametrize("changes", [
    {"aud": "another-app"}, {"iss": "https://evil.example"}, {"exp": 1}, {"sub": None},
    {"email_verified": False}, {"email_verified": None}, {"email": None}, {"key": OTHER_KEY},
])
def test_bad_tokens_are_refused(client, changes):
    response = sign_in(client, make_token(**changes), is_adult=True)
    assert (response.status_code, response.json()["detail"]) == (401, "invalid_google_token")


def test_unsigned_and_wrong_algorithm_tokens_are_refused(client):
    claims = jwt.decode(make_token(), options={"verify_signature": False})
    for token in (jwt.encode(claims, None, "none"), jwt.encode(claims, "x" * 64, "HS256"), "junk"):
        assert sign_in(client, token, is_adult=True).status_code == 401


def test_password_account_is_not_linked(client, new_user):
    response = sign_in(client, make_token(email=new_user()["email"]), is_adult=True)
    assert (response.status_code, response.json()["detail"]) == (409, "use_password")


def test_delete_needs_the_same_google_account(client):
    tokens = sign_in(client, make_token(sub="leaving"), is_adult=True).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    url = f"{BASE}/me/delete"
    assert client.post(url, headers=headers, json={"password": "x"}).status_code == 401
    other = client.post(url, headers=headers, json={"id_token": make_token()})
    assert (other.status_code, other.json()["detail"]) == (403, "wrong_google_account")
    same = client.post(url, headers=headers, json={"id_token": make_token(sub="leaving")})
    assert same.status_code == 204
    assert client.get(f"{BASE}/me", headers=headers).status_code == 401


def test_google_unavailable(client, monkeypatch):
    def offline(token):
        raise jwt.PyJWKClientConnectionError("offline")

    monkeypatch.setattr(google._keys, "get_signing_key_from_jwt", offline)
    assert sign_in(client, make_token()).status_code == 503
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    assert sign_in(client, make_token()).status_code == 503
