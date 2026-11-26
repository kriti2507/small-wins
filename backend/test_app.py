import urllib.error
from io import BytesIO

import pytest

import app as app_module


DOC = {
    "type": "doc",
    "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": "hi"}]},
        {"type": "figure", "attrs": {"src": "/api/uploads/a.jpg", "width": "wide"},
         "content": [{"type": "text", "text": "a caption"}]},
    ],
}


def make_entry(client):
    res = client.post("/api/topics/workout/entries", json={"date": "2026-07-09", "title": "Run"})
    assert res.status_code == 201
    return res.get_json()["id"]


def _set_storage_env(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "svc")
    monkeypatch.setenv("SUPABASE_BUCKET", "uploads")


def my_id(client):
    return client.get("/api/auth/me").get_json()["user"]["id"]


def image_url(client, name):
    return f"/api/images/users/{my_id(client)}/{name}"


# --- Entry body / fields ----------------------------------------------------

def test_patch_body_round_trip(client):
    entry_id = make_entry(client)
    res = client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})
    assert res.status_code == 200
    res = client.get(f"/api/topics/workout/entries/{entry_id}")
    assert res.get_json()["body"] == DOC


def test_patch_accepts_empty_doc(client):
    entry_id = make_entry(client)
    res = client.patch(
        f"/api/topics/workout/entries/{entry_id}",
        json={"body": {"type": "doc", "content": []}},
    )
    assert res.status_code == 200


def test_patch_rejects_non_doc_bodies(client):
    entry_id = make_entry(client)
    bad_bodies = [
        [], [{"type": "text", "text": "old"}], "hello", 42,
        {"type": "paragraph"}, {"type": "doc", "content": "nope"},
    ]
    for bad in bad_bodies:
        res = client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": bad})
        assert res.status_code == 400, f"accepted invalid body: {bad!r}"


def test_patch_rejects_oversized_body(client):
    entry_id = make_entry(client)
    big = {"type": "doc", "content": [{"type": "paragraph",
           "content": [{"type": "text", "text": "x" * 1_100_000}]}]}
    res = client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": big})
    assert res.status_code == 400


def test_patch_updates_text_and_number_fields(client):
    entry_id = make_entry(client)
    res = client.patch(
        f"/api/topics/workout/entries/{entry_id}",
        json={"title": "Morning run", "duration": "42.5"},
    )
    assert res.status_code == 200
    entry = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert entry["title"] == "Morning run"
    assert entry["duration"] == 42.5


def test_patch_updates_date_and_image(client):
    entry_id = make_entry(client)
    client.patch(
        f"/api/topics/workout/entries/{entry_id}",
        json={"date": "2026-07-13", "image": "https://cdn/x.jpg"},
    )
    entry = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert entry["date"] == "2026-07-13"
    assert entry["image"] == "https://cdn/x.jpg"


def test_patch_coerces_pace_and_blanks_to_none(client):
    client.post("/api/topics", json={"name": "Runs", "fields": [
        {"label": "Pace", "type": "pace", "direction": "lower"},
        {"label": "Distance", "type": "number", "direction": "higher"},
    ]})
    entry_id = client.post("/api/topics/runs/entries", json={}).get_json()["id"]
    client.patch(f"/api/topics/runs/entries/{entry_id}", json={"pace": 315})
    client.patch(f"/api/topics/runs/entries/{entry_id}", json={"distance": ""})
    entry = client.get(f"/api/topics/runs/entries/{entry_id}").get_json()
    assert entry["pace"] == 315.0
    assert entry["distance"] is None


def test_patch_ignores_unknown_keys(client):
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"bogus": "x", "id": 999})
    entry = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert "bogus" not in entry
    assert entry["id"] == entry_id


def test_patch_updates_fields_and_body_together(client):
    entry_id = make_entry(client)
    res = client.patch(
        f"/api/topics/workout/entries/{entry_id}",
        json={"title": "Combined", "body": DOC},
    )
    assert res.status_code == 200
    entry = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert entry["title"] == "Combined"
    assert entry["body"] == DOC


def test_api_responses_hide_the_post_reference(client):
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})
    single = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert single["body"] == DOC
    assert "post" not in single
    listed = client.get("/api/topics/workout/entries").get_json()
    entry = next(e for e in listed if e["id"] == entry_id)
    assert entry["body"] == DOC
    assert "post" not in entry


def test_repeated_saves_keep_latest_body(client):
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})
    doc2 = {"type": "doc", "content": [{"type": "paragraph",
            "content": [{"type": "text", "text": "edited"}]}]}
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": doc2})
    assert client.get(f"/api/topics/workout/entries/{entry_id}").get_json()["body"] == doc2


def test_entry_without_post_has_no_body(client):
    entry_id = make_entry(client)
    single = client.get(f"/api/topics/workout/entries/{entry_id}")
    assert single.status_code == 200
    assert "body" not in single.get_json()


def test_new_entry_can_carry_its_post_body(client):
    res = client.post("/api/topics/workout/entries", json={"date": "2026-07-09", "title": "Run", "body": DOC})
    assert res.status_code == 201
    assert res.get_json()["body"] == DOC
    single = client.get(f"/api/topics/workout/entries/{res.get_json()['id']}")
    assert single.get_json()["body"] == DOC


def test_new_entry_with_a_bad_body_is_not_saved(client):
    res = client.post("/api/topics/workout/entries", json={"date": "2026-07-09", "title": "Run", "body": "x"})
    assert res.status_code == 400
    assert client.get("/api/topics/workout/entries").get_json() == []


def test_unknown_topic_and_entry_404(client):
    assert client.get("/api/topics/nope/entries").status_code == 404
    assert client.get("/api/topics/workout/entries/999").status_code == 404


# --- image_urls_in -----------------------------------------------------------

