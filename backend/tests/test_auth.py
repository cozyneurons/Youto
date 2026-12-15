"""Auth endpoint tests using shared test fixtures."""


def test_signup_success(client):
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": "newuser@example.com",
            "password": "password123",
            "name": "Test User",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newuser@example.com"


def test_signup_duplicate_email(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    first = client.post("/api/auth/signup", json=payload)
    assert first.status_code == 200
    resp = client.post("/api/auth/signup", json=payload)
    assert resp.status_code == 400


def test_login_success(client):
    signup_resp = client.post(
        "/api/auth/signup", json={"email": "login@example.com", "password": "pass1234"}
    )
    assert signup_resp.status_code == 200
    resp = client.post(
        "/api/auth/login", json={"email": "login@example.com", "password": "pass1234"}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    signup_resp = client.post(
        "/api/auth/signup", json={"email": "wp@example.com", "password": "correct123"}
    )
    assert signup_resp.status_code == 200
    resp = client.post("/api/auth/login", json={"email": "wp@example.com", "password": "wrong999"})
    assert resp.status_code == 401


def test_password_helpers_handle_malformed_and_long_inputs():
    from app.services.auth_service import hash_password, verify_password

    long_pw = "a" * 100
    hashed = hash_password(long_pw)
    assert hashed.startswith("$2")
    assert verify_password(long_pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    assert verify_password("any", "not-a-valid-hash") is False
    assert verify_password("", hashed) is False
