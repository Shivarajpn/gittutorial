import jwt

from app.config import settings

BASE = "/api/v1/auth"


def test_login_and_wrong_password(client, new_user):
    email = new_user()["email"]
    good = client.post(f"{BASE}/login", json={"email": email.upper(), "password": "correct horse"})
    assert good.status_code == 200
    for body in ({"email": email, "password": "wrong"}, {"email": "n@x.com", "password": "x"}):
        bad = client.post(f"{BASE}/login", json=body)
        assert (bad.status_code, bad.json()["detail"]) == (401, "invalid_credentials")


def test_register_rules(client, new_user):
    body = {"email": new_user()["email"], "password": "long enough", "name": "A", "is_adult": True}
    assert client.post(f"{BASE}/register", json=body).status_code == 409
    for change in ({"is_adult": False}, {"password": "short"}, {"password": "é" * 40},
                   {"native_language": "xx"}):
        response = client.post(f"{BASE}/register", json={**body, "email": "n@x.com", **change})
        assert response.status_code == 422, change


def test_refresh_token_works_once(client, new_user):
    token = {"refresh_token": new_user()["refresh_token"]}
    assert client.post(f"{BASE}/refresh", json=token).status_code == 200
    assert client.post(f"{BASE}/refresh", json=token).status_code == 401


def test_logout_revokes_refresh_token(client, new_user):
    token = {"refresh_token": new_user()["refresh_token"]}
    assert client.post(f"{BASE}/logout", json=token).status_code == 204
    assert client.post(f"{BASE}/refresh", json=token).status_code == 401


def test_bad_access_tokens(client):
    wrong_type = jwt.encode({"sub": "1", "exp": 9999999999, "type": "x"}, settings.SECRET_KEY)
    forged = jwt.encode({"sub": "1", "exp": 9999999999, "type": "access"}, "k" * 64)
    expired = jwt.encode({"sub": "1", "exp": 1, "type": "access"}, settings.SECRET_KEY)
    assert client.get(f"{BASE}/me").status_code == 401
    for token in (wrong_type, forged, expired, "junk"):
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get(f"{BASE}/me", headers=headers).status_code == 401


def test_update_and_delete_account(client, new_user):
    headers = new_user()["headers"]
    updated = client.put(f"{BASE}/me", headers=headers, json={"native_language": "kn"})
    assert updated.json()["native_language"] == "kn"
    assert updated.json()["name"] == "Asha"
    url = f"{BASE}/me/delete"
    assert client.post(url, headers=headers, json={"password": "no"}).status_code == 403
    assert client.post(url, headers=headers, json={"password": "correct horse"}).status_code == 204
    assert client.get(f"{BASE}/me", headers=headers).status_code == 401


def test_login_is_rate_limited(client):
    body = {"email": "no@example.com", "password": "x"}
    codes = [client.post(f"{BASE}/login", json=body).status_code for _ in range(21)]
    assert codes[-1] == 429
    assert 429 not in codes[:-1]