def test_image_urls_in_handles_none_doc():
    assert app_module.image_urls_in(None) == set()


def test_image_urls_in_returns_empty_for_doc_without_figures():
    doc = {"type": "doc", "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": "hi"}]},
    ]}
    assert app_module.image_urls_in(doc) == set()


def test_image_urls_in_finds_top_level_and_nested_figures():
    doc = {
        "type": "doc",
        "content": [
            {"type": "figure", "attrs": {"src": "https://x/top.jpg"}, "content": []},
            {"type": "blockquote", "content": [
                {"type": "figure", "attrs": {"src": "https://x/quoted.jpg"}, "content": []},
            ]},
            {"type": "bulletList", "content": [
                {"type": "listItem", "content": [
                    {"type": "paragraph", "content": [{"type": "text", "text": "hi"}]},
                    {"type": "figure", "attrs": {"src": "https://x/listed.jpg"}, "content": []},
                ]},
            ]},
        ],
    }
    assert app_module.image_urls_in(doc) == {
        "https://x/top.jpg", "https://x/quoted.jpg", "https://x/listed.jpg",
    }


def test_image_urls_in_ignores_missing_or_null_src():
    doc = {"type": "doc", "content": [
        {"type": "figure", "content": []},               # no attrs at all
        {"type": "figure", "attrs": {}, "content": []},   # attrs without src
        {"type": "figure", "attrs": {"src": None}, "content": []},
    ]}
    assert app_module.image_urls_in(doc) == set()


def test_image_urls_in_tolerates_missing_or_malformed_content():
    doc = {"type": "doc", "content": [
        {"type": "paragraph"},  # no "content" key at all
        {"type": "figure", "attrs": {"src": "https://x/ok.jpg"}, "content": "not-a-list"},
    ]}
    assert app_module.image_urls_in(doc) == {"https://x/ok.jpg"}


# --- Delete entry -------------------------------------------------------------

def test_delete_entry_removes_it(client):
    entry_id = make_entry(client)
    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200
    assert res.get_json() == {"ok": True}
    assert client.get(f"/api/topics/workout/entries/{entry_id}").status_code == 404


def test_delete_entry_cascades_the_post_body(client):
    import db
    with client.session_transaction() as s:
        uid = s["user_id"]
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})
    assert db.load_post(uid, "workout", entry_id) == DOC

    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200

    # Querying the posts table directly (rather than just re-GETting the
    # entry) proves the FK cascade actually ran the delete, not merely that
    # the entries row is gone.
    assert db.load_post(uid, "workout", entry_id) is None


def test_delete_entry_unknown_topic_404(client):
    res = client.delete("/api/topics/nope/entries/1")
    assert res.status_code == 404
    assert res.get_json()["error"] == "Unknown topic."


def test_delete_entry_unknown_entry_404(client):
    res = client.delete("/api/topics/workout/entries/999")
    assert res.status_code == 404
    assert res.get_json()["error"] == "Unknown entry."


def test_delete_entry_deletes_hero_and_body_images_and_their_thumbnails(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))
    uid = my_id(client)

    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": image_url(client, "hero.jpg")})
    doc = {"type": "doc", "content": [
        {"type": "figure", "attrs": {"src": image_url(client, "body.jpg")}, "content": []},
    ]}
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": doc})

    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200
    assert set(deleted) == {
        f"users/{uid}/hero.jpg", f"users/{uid}/hero.thumb",
        f"users/{uid}/body.jpg", f"users/{uid}/body.thumb",
    }


def test_delete_entry_tolerates_a_missing_thumbnail(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []

    def delete(name):
        if name.endswith(".thumb"):
            raise app_module.storage.NotFound(name)
        deleted.append(name)
    monkeypatch.setattr(app_module.storage, "delete_object", delete)
    warnings = []
    monkeypatch.setattr(app_module.app.logger, "warning", lambda *a: warnings.append(a))

    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": image_url(client, "a.gif")})

    assert client.delete(f"/api/topics/workout/entries/{entry_id}").status_code == 200
    assert deleted == [f"users/{my_id(client)}/a.gif"]
    assert warnings == []  # a GIF has no thumbnail; that's not a failure


def test_delete_entry_still_deletes_the_thumbnail_when_the_main_image_is_already_gone(
    client, monkeypatch
):
    _set_storage_env(monkeypatch)
    deleted = []

    def delete(name):
        if name.endswith(".thumb"):
            deleted.append(name)
            return
        raise app_module.storage.NotFound(name)
    monkeypatch.setattr(app_module.storage, "delete_object", delete)
    warnings = []
    monkeypatch.setattr(app_module.app.logger, "warning", lambda *a: warnings.append(a))

    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": image_url(client, "a.jpg")})

    assert client.delete(f"/api/topics/workout/entries/{entry_id}").status_code == 200
    assert deleted == [f"users/{my_id(client)}/a.thumb"]
    assert warnings == []  # the main image being gone already isn't a failure


def test_delete_entry_logs_once_when_only_the_thumbnail_delete_fails(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []

    def delete(name):
        if name.endswith(".thumb"):
            raise RuntimeError("storage down")
        deleted.append(name)
    monkeypatch.setattr(app_module.storage, "delete_object", delete)
    warnings = []
    monkeypatch.setattr(app_module.app.logger, "warning", lambda *a: warnings.append(a))

    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": image_url(client, "a.jpg")})

    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200
    assert deleted == [f"users/{my_id(client)}/a.jpg"]
    assert len(warnings) == 1


def test_delete_entry_keeps_image_still_referenced_by_another_entry(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))

    shared_url = image_url(client, "shared.jpg")
    entry1 = make_entry(client)
    entry2 = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry1}", json={"image": shared_url})
    client.patch(f"/api/topics/workout/entries/{entry2}", json={"image": shared_url})

    res = client.delete(f"/api/topics/workout/entries/{entry1}")
    assert res.status_code == 200
    assert deleted == []

    # the surviving entry can still be fetched with its image intact
    assert client.get(f"/api/topics/workout/entries/{entry2}").get_json()["image"] == shared_url


