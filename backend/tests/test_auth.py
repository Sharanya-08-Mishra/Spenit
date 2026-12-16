import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import SettingsError, Settings, settings
from app.core.security import hash_password, verify_password
from app.database.session import SessionLocal, init_db
from app.main import app
from app.models import User
from app.schemas.user import UserCreate
from app.services.auth import DuplicateUserError, register_user

API = "/api/v1"
PASSWORD = "Sup3rSecret"


@pytest.fixture(scope="module", autouse=True)
def _db():
    init_db()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


_counter = iter(range(10_000))


def _payload(**over):
    n = next(_counter)
    data = {"email": f"user{n}@woxsen.edu.in", "full_name": "Test User", "password": PASSWORD}
    data.update(over)
    return data


def _login(client, email, password=PASSWORD):
    return client.post(f"{API}/auth/login", json={"email": email, "password": password})


def _token(client):
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    return _login(client, p["email"]).json()["access_token"]


def _forge(sub, exp_delta=timedelta(minutes=5), key=None, **extra):
    now = datetime.now(timezone.utc)
    payload = {"sub": str(sub), "iat": now, "exp": now + exp_delta, "type": "access", **extra}
    return jwt.encode(payload, key or settings.secret_key, algorithm="HS256")


# ---------- registration ----------
def test_register_success_hides_password(client):
    p = _payload(email="  New.User@Woxsen.edu.in ", student_id="S100")
    res = client.post(f"{API}/auth/register", json=p)
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "new.user@woxsen.edu.in"
    assert body["student_id"] == "S100"
    assert "password" not in body and "hashed_password" not in body
    assert PASSWORD not in res.text


def test_password_stored_as_bcrypt_hash(client):
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=p["email"]).one()
        assert user.hashed_password != PASSWORD
        assert user.hashed_password.startswith("$2")
        assert verify_password(PASSWORD, user.hashed_password)


def test_hashes_use_random_salts():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_duplicate_email_conflict_case_insensitive(client):
    p = _payload()
    assert client.post(f"{API}/auth/register", json=p).status_code == 201
    res = client.post(f"{API}/auth/register", json={**p, "email": p["email"].upper()})
    assert res.status_code == 409
    assert "email" in res.json()["detail"]


def test_duplicate_student_id_conflict(client):
    assert client.post(f"{API}/auth/register", json=_payload(student_id="DUP1")).status_code == 201
    res = client.post(f"{API}/auth/register", json=_payload(student_id="DUP1"))
    assert res.status_code == 409
    assert "student ID" in res.json()["detail"]


def test_blank_student_id_allowed_multiple_times(client):
    for _ in range(2):
        assert client.post(f"{API}/auth/register", json=_payload(student_id="  ")).status_code == 201


@pytest.mark.parametrize(
    "override",
    [
        {"email": "not-an-email"},
        {"password": "short1"},
        {"password": "allletters"},
        {"password": "12345678"},
        {"password": "a1" * 40},
        {"full_name": "A"},
        {"full_name": " "},
    ],
)
def test_registration_validation_errors(client, override):
    assert client.post(f"{API}/auth/register", json=_payload(**override)).status_code == 422


def test_concurrent_duplicate_handled_by_unique_constraint():
    """Pre-check passes (race), DB unique constraint catches it -> DuplicateUserError."""
    data = UserCreate(**_payload())
    with SessionLocal() as db:
        existing = register_user(db, data)
    with SessionLocal() as db:
        with patch("app.services.auth.get_user_by_email", side_effect=[None, existing]):
            with pytest.raises(DuplicateUserError) as exc:
                register_user(db, data)
    assert exc.value.field == "email"


# ---------- login ----------
def test_login_success(client):
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    res = _login(client, p["email"].upper())
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer" and body["expires_in"] == 3600
    assert body["access_token"]


def test_login_wrong_password_and_unknown_email_look_identical(client):
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    bad_pw = _login(client, p["email"], "WrongPass1")
    unknown = _login(client, "nobody@woxsen.edu.in")
    assert bad_pw.status_code == unknown.status_code == 401
    assert bad_pw.json() == unknown.json() == {"detail": "Invalid email or password"}


def test_login_validation(client):
    assert client.post(f"{API}/auth/login", json={"email": "bad", "password": "x"}).status_code == 422


# ---------- protected profile / JWT ----------
def test_me_returns_profile(client):
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    token = _login(client, p["email"]).json()["access_token"]
    res = client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == p["email"]
    assert "hashed_password" not in res.json()


def test_me_requires_token(client):
    res = client.get(f"{API}/users/me")
    assert res.status_code == 401
    assert res.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header", ["Bearer garbage", "Basic abc", "Bearer "])
def test_me_rejects_malformed_tokens(client, header):
    assert client.get(f"{API}/users/me", headers={"Authorization": header}).status_code == 401


def test_me_rejects_expired_token(client):
    p = _payload()
    uid = client.post(f"{API}/auth/register", json=p).json()["id"]
    token = _forge(uid, exp_delta=timedelta(seconds=-10))
    assert client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_wrong_signature(client):
    p = _payload()
    uid = client.post(f"{API}/auth/register", json=p).json()["id"]
    token = _forge(uid, key="x" * 40)
    assert client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_alg_none_token(client):
    token = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, None, algorithm="none")
    assert client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_token_for_deleted_user(client):
    token = _forge(999_999)
    assert client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_non_access_token_type(client):
    p = _payload()
    uid = client.post(f"{API}/auth/register", json=p).json()["id"]
    token = _forge(uid, type="refresh")
    assert client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_no_secrets_in_logs(client, caplog):
    caplog.set_level(logging.DEBUG)
    p = _payload()
    client.post(f"{API}/auth/register", json=p)
    token = _login(client, p["email"]).json()["access_token"]
    client.get(f"{API}/users/me", headers={"Authorization": f"Bearer {token}"})
    assert PASSWORD not in caplog.text and token not in caplog.text


# ---------- configuration ----------
@pytest.mark.parametrize(
    "secret", ["", "change-me", "change-me-in-local-env", "replace-with-a-long-random-string", "short"]
)
def test_startup_rejects_placeholder_or_weak_secret(secret):
    s = Settings()
    s.secret_key = secret
    with pytest.raises(SettingsError):
        s.validate()


def test_startup_accepts_strong_secret():
    s = Settings()
    s.secret_key = "k" * 48
    s.validate()
