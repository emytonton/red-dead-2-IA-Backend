import uuid

from fastapi.testclient import TestClient

from tests.integration.conftest import TokenFactory, auth, pytestmark  # noqa: F401


def test_settings_default_and_update(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    assert client.get("/me/settings", headers=headers).json() == {
        "current_chapter": None,
        "language": "pt",
    }

    new = {"current_chapter": "chapter-3", "language": "en"}
    assert client.put("/me/settings", headers=headers, json=new).json() == new
    assert client.get("/me/settings", headers=headers).json() == new


def test_settings_validation(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    bad = [{"current_chapter": "chapter-9"}, {"language": "fr"}, {"user_id": str(uuid.uuid4())}]
    statuses = [client.put("/me/settings", headers=headers, json=body).status_code for body in bad]
    # Campo extra (user_id) é ignorado: o id sempre vem do token.
    assert statuses == [422, 422, 200]


def test_export_and_delete(client: TestClient, make_token: TokenFactory) -> None:
    user_id = uuid.uuid4()
    headers = auth(make_token(user_id))
    page = client.get("/catalog/items", params={"category": "plant", "limit": 1}).json()
    plant = page["items"][0]
    client.put(f"/progress/items/{plant['id']}", headers=headers)
    client.put("/me/settings", headers=headers, json={"current_chapter": "chapter-2"})

    export = client.get("/me/export", headers=headers).json()
    assert export["user_id"] == str(user_id)
    assert export["settings"]["current_chapter"] == "chapter-2"
    assert [(p["category"], p["slug"], p["step"]) for p in export["progress"]] == [
        ("plant", plant["slug"], "done")
    ]

    assert client.delete("/me", headers=headers).status_code == 204
    after = client.get("/me/export", headers=headers).json()
    assert after["progress"] == []
    assert after["settings"]["current_chapter"] is None