def test_delete_entry_keeps_figure_copied_into_another_post(client, monkeypatch):
    # TipTap lets you copy a figure node between posts, duplicating its src.
    # A hero-image share alone (as in the test above) only exercises
    # db.all_entry_images(user_id); this pins the in-body half of
    # referenced_image_urls(user_id), across two different topics to also
    # cover the cross-topic union.
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))

    res = client.post("/api/topics", json={"name": "Books"})
    assert res.status_code == 201

    shared_url = image_url(client, "copied.jpg")
    doc = {"type": "doc", "content": [
        {"type": "figure", "attrs": {"src": shared_url}, "content": []},
    ]}
    entry1 = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry1}", json={"body": doc})
    entry2_res = client.post("/api/topics/books/entries", json={"date": "2026-07-09"})
    assert entry2_res.status_code == 201
    entry2 = entry2_res.get_json()["id"]
    client.patch(f"/api/topics/books/entries/{entry2}", json={"body": doc})

    res = client.delete(f"/api/topics/workout/entries/{entry1}")
    assert res.status_code == 200
    assert deleted == []

    # the surviving post in the other topic still resolves the shared figure
    survivor = client.get(f"/api/topics/books/entries/{entry2}").get_json()
    assert survivor["body"] == doc


def test_delete_entry_skips_externally_hosted_image(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))

    entry_id = make_entry(client)
    external_url = "https://example.com/random/photo.jpg"
    doc = {"type": "doc", "content": [
        {"type": "figure", "attrs": {"src": external_url}, "content": []},
    ]}
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": doc})

    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200
    assert deleted == []


def test_delete_entry_leaves_old_public_urls_alone(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))

    entry_id = make_entry(client)
    old = "https://proj.supabase.co/storage/v1/object/public/uploads/old.jpg"
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": old})

    assert client.delete(f"/api/topics/workout/entries/{entry_id}").status_code == 200
    assert deleted == []


def test_delete_entry_storage_failure_still_returns_200(client, monkeypatch):
    _set_storage_env(monkeypatch)

    def boom(name):
        raise RuntimeError("storage down")

    monkeypatch.setattr(app_module.storage, "delete_object", boom)

    entry_id = make_entry(client)
    hero_url = image_url(client, "hero.jpg")
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": hero_url})

    res = client.delete(f"/api/topics/workout/entries/{entry_id}")
    assert res.status_code == 200
    assert res.get_json() == {"ok": True}


# --- Topics -----------------------------------------------------------------

def test_add_topic_appends_and_is_listed(client):
    res = client.post("/api/topics", json={
        "name": "Books", "color": "red", "layout": "photo-top",
        "fields": [{"label": "Author", "type": "text", "direction": "none"}],
    })
    assert res.status_code == 201
    slugs = [t["slug"] for t in client.get("/api/topics").get_json()]
    assert slugs == ["workout", "journal", "books"]


def test_add_duplicate_topic_conflicts(client):
    client.post("/api/topics", json={"name": "Books"})
    res = client.post("/api/topics", json={"name": "Books"})
    assert res.status_code == 409


