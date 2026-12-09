def test_register_and_login_flow(client):
    payload = {"username": "alice", "password": "SecretPassword123!"}

    reg_res = client.post("/api/v1/register", json=payload)
    assert reg_res.status_code == 201
    assert reg_res.json()["username"] == "alice"
    assert "password" not in reg_res.json()

    login_res = client.post("/api/v1/login", json=payload)
    assert login_res.status_code == 200
    data = login_res.json()
    assert "access_token" in data


def test_protected_route_rejects_missing_token(client):
    res = client.get("/api/v1/flashcards")
    assert res.status_code in (401, 403) 