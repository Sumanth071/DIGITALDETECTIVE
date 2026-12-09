def test_register_login_and_me(client):
    reg_res = client.post(
        "/api/auth/register",
        json={
            "email": "investigator@example.org",
            "full_name": "Jane Analyst",
            "password": "Password123",
            "organization": "OSINT Lab",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["access_token"]
    assert reg_data["user"]["email"] == "investigator@example.org"

    # Duplicate email fails cleanly
    dup_res = client.post(
        "/api/auth/register",
        json={
            "email": "investigator@example.org",
            "full_name": "Jane Analyst",
            "password": "Password123",
        },
    )
    assert dup_res.status_code == 409

    # Login succeeds
    login_res = client.post(
        "/api/auth/login",
        json={"email": "investigator@example.org", "password": "Password123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Protected /me endpoint
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["organization"] == "OSINT Lab"


def test_protected_route_requires_auth(client):
    res = client.get("/api/investigations")
    assert res.status_code == 401


def test_quick_demo_account_registration_and_login(client):
    reg_res = client.post(
        "/api/auth/register",
        json={
            "email": "demo@digitaldetective.org",
            "full_name": "Demo Investigator",
            "password": "DemoPass2026!",
            "organization": "Digital Detective Demo Lab",
        },
    )
    assert reg_res.status_code == 201
    login_res = client.post(
        "/api/auth/login",
        json={"email": "demo@digitaldetective.org", "password": "DemoPass2026!"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["email"] == "demo@digitaldetective.org"
