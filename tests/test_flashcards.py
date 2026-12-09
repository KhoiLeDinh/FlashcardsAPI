def get_auth_headers(client, username="alice", password="SecretPassword123!"):
    client.post("/api/v1/register", json={"username": username, "password": password})
    token = client.post(
        "/api/v1/login", json={"username": username, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_flashcard_crud_and_filter(client):
    headers = get_auth_headers(client)

    # Create
    create_res = client.post(
        "/api/v1/flashcards",
        json={"subject": "python", "title": "List Comprehension", "content": "Concise list creation"},
        headers=headers,
    )
    assert create_res.status_code == 201
    card_id = create_res.json()["id"]

    # List & filter
    list_res = client.get(
        "/api/v1/flashcards",
        params={"subject": "python", "keyword": "Comprehension"},
        headers=headers,
    )
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # Update
    upd_res = client.put(
        f"/api/v1/flashcards/{card_id}",
        json={"subject": "python", "title": "List Comp", "content": "Updated content"},
        headers=headers,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["title"] == "List Comp"

    # Delete
    del_res = client.delete(f"/api/v1/flashcards/{card_id}", headers=headers)
    assert del_res.status_code == 204


def test_create_flashcard_idempotency_key(client):
    headers = get_auth_headers(client)
    headers["Idempotency-Key"] = "same-key-123"
    body = {"subject": "sql", "title": "Index", "content": "B-tree lookup"}

    r1 = client.post("/api/v1/flashcards", json=body, headers=headers)
    r2 = client.post("/api/v1/flashcards", json=body, headers=headers)

    assert r1.status_code == 201
    assert r2.status_code in (200, 201)
    assert r1.json()["id"] == r2.json()["id"]