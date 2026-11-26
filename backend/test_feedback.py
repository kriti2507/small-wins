"""POST /api/feedback: the in-app Feedback button."""

import psycopg

import app as app_module


def rows(test_db):
    with psycopg.connect(test_db) as conn:
        return conn.execute(
            "select user_id, message, page, user_agent from feedback order by id"
        ).fetchall()


def test_saves_message_with_page_and_user_agent(client, test_db):
    res = client.post(
        "/api/feedback",
        json={"message": "  Love it, but logging on my phone is fiddly.  ", "page": "/topic/workout"},
        headers={"User-Agent": "TestBrowser/1.0"},
    )
    assert res.status_code == 201
    assert res.get_json() == {"ok": True}
    [(user_id, message, page, ua)] = rows(test_db)
    assert message == "Love it, but logging on my phone is fiddly."
    assert page == "/topic/workout"
    assert ua == "TestBrowser/1.0"
    assert user_id == client.get("/api/auth/me").get_json()["user"]["id"]


def test_page_is_optional(client, test_db):
    assert client.post("/api/feedback", json={"message": "hi"}).status_code == 201
    assert rows(test_db)[0][2] is None


def test_rejects_empty_or_missing_message(client, test_db):
    for body in ({}, {"message": ""}, {"message": "   "}, {"message": 42}, ["x"]):
        res = client.post("/api/feedback", json=body)
        assert res.status_code == 400, body
    assert client.post("/api/feedback", data="not json").status_code == 400
    assert rows(test_db) == []


def test_rejects_overlong_message(client, test_db):
    too_long = "x" * (app_module.MAX_FEEDBACK_CHARS + 1)
    assert client.post("/api/feedback", json={"message": too_long}).status_code == 400
    ok = "x" * app_module.MAX_FEEDBACK_CHARS
    assert client.post("/api/feedback", json={"message": ok}).status_code == 201


def test_truncates_long_page(client, test_db):
    client.post("/api/feedback", json={"message": "hi", "page": "/" + "p" * 500})
    assert len(rows(test_db)[0][2]) == app_module.MAX_FEEDBACK_PAGE_CHARS


def test_needs_sign_in(db_anon_client, test_db):
    assert db_anon_client.post("/api/feedback", json={"message": "hi"}).status_code == 401
    assert rows(test_db) == []


def test_daily_cap(client, test_db, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_FEEDBACK_PER_DAY", 2)
    assert client.post("/api/feedback", json={"message": "1"}).status_code == 201
    assert client.post("/api/feedback", json={"message": "2"}).status_code == 201
    assert client.post("/api/feedback", json={"message": "3"}).status_code == 429
    assert len(rows(test_db)) == 2


def test_cap_is_per_person(client, second_client, test_db, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_FEEDBACK_PER_DAY", 1)
    assert client.post("/api/feedback", json={"message": "mine"}).status_code == 201
    assert second_client.post("/api/feedback", json={"message": "theirs"}).status_code == 201


def test_stale_session_after_account_deleted(client, test_db):
    user_id = client.get("/api/auth/me").get_json()["user"]["id"]
    with psycopg.connect(test_db, autocommit=True) as conn:
        conn.execute("delete from users where id=%s", (user_id,))
    assert client.post("/api/feedback", json={"message": "hi"}).status_code == 401


def test_deleting_account_deletes_feedback(client, test_db):
    client.post("/api/feedback", json={"message": "hi"})
    assert client.delete("/api/account").status_code == 200
    assert rows(test_db) == []


def test_connected_app_cannot_send(test_db, anon_client):
    from conftest import make_grant, make_user
    uid = make_user("sub-mcp", "mcp@example.com")
    _, credential = make_grant(uid)
    res = anon_client.post(
        "/api/feedback", json={"message": "hi"},
        headers={"Authorization": f"Bearer {credential}"},
    )
    assert res.status_code == 401
    assert rows(test_db) == []