def test_add_topic_refuses_once_the_topic_limit_is_reached(client, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_TOPICS_PER_USER", 3)  # the two defaults + one more
    assert client.post("/api/topics", json={"name": "Books"}).status_code == 201

    res = client.post("/api/topics", json={"name": "Films"})

    assert res.status_code == 403
    assert res.get_json()["error"] == "You've reached the limit of 3 topics."
    assert [t["slug"] for t in client.get("/api/topics").get_json()] == ["workout", "journal", "books"]


def test_add_topic_rejects_an_oversized_topic(client):
    res = client.post("/api/topics", json={
        "name": "Books", "fields": [{"label": "x" * 25_000, "type": "text"}],
    })
    assert res.status_code == 400
    assert [t["slug"] for t in client.get("/api/topics").get_json()] == ["workout", "journal"]


def test_add_topic_fields_go_through_merge_fields_for_key_dedup(client):
    res = client.post("/api/topics", json={"name": "Books", "fields": [
        {"label": "Sets", "type": "number", "direction": "higher"},
        {"label": "sets", "type": "number", "direction": "higher"},
    ]})
    assert res.status_code == 201
    assert [f["key"] for f in res.get_json()["fields"]] == ["sets", "sets_2"]


def test_add_topic_field_avoids_a_reserved_entry_key(client):
    res = client.post("/api/topics", json={
        "name": "Books", "fields": [{"label": "Date", "type": "text"}],
    })
    assert res.status_code == 201
    assert res.get_json()["fields"][0]["key"] == "date_2"


def test_add_topic_rejects_an_invalid_field_type(client):
    res = client.post("/api/topics", json={
        "name": "Books", "fields": [{"label": "X", "type": "date"}],
    })
    assert res.status_code == 400
    assert [t["slug"] for t in client.get("/api/topics").get_json()] == ["workout", "journal"]


def test_add_entry_refuses_once_the_entry_limit_is_reached(client, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_ENTRIES_PER_USER", 2)
    client.post("/api/topics", json={"name": "Books"})
    make_entry(client)
    # The limit counts entries across every topic, not per topic.
    assert client.post("/api/topics/books/entries", json={}).status_code == 201

    res = client.post("/api/topics/workout/entries", json={"title": "Third"})

    assert res.status_code == 403
    assert res.get_json()["error"] == "You've reached the limit of 2 entries."
    assert len(client.get("/api/topics/workout/entries").get_json()) == 1


def test_add_and_patch_entry_reject_oversized_field_values(client):
    big = "x" * 110_000
    res = client.post("/api/topics/workout/entries", json={"title": big})
    assert res.status_code == 400
    assert client.get("/api/topics/workout/entries").get_json() == []

    entry_id = make_entry(client)
    res = client.patch(f"/api/topics/workout/entries/{entry_id}", json={"title": big})
    assert res.status_code == 400
    assert client.get(f"/api/topics/workout/entries/{entry_id}").get_json()["title"] == "Run"


def test_set_topic_layout(client):
    res = client.patch("/api/topics/workout", json={"layout": "thumbnail"})
    assert res.status_code == 200
    assert res.get_json()["layout"] == "thumbnail"


def test_topic_without_photos_is_the_text_layout(client):
    res = client.post("/api/topics", json={"name": "Gratitude", "color": "rose", "layout": "text", "fields": []})
    assert res.status_code == 201
    assert res.get_json()["layout"] == "text"
    # Photos can be turned off and back on for an existing topic.
    assert client.patch("/api/topics/workout", json={"layout": "text"}).get_json()["layout"] == "text"
    assert client.patch("/api/topics/workout", json={"layout": "photo-top"}).get_json()["layout"] == "photo-top"


def test_turning_photos_off_keeps_existing_photos(client):
    res = client.post("/api/topics/workout/entries", json={"date": "2026-11-26", "title": "Run", "image": "/api/images/users/1/a.jpg"})
    entry_id = res.get_json()["id"]
    client.patch("/api/topics/workout", json={"layout": "text"})
    assert client.get(f"/api/topics/workout/entries/{entry_id}").get_json()["image"] == "/api/images/users/1/a.jpg"


def test_rejects_unknown_layout(client):
    assert client.patch("/api/topics/workout", json={"layout": "polaroid"}).status_code == 400


def test_edit_topic_name_and_color_keeps_the_slug(client):
    entry_id = make_entry(client)
    res = client.patch("/api/topics/workout", json={"name": " Jogs ", "color": "blue"})
    assert res.status_code == 200
    body = res.get_json()
    assert (body["slug"], body["name"], body["color"]) == ("workout", "Jogs", "blue")
    assert client.get(f"/api/topics/workout/entries/{entry_id}").status_code == 200


def test_edit_topic_rejects_bad_values(client):
    client.post("/api/topics", json={"name": "Books"})
    assert client.patch("/api/topics/workout", json={"name": "  "}).status_code == 400
    assert client.patch("/api/topics/workout", json={"color": "nope"}).status_code == 400
    assert client.patch("/api/topics/workout", json={"name": "books"}).status_code == 409
    assert client.patch("/api/topics/nope", json={"name": "X"}).status_code == 404
    # Re-saving a topic under its own name is fine.
    assert client.patch("/api/topics/workout", json={"name": "Runs"}).status_code == 200


def test_delete_topic_removes_it_and_its_entries(client):
    import db
    client.post("/api/topics", json={"name": "Books"})
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})

    res = client.delete("/api/topics/workout")

    assert res.status_code == 200
    assert [t["slug"] for t in client.get("/api/topics").get_json()] == ["journal", "books"]
    assert db.load_entries(my_id(client), "workout") == []
    assert db.load_post(my_id(client), "workout", entry_id) is None


def test_delete_topic_refuses_the_last_one(client):
    assert client.delete("/api/topics/journal").status_code == 200
    res = client.delete("/api/topics/workout")
    assert res.status_code == 400
    assert [t["slug"] for t in client.get("/api/topics").get_json()] == ["workout"]


def test_delete_topic_unknown_404(client):
    assert client.delete("/api/topics/nope").status_code == 404


def test_delete_topic_deletes_its_images_but_not_shared_ones(client, monkeypatch):
    _set_storage_env(monkeypatch)
    deleted = []
    monkeypatch.setattr(app_module.storage, "delete_object", lambda name: deleted.append(name))
    uid = my_id(client)
    client.post("/api/topics", json={"name": "Books"})

    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"image": image_url(client, "hero.jpg")})
    doc = {"type": "doc", "content": [
        {"type": "figure", "attrs": {"src": image_url(client, "shared.jpg")}, "content": []},
    ]}
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": doc})
    book = client.post("/api/topics/books/entries", json={"date": "2026-07-09"}).get_json()["id"]
    client.patch(f"/api/topics/books/entries/{book}", json={"image": image_url(client, "shared.jpg")})

    assert client.delete("/api/topics/workout").status_code == 200
    assert set(deleted) == {f"users/{uid}/hero.jpg", f"users/{uid}/hero.thumb"}


# --- Uploads ----------------------------------------------------------------

def sign_ok(monkeypatch, seen=None):
    """Stub the Supabase signing call, recording the key it was asked to sign."""
    _set_storage_env(monkeypatch)

    def fake(name, expires_in=None):
        if seen is not None:
            seen.append(name)
        return f"https://proj.supabase.co/storage/v1/object/upload/sign/uploads/{name}?token=t"
    monkeypatch.setattr(app_module.storage, "signed_upload_url", fake)
    monkeypatch.setattr(app_module.storage, "count_user_images", lambda user_id, stop_at: 0)


def test_sign_upload_mints_a_key_under_the_users_prefix(no_db_client, monkeypatch):
    keys = []
    sign_ok(monkeypatch, keys)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "png"})

    assert res.status_code == 201
    body = res.get_json()
    assert len(keys) == 1
    assert keys[0].startswith("users/1/") and keys[0].endswith(".png")
    assert body["upload_url"].endswith(f"/{keys[0]}?token=t")
    # The DB stores the app path, never a Supabase URL.
    assert body["url"] == f"/api/images/{keys[0]}"
    assert "thumb_upload_url" not in body


