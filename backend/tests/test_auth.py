STUDENT = {"full_name": "Test Student", "email": "Student@Example.com", "password": "password123"}


def register(client, **over):
    return client.post("/auth/register", json={**STUDENT, **over})


def login(client, email="student@example.com", password="password123"):
    return client.post("/auth/login", data={"username": email, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_success_hides_password(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "student@example.com" and body["role"] == "student"
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_email(client):
    register(client)
    assert register(client).status_code == 409


def test_register_rejects_short_password_and_bad_email(client):
    assert register(client, password="short").status_code == 422
    assert register(client, email="not-an-email").status_code == 422


def test_login_success_and_wrong_password(client):
    register(client)
    r = login(client)
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    assert login(client, password="wrongpass1").status_code == 401
    assert login(client, email="nobody@example.com").status_code == 401


def test_me_needs_token(client):
    assert client.get("/auth/me").status_code == 401
    register(client)
    token = login(client).json()["access_token"]
    r = client.get("/auth/me", headers=auth(token))
    assert r.status_code == 200 and r.json()["email"] == "student@example.com"


def test_fake_token_rejected(client):
    assert client.get("/auth/me", headers=auth("not.a.token")).status_code == 401


def test_student_cannot_use_admin_route_but_admin_can(client, make_admin):
    register(client)
    student_token = login(client).json()["access_token"]
    assert client.get("/admin/users", headers=auth(student_token)).status_code == 403

    email, pw = make_admin()
    admin_token = login(client, email, pw).json()["access_token"]
    r = client.get("/admin/users", headers=auth(admin_token))
    assert r.status_code == 200 and r.json()["total"] == 2 and len(r.json()["items"]) == 2


def test_registration_number_is_not_part_of_the_account(client):
    # An old client may still send the field; it is ignored and never returned.
    r = register(client, registration_number="F24-BSEEN-001")
    assert r.status_code == 201 and "registration_number" not in r.json()
    # ...and it can no longer be used to sign in.
    assert client.post("/auth/login", data={"username": "F24-BSEEN-001", "password": "password123"}).status_code == 401


def test_login_is_rate_limited_after_repeated_failures(client):
    register(client)
    for _ in range(5):
        assert login(client, password="wrong-password").status_code == 401
    r = login(client, password="wrong-password")
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    # Even the correct password is refused while blocked.
    assert login(client).status_code == 429
    # A different account is not affected.
    assert login(client, email="someone.else@example.com").status_code == 401


def test_successful_login_resets_failure_count(client):
    register(client)
    for _ in range(4):
        login(client, password="wrong-password")
    assert login(client).status_code == 200
    for _ in range(4):
        assert login(client, password="wrong-password").status_code == 401
    assert login(client).status_code == 200


def test_default_secret_key_is_refused_for_real_databases():
    import pytest
    from app.config import Settings

    # Build Settings in isolation from any local .env. The README tells you to run
    # `cp .env.example .env` before the tests, and .env.example ships a long placeholder
    # SECRET_KEY; without _env_file=None that value would override the dev default here and
    # the guard below would never trip. _env_file=None makes this test check the real
    # defaults regardless of a developer's .env.
    def make(**kw):
        return Settings(_env_file=None, **kw)

    with pytest.raises(ValueError):
        make(database_url="postgresql://u:p@host/db")
    with pytest.raises(ValueError):
        make(database_url="postgresql://u:p@host/db", secret_key="short")
    assert make(database_url="postgresql://u:p@host/db", secret_key="x" * 40).secret_key == "x" * 40
    assert make(database_url="sqlite:///./dev.db").database_url.startswith("sqlite")
