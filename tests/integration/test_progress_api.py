import uuid
from typing import Any

from fastapi.testclient import TestClient

from tests.integration.conftest import TokenFactory, auth, pytestmark  # noqa: F401


def item(client: TestClient, category: str, slug: str) -> dict[str, Any]:
    page = client.get("/catalog/items", params={"category": category, "limit": 500}).json()
    return next(i for i in page["items"] if i["slug"] == slug)


def test_mark_and_unmark_item(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    mission = item(client, "mission", "outlaws-from-the-west")

    first = client.put(f"/progress/items/{mission['id']}", headers=headers)
    again = client.put(f"/progress/items/{mission['id']}", headers=headers)
    assert first.status_code == again.status_code == 200
    assert again.json()["completed"] is True
    assert again.json()["count"] == 1

    listed = client.get("/progress/items", headers=headers, params={"category": "mission"}).json()
    assert [p["item_id"] for p in listed] == [mission["id"]]

    assert client.delete(f"/progress/items/{mission['id']}", headers=headers).status_code == 204
    assert client.delete(f"/progress/items/{mission['id']}", headers=headers).status_code == 204
    assert client.get("/progress/items", headers=headers).json() == []


def test_counted_requirement(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    animals = item(client, "completion_requirement", "compendium-1")
    assert animals["target"] == 50

    partial = client.put(f"/progress/items/{animals['id']}", headers=headers, json={"count": 20})
    assert partial.json() == {**partial.json(), "count": 20, "completed": False}

    too_many = client.put(f"/progress/items/{animals['id']}", headers=headers, json={"count": 51})
    assert too_many.status_code == 422

    full = client.put(f"/progress/items/{animals['id']}", headers=headers)
    assert full.json()["count"] == 50
    assert full.json()["completed"] is True


def test_plain_item_rejects_count_above_one(client: TestClient, make_token: TokenFactory) -> None:
    plant = item(client, "plant", "yarrow")
    response = client.put(
        f"/progress/items/{plant['id']}", headers=auth(make_token()), json={"count": 2}
    )
    assert response.status_code == 422


def test_unknown_item(client: TestClient, make_token: TokenFactory) -> None:
    assert client.put("/progress/items/999999", headers=auth(make_token())).status_code == 404


def test_summary_and_missing(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    chapter_1 = client.get("/catalog/items", params={"chapter": "chapter-1"}).json()["items"]
    for mission in chapter_1[:3]:
        client.put(f"/progress/items/{mission['id']}", headers=headers)

    summary = client.get("/progress/summary", headers=headers).json()
    missions = next(c for c in summary["categories"] if c["category"] == "mission")
    assert missions["completed"] == 3
    assert missions["percent"] == round(100 * 3 / missions["total"], 1)
    assert summary["completed"] == 3

    missing = client.get(
        "/progress/missing", headers=headers, params={"chapter": "chapter-1"}
    ).json()
    assert missing["total"] == 3
    assert [m["id"] for m in missing["items"]] == [m["id"] for m in chapter_1[3:]]


def test_partial_count_is_still_missing(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    animals = item(client, "completion_requirement", "compendium-1")
    client.put(f"/progress/items/{animals['id']}", headers=headers, json={"count": 10})
    missing = client.get(
        "/progress/missing", headers=headers, params={"category": "completion_requirement"}
    ).json()
    assert animals["id"] in [m["id"] for m in missing["items"]]


def test_bulk(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    ids = [
        i["id"]
        for i in client.get("/catalog/items", params={"category": "dreamcatcher"}).json()["items"]
    ]

    done = client.post(
        "/progress/bulk", headers=headers, json={"set": [{"item_id": i} for i in ids]}
    )
    assert done.json() == {"updated": 20, "removed": 0}

    undone = client.post("/progress/bulk", headers=headers, json={"unset": ids[:5]})
    assert undone.json() == {"updated": 0, "removed": 5}

    unknown = client.post("/progress/bulk", headers=headers, json={"unset": [999999]})
    assert unknown.status_code == 404

    too_big = client.post("/progress/bulk", headers=headers, json={"unset": list(range(1, 502))})
    assert too_big.status_code == 422


def test_users_cannot_see_or_change_each_other(
    client: TestClient, make_token: TokenFactory
) -> None:
    alice, bob = auth(make_token(uuid.uuid4())), auth(make_token(uuid.uuid4()))
    mission = item(client, "mission", "eastward-bound")

    client.put(f"/progress/items/{mission['id']}", headers=alice)

    assert client.get("/progress/items", headers=bob).json() == []
    assert client.get("/progress/summary", headers=bob).json()["completed"] == 0
    assert client.get("/me/export", headers=bob).json()["progress"] == []

    # Apagar com o token do Bob não mexe no progresso da Alice.
    assert client.delete(f"/progress/items/{mission['id']}", headers=bob).status_code == 204
    client.delete("/me", headers=bob)
    assert [p["item_id"] for p in client.get("/progress/items", headers=alice).json()] == [
        mission["id"]
    ]