def test_sign_upload_adds_a_thumbnail_url_when_asked(no_db_client, monkeypatch):
    keys = []
    sign_ok(monkeypatch, keys)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "jpg", "thumb": True})

    assert res.status_code == 201
    body = res.get_json()
    full, thumb = keys
    assert thumb == full[: -len(".jpg")] + ".thumb"
    assert body["thumb_upload_url"].endswith(f"/{thumb}?token=t")
    assert body["url"] == f"/api/images/{full}"


@pytest.mark.parametrize("thumb", ["true", 1])
def test_sign_upload_requires_the_literal_true_for_thumb(no_db_client, monkeypatch, thumb):
    keys = []
    sign_ok(monkeypatch, keys)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "png", "thumb": thumb})

    assert res.status_code == 201
    assert "thumb_upload_url" not in res.get_json()


def test_sign_upload_reports_thumbnail_signing_failure_as_json_502(no_db_client, monkeypatch):
    _set_storage_env(monkeypatch)

    def fake(name, expires_in=None):
        if name.endswith(".thumb"):
            raise urllib.error.HTTPError("u", 500, "err", {}, BytesIO(b"down"))
        return f"https://proj.supabase.co/storage/v1/object/upload/sign/uploads/{name}?token=t"
    monkeypatch.setattr(app_module.storage, "signed_upload_url", fake)
    monkeypatch.setattr(app_module.storage, "count_user_images", lambda user_id, stop_at: 0)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "jpg", "thumb": True})

    assert res.status_code == 502
    assert res.get_json()["error"]


def test_sign_upload_refuses_once_the_image_limit_is_reached(no_db_client, monkeypatch):
    keys, counted = [], []
    sign_ok(monkeypatch, keys)

    def full(user_id, stop_at):
        counted.append((user_id, stop_at))
        return stop_at
    monkeypatch.setattr(app_module.storage, "count_user_images", full)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "png"})

    assert res.status_code == 403
    assert res.get_json()["error"] == "You've reached the limit of 2,000 images."
    assert counted == [(1, app_module.MAX_IMAGES_PER_USER)]
    assert keys == []  # nothing signed


def test_sign_upload_reports_a_failed_image_count_as_json_502(no_db_client, monkeypatch):
    keys = []
    sign_ok(monkeypatch, keys)

    def boom(user_id, stop_at):
        raise urllib.error.HTTPError("u", 500, "err", {}, BytesIO(b"down"))
    monkeypatch.setattr(app_module.storage, "count_user_images", boom)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "png"})

    assert res.status_code == 502
    assert res.get_json()["error"]
    assert keys == []


def test_sign_upload_ignores_a_client_supplied_key(no_db_client, monkeypatch):
    keys = []
    sign_ok(monkeypatch, keys)

    res = no_db_client.post("/api/uploads/sign",
                            json={"ext": "png", "name": "../../etc/passwd"})

    assert res.status_code == 201
    assert ".." not in keys[0]
    # Whatever we mint must be readable and deletable by its owner.
    assert app_module.storage.user_key(keys[0], 1) == keys[0]


# --- Reading images -----------------------------------------------------------

def read_ok(monkeypatch, seen, missing=()):
    """Stub Supabase's read signing; keys in `missing` don't exist."""
    _set_storage_env(monkeypatch)

    def fake(name, expires_in):
        seen.append((name, expires_in))
        if name in missing:
            raise app_module.storage.NotFound(name)
        return f"https://proj.supabase.co/storage/v1/object/sign/uploads/{name}?token=t"
    monkeypatch.setattr(app_module.storage, "signed_read_url", fake)


def test_read_image_redirects_to_a_signed_url(no_db_client, monkeypatch):
    seen = []
    read_ok(monkeypatch, seen)

    res = no_db_client.get("/api/images/users/1/abc.jpg")

    assert res.status_code == 302
    assert res.headers["Location"] == (
        "https://proj.supabase.co/storage/v1/object/sign/uploads/users/1/abc.jpg?token=t")
    # Shorter than the signature's hour, so a cached redirect is never stale.
    assert res.headers["Cache-Control"] == "private, max-age=3000"
    assert seen == [("users/1/abc.jpg", 3600)]


def test_read_image_thumb_signs_the_thumbnail(no_db_client, monkeypatch):
    seen = []
    read_ok(monkeypatch, seen)

    res = no_db_client.get("/api/images/users/1/abc.jpg?size=thumb")

    assert res.status_code == 302
    assert res.headers["Location"].endswith("/users/1/abc.thumb?token=t")
    assert seen == [("users/1/abc.thumb", 3600)]


def test_read_image_thumb_falls_back_to_the_full_image(no_db_client, monkeypatch):
    seen = []
    read_ok(monkeypatch, seen, missing={"users/1/abc.thumb"})

    res = no_db_client.get("/api/images/users/1/abc.gif?size=thumb")

    assert res.status_code == 302
    assert res.headers["Location"].endswith("/users/1/abc.gif?token=t")
    assert seen == [("users/1/abc.thumb", 3600), ("users/1/abc.gif", 3600)]


def test_read_image_thumb_404s_when_both_are_missing(no_db_client, monkeypatch):
    seen = []
    read_ok(monkeypatch, seen, missing={"users/1/abc.thumb", "users/1/abc.gif"})

    res = no_db_client.get("/api/images/users/1/abc.gif?size=thumb")

    assert res.status_code == 404


def test_read_image_thumb_signing_failure_skips_the_full_image(no_db_client, monkeypatch):
    _set_storage_env(monkeypatch)
    seen = []

    def fake(name, expires_in):
        seen.append(name)
        if name.endswith(".thumb"):
            raise urllib.error.HTTPError("u", 500, "err", {}, BytesIO(b"down"))
        return f"https://proj.supabase.co/storage/v1/object/sign/uploads/{name}?token=t"
    monkeypatch.setattr(app_module.storage, "signed_read_url", fake)

    res = no_db_client.get("/api/images/users/1/abc.jpg?size=thumb")

    assert res.status_code == 502
    # A non-NotFound failure must not be papered over by the fallback.
    assert seen == ["users/1/abc.thumb"]


