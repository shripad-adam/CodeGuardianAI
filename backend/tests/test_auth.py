"""Integration tests for authentication endpoints."""
import pytest


def test_user_registration_and_login(client):
    # 1. Register a new user
    reg_payload = {
        "username": "codewarrior",
        "email": "warrior@example.com",
        "password": "StrongPassword123!",
        "full_name": "Code Warrior"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert "access_token" in data
    assert data["user"]["username"] == "codewarrior"
    assert data["user"]["email"] == "warrior@example.com"
    token = data["access_token"]

    # 2. Try registering duplicate email -> expect 409 Conflict
    dup_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_res.status_code == 409

    # 3. Login with email
    login_res = client.post("/api/v1/auth/login", json={
        "username_or_email": "warrior@example.com",
        "password": "StrongPassword123!"
    })
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # 4. Login with username
    login_user_res = client.post("/api/v1/auth/login", json={
        "username_or_email": "codewarrior",
        "password": "StrongPassword123!"
    })
    assert login_user_res.status_code == 200

    # 5. Login with invalid password -> expect 401 Unauthorized
    bad_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "codewarrior",
        "password": "WrongPassword!"
    })
    assert bad_login.status_code == 401

    # 6. Access protected /auth/me endpoint
    me_res = client.get("/api/v1/auth/me", headers={
        "Authorization": f"Bearer {token}"
    })
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "codewarrior"

    # 7. Access /auth/me without token -> expect 401
    unauth_res = client.get("/api/v1/auth/me")
    assert unauth_res.status_code == 401


def test_user_profile_update(client):
    # Register user
    reg_payload = {
        "username": "devtester",
        "email": "dev@tester.io",
        "password": "SecurePassword999!",
        "full_name": "Dev Tester"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    token = reg_res.json()["access_token"]

    # Update profile
    update_payload = {
        "full_name": "Senior Dev Tester",
        "settings": {
            "preferred_theme": "dark",
            "default_language": "javascript",
            "email_notifications": False
        }
    }
    update_res = client.put(
        "/api/v1/users/profile",
        json=update_payload,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert update_res.status_code == 200
    updated_data = update_res.json()
    assert updated_data["full_name"] == "Senior Dev Tester"
    assert updated_data["settings"]["default_language"] == "javascript"
    assert updated_data["settings"]["email_notifications"] is False


def test_change_password(client):
    reg_payload = {
        "username": "passchanger",
        "email": "pass@changer.io",
        "password": "OldPassword123!"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    token = reg_res.json()["access_token"]

    # Attempt change with wrong current password -> expect 422
    fail_res = client.post(
        "/api/v1/users/change-password",
        json={"current_password": "WrongPassword!", "new_password": "BrandNewPassword123!"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert fail_res.status_code == 422

    # Success change
    succ_res = client.post(
        "/api/v1/users/change-password",
        json={"current_password": "OldPassword123!", "new_password": "BrandNewPassword123!"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert succ_res.status_code == 200

    # Old password no longer works
    old_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "passchanger",
        "password": "OldPassword123!"
    })
    assert old_login.status_code == 401

    # New password works
    new_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "passchanger",
        "password": "BrandNewPassword123!"
    })
    assert new_login.status_code == 200