@pytest.mark.parametrize("path", [
    "/api/images/users/2/abc.jpg",          # someone else's
    "/api/images/abc.jpg",                  # outside users/
    "/api/images/users/1/a/b.jpg",
    "/api/images/users/1/..%2F2%2Fabc.jpg",
    "/api/images/users/1/%2e%2e",
    "/api/images/users/12/abc.jpg",
])
def test_read_image_404s_for_keys_that_are_not_yours(no_db_client, monkeypatch, path):
    seen = []
    read_ok(monkeypatch, seen)
    res = no_db_client.get(path)
    assert res.status_code == 404
    assert seen == []  # never asked Supabase, so nothing can be probed


def test_read_image_404s_when_the_object_is_gone(no_db_client, monkeypatch):
    seen = []
    read_ok(monkeypatch, seen, missing={"users/1/abc.jpg"})
    assert no_db_client.get("/api/images/users/1/abc.jpg").status_code == 404


def test_read_image_reports_storage_failure_as_json_502(no_db_client, monkeypatch):
    _set_storage_env(monkeypatch)

    def boom(name, expires_in):
        raise urllib.error.HTTPError("u", 500, "err", {}, BytesIO(b"down"))
    monkeypatch.setattr(app_module.storage, "signed_read_url", boom)

    res = no_db_client.get("/api/images/users/1/abc.jpg")
    assert res.status_code == 502
    assert res.get_json()["error"]


def test_read_image_needs_sign_in(anon_client):
    assert anon_client.get("/api/images/users/1/abc.jpg").status_code == 401


@pytest.mark.parametrize("ext", ["heic", "svg", "exe", "", "png.exe", "PNG/../x"])
def test_sign_upload_rejects_unsupported_extensions(no_db_client, monkeypatch, ext):
    sign_ok(monkeypatch)
    res = no_db_client.post("/api/uploads/sign", json={"ext": ext})
    assert res.status_code == 400
    assert res.get_json()["error"] == "Unsupported file type."


def test_sign_upload_normalises_extension_case_and_leading_dot(no_db_client, monkeypatch):
    keys = []
    sign_ok(monkeypatch, keys)
    res = no_db_client.post("/api/uploads/sign", json={"ext": ".JPG"})
    assert res.status_code == 201
    assert keys[0].endswith(".jpg")


def test_sign_upload_rejects_malformed_payloads_as_json(no_db_client, monkeypatch):
    sign_ok(monkeypatch)
    bad = [("[1, 2]", "application/json"), ("null", "application/json"),
           ("not json", "text/plain"), ("", "application/json")]
    for body, ctype in bad:
        res = no_db_client.post("/api/uploads/sign", data=body, content_type=ctype)
        assert res.status_code == 400, f"{body!r} -> {res.status_code}"
        assert res.headers["Content-Type"].startswith("application/json")


def test_sign_upload_reports_storage_failure_as_json_not_html(no_db_client, monkeypatch):
    def boom(name, expires_in=None):
        raise urllib.error.HTTPError("u", 400, "Bad Request", {}, BytesIO(b"nope"))
    monkeypatch.setattr(app_module.storage, "signed_upload_url", boom)
    monkeypatch.setattr(app_module.storage, "count_user_images", lambda user_id, stop_at: 0)

    res = no_db_client.post("/api/uploads/sign", json={"ext": "png"})

    # A 500 HTML page here is unparseable by the client; it must stay JSON.
    assert res.status_code == 502
    assert res.headers["Content-Type"].startswith("application/json")
    assert res.get_json()["error"]


# --- Access control -----------------------------------------------------------

# Auth endpoints decide for themselves, as do the two grant routes that take
# a grant credential instead of a session; every other route must need sign-in.
PUBLIC_ENDPOINTS = {
    "auth.me", "auth.google_login", "auth.google_callback", "auth.logout",
    "grants.redeem_grant", "grants.check_grant",
}


def protected_routes():
    for rule in app_module.app.url_map.iter_rules():
        if rule.endpoint in PUBLIC_ENDPOINTS:
            continue
        path = (rule.rule.replace("<int:entry_id>", "1").replace("<slug>", "workout")
                .replace("<path:key>", "users/1/a.jpg").replace("<int:grant_id>", "1"))
        assert "<" not in path, f"teach protected_routes about {rule.rule}"
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            yield method, path


def test_every_route_needs_sign_in(anon_client):
    routes = list(protected_routes())
    assert len(routes) >= 9  # guards against the url_map walk silently finding nothing
    for method, path in routes:
        res = anon_client.open(path, method=method, json={})
        assert res.status_code == 401, f"{method} {path} -> {res.status_code}"
        assert res.get_json()["error"] == "Sign in to continue."


def test_reads_and_writes_work_when_signed_in(client):
    assert client.get("/api/topics").status_code == 200
    res = client.post("/api/topics/workout/entries", json={"date": "2026-07-10", "title": "Run"})
    assert res.status_code == 201


def test_me_returns_the_signed_in_user(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 200
    user = res.get_json()["user"]
    assert (user["email"], user["name"], user["avatar_url"]) == ("test@example.com", "Test", None)
    assert isinstance(user["id"], int)


def test_me_is_401_when_signed_out(db_anon_client):
    res = db_anon_client.get("/api/auth/me")
    assert res.status_code == 401
    assert res.get_json()["error"] == "Not signed in."


def test_me_drops_a_session_whose_user_is_gone(db_anon_client):
    with db_anon_client.session_transaction() as s:
        s["user_id"] = 999999
    assert db_anon_client.get("/api/auth/me").status_code == 401
    with db_anon_client.session_transaction() as s:
        assert "user_id" not in s


def test_me_includes_the_tips_already_seen(client):
    assert client.get("/api/auth/me").get_json()["user"]["tips_seen"] == []


def test_marking_tips_seen_records_them_on_the_account(client):
    res = client.post("/api/tips/seen", json={"tips": ["starter"]})
    assert res.status_code == 200
    assert res.get_json()["user"]["tips_seen"] == ["starter"]
    client.post("/api/tips/seen", json={"tips": ["starter", "connect"]})
    assert client.get("/api/auth/me").get_json()["user"]["tips_seen"] == ["connect", "starter"]


@pytest.mark.parametrize("body", [{"tips": ["nope"]}, {"tips": []}, {"tips": "starter"},
                                  {"tips": [{"a": 1}]}, {}, None, [], "x"])
def test_marking_tips_seen_rejects_anything_but_known_tips(client, body):
    res = client.post("/api/tips/seen", json=body)
    assert res.status_code == 400
    assert client.get("/api/auth/me").get_json()["user"]["tips_seen"] == []


def test_marking_tips_seen_needs_a_browser_session(test_db, anon_client):
    from conftest import make_grant, make_user
    assert anon_client.post("/api/tips/seen", json={"tips": ["log"]}).status_code == 401
    _grant_id, credential = make_grant(make_user("sub-mcp", "mcp@example.com"))
    res = anon_client.post("/api/tips/seen", json={"tips": ["log"]},
                           headers={"Authorization": f"Bearer {credential}"})
    assert res.status_code == 401


def test_logout_signs_out(client):
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/topics").status_code == 401


def test_delete_account_removes_the_user_their_data_and_images(client, second_client, monkeypatch):
    from conftest import make_grant
    _set_storage_env(monkeypatch)
    emptied = []
    monkeypatch.setattr(app_module.storage, "delete_user_objects", emptied.append)
    uid = my_id(client)
    make_entry(client)
    _grant_id, credential = make_grant(uid)
    second_topics = second_client.get("/api/topics").get_json()

    assert client.delete("/api/account").get_json() == {"ok": True}
    assert emptied == [uid]
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/topics").status_code == 401
    # The MCP grant went with the user row.
    headers = {"Authorization": f"Bearer {credential}"}
    assert client.get("/api/topics", headers=headers).status_code == 401
    with app_module.app.app_context():
        assert app_module.db.find_user(uid) is None
        assert app_module.db.count_entries(uid) == 0
    # Nobody else is touched.
    assert second_client.get("/api/topics").get_json() == second_topics


def test_delete_account_still_succeeds_when_image_cleanup_fails(client, monkeypatch):
    def boom(user_id):
        raise RuntimeError("storage down")
    monkeypatch.setattr(app_module.storage, "delete_user_objects", boom)
    assert client.delete("/api/account").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_a_connected_app_cannot_delete_the_account(test_db, anon_client):
    from conftest import make_grant, make_user
    uid = make_user("sub-mcp", "mcp@example.com")
    _grant_id, credential = make_grant(uid)
    res = anon_client.delete("/api/account", headers={"Authorization": f"Bearer {credential}"})
    assert res.status_code == 401
    with app_module.app.app_context():
        assert app_module.db.find_user(uid) is not None


# --- login_required ----------------------------------------------------------

def sign_bad_ext(c, headers=None):
    # sign_upload rejects .exe with 400 only after login_required passes, so
    # the status says which side of the check we landed on.
    return c.post("/api/uploads/sign", json={"ext": "exe"}, headers=headers or {})


def test_signed_in_session_passes_the_guard(no_db_client):
    assert sign_bad_ext(no_db_client).status_code == 400


def test_login_required_exposes_the_user_on_g(no_db_client, monkeypatch):
    seen = []

    def spy(name, expires_in=None):
        seen.append(app_module.g.user_id)
        raise RuntimeError("stop here")  # the route turns this into a 502
    monkeypatch.setattr(app_module.storage, "signed_upload_url", spy)
    monkeypatch.setattr(app_module.storage, "count_user_images", lambda user_id, stop_at: 0)
    no_db_client.post("/api/uploads/sign", json={"ext": "png"})
    assert seen == [1]  # no_db_client's session user_id


# --- Export -----------------------------------------------------------------

def test_export_csv_includes_entries_fields_and_body(client):
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"body": DOC})
    res = client.get("/api/export.csv")
    assert res.status_code == 200
    assert res.headers["Content-Type"].startswith("text/csv")
    assert "attachment" in res.headers["Content-Disposition"]
    lines = res.get_data(as_text=True).splitlines()
    assert lines[0].startswith("topic,id,date,image,")
    assert lines[0].endswith(",body")
    assert any("2026-07-09" in l and "Run" in l for l in lines[1:])
    assert "a caption" in res.get_data(as_text=True)


# --- merge_fields -------------------------------------------------------------

OLD_FIELDS = [
    {"key": "title", "label": "Title", "type": "text", "direction": "none"},
    {"key": "duration", "label": "Duration", "type": "number", "direction": "higher"},
]


def test_merge_fields_renames_reorders_and_keeps_stored_type():
    fields, removed = app_module.merge_fields(OLD_FIELDS, [
        {"key": "duration", "label": " Time ", "type": "text", "direction": "lower"},
        {"key": "title", "label": "Name", "direction": "higher"},
    ])
    assert fields == [
        {"key": "duration", "label": "Time", "type": "number", "direction": "lower"},
        {"key": "title", "label": "Name", "type": "text", "direction": "none"},
    ]
    assert removed == []


def test_merge_fields_adds_and_removes():
    fields, removed = app_module.merge_fields(OLD_FIELDS, [
        {"key": "title", "label": "Title"},
        {"label": "Sets", "type": "number", "direction": "higher"},
    ])
    assert [f["key"] for f in fields] == ["title", "sets"]
    assert fields[1] == {"key": "sets", "label": "Sets", "type": "number", "direction": "higher"}
    assert removed == ["duration"]


def test_merge_fields_never_reuses_an_existing_key():
    fields, removed = app_module.merge_fields(OLD_FIELDS, [
        {"key": "title", "label": "Title"},
        {"label": "Duration", "type": "number", "direction": "higher"},
        {"label": "Duration", "type": "pace", "direction": "lower"},
    ])
    assert [f["key"] for f in fields] == ["title", "duration_2", "duration_3"]
    assert removed == ["duration"]


def test_merge_fields_avoids_reserved_entry_keys():
    fields, removed = app_module.merge_fields(OLD_FIELDS, [
        {"key": "title", "label": "Title"},
        {"key": "duration", "label": "Duration"},
        {"label": "Date", "type": "text"},
    ])
    assert fields[-1]["key"] == "date_2"
    assert removed == []


def test_merge_fields_keeps_existing_direction_when_omitted():
    fields, removed = app_module.merge_fields(OLD_FIELDS, [
        {"key": "title", "label": "Title"},
        {"key": "duration", "label": "Duration"},
    ])
    assert fields[1]["direction"] == "higher"


@pytest.mark.parametrize("submitted", [
    "not a list",
    [{"key": "nope", "label": "X"}],
    [{"key": "title", "label": "A"}, {"key": "title", "label": "B"}],
    [{"key": "title", "label": "   "}],
    [{"label": "When", "type": "date"}],
    [{"key": "duration", "label": "D", "direction": "sideways"}],
    [{"label": "!!!", "type": "text"}],
    ["title"],
    [{"key": ["x"], "label": "X"}],
])
def test_merge_fields_rejects_bad_input(submitted):
    with pytest.raises(ValueError):
        app_module.merge_fields(OLD_FIELDS, submitted)


# --- PATCH /api/topics/<slug> fields -----------------------------------------

def workout_fields(client):
    topics = client.get("/api/topics").get_json()
    return next(t for t in topics if t["slug"] == "workout")["fields"]


def test_patch_topic_fields_rename_and_reorder_keep_values(client):
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"duration": 30})

    res = client.patch("/api/topics/workout", json={"fields": [
        {"key": "duration", "label": "Time", "direction": "lower"},
        {"key": "title", "label": "Title"},
    ]})

    assert res.status_code == 200
    assert [(f["key"], f["label"], f["direction"]) for f in res.get_json()["fields"]] == [
        ("duration", "Time", "lower"), ("title", "Title", "none")]
    assert workout_fields(client) == res.get_json()["fields"]
    entry = client.get(f"/api/topics/workout/entries/{entry_id}").get_json()
    assert entry["duration"] == 30


def test_patch_topic_fields_remove_erases_values(client):
    import db
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"duration": 30})

    res = client.patch("/api/topics/workout", json={"fields": [{"key": "title", "label": "Title"}]})

    assert res.status_code == 200
    assert [f["key"] for f in workout_fields(client)] == ["title"]
    stored = db.find_entry(my_id(client), "workout", entry_id)
    assert "duration" not in stored
    assert stored["title"] == "Run"


def test_patch_topic_fields_readded_name_gets_a_fresh_key(client):
    import db
    entry_id = make_entry(client)
    client.patch(f"/api/topics/workout/entries/{entry_id}", json={"duration": 30})

    res = client.patch("/api/topics/workout", json={"fields": [
        {"key": "title", "label": "Title"},
        {"label": "Duration", "type": "number", "direction": "higher"},
    ]})

    assert res.status_code == 200
    assert [f["key"] for f in res.get_json()["fields"]] == ["title", "duration_2"]
    stored = db.find_entry(my_id(client), "workout", entry_id)
    assert "duration" not in stored and "duration_2" not in stored


def test_patch_topic_fields_rejects_bad_input_and_changes_nothing(client):
    before = workout_fields(client)
    assert client.patch("/api/topics/workout", json={
        "fields": [{"key": "nope", "label": "X"}]}).status_code == 400
    assert client.patch("/api/topics/workout", json={
        "fields": [{"key": "title", "label": "x" * 25_000}]}).status_code == 400
    assert workout_fields(client) == before


# --- Quick add ----------------------------------------------------------------

def test_quick_add_parse_returns_a_draft(client, monkeypatch):
    import quick_add
    from datetime import date

    def ask(state, questions):
        assert [t["name"] for t in state["topics"]] == ["Workout", "Journal"]
        return {
            "topic": {"type": "choice", "choice": "workout", "probabilities": {"workout": 0.9}},
            "f:workout:duration": {"type": "choice", "choice": "n1", "probabilities": {"n1": 0.9}},
        }

    monkeypatch.setattr(quick_add, "ask_jev", ask)
    today = date.today().isoformat()
    res = client.post("/api/quick-add/parse", json={"text": "  ran 5k in 27 min ", "today": today})
    assert res.status_code == 200
    body = res.get_json()
    assert body["topic"] == "workout"
    assert body["clear"] is True
    assert body["date"] == today
    assert body["drafts"]["workout"] == {"title": "Ran 5k in 27 min", "duration": 27}


@pytest.mark.parametrize("payload", [{}, {"text": "   "}, {"text": 5}, {"text": "x" * 501}])
def test_quick_add_parse_rejects_empty_or_long_text(client, monkeypatch, payload):
    import quick_add
    monkeypatch.setattr(quick_add, "ask_jev", lambda *a: pytest.fail("asked Jev"))
    res = client.post("/api/quick-add/parse", json=payload)
    assert res.status_code == 400
    assert res.get_json()["error"]
