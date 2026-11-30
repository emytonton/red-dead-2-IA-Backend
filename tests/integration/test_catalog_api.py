from fastapi.testclient import TestClient

from rdr2.catalog.dataset import Category
from tests.integration.conftest import pytestmark  # noqa: F401  (pula sem banco)


def test_categories_list_every_category_with_groups(client: TestClient) -> None:
    body = client.get("/catalog/categories").json()
    assert [c["category"] for c in body] == [c.value for c in Category]
    challenges = next(c for c in body if c["category"] == "challenge")
    assert challenges["total"] == 90
    assert [g["slug"] for g in challenges["groups"]][:2] == ["bandit", "explorer"]
    assert all(g["total"] == 10 for g in challenges["groups"])


def test_items_filter_and_paginate(client: TestClient) -> None:
    page = client.get("/catalog/items", params={"chapter": "chapter-1", "limit": 2}).json()
    assert page["total"] == 6
    assert [i["slug"] for i in page["items"]] == [
        "outlaws-from-the-west",
        "enter-pursued-by-a-memory",
    ]

    second = client.get(
        "/catalog/items", params={"chapter": "chapter-1", "limit": 2, "offset": 2}
    ).json()
    assert second["items"][0]["order"] == 3


def test_items_search_in_both_languages(client: TestClient) -> None:
    # "lendári" pega "Lendário" e "Lendária" (ex.: "Raposa Lendária").
    by_pt = client.get("/catalog/items", params={"q": "lendári", "category": "animal"}).json()
    by_en = client.get("/catalog/items", params={"q": "legendary", "category": "animal"}).json()
    assert by_pt["total"] == by_en["total"] == 16


def test_search_treats_wildcards_as_text(client: TestClient) -> None:
    assert client.get("/catalog/items", params={"q": "%%"}).json()["total"] == 0


def test_group_filter(client: TestClient) -> None:
    page = client.get("/catalog/items", params={"category": "animal", "group": "wolf"}).json()
    assert {i["group"]["slug"] for i in page["items"]} == {"wolf"}
    assert page["total"] == 3


def test_get_item_and_not_found(client: TestClient) -> None:
    first = client.get("/catalog/items", params={"limit": 1}).json()["items"][0]
    assert client.get(f"/catalog/items/{first['id']}").json() == first
    assert client.get("/catalog/items/999999").status_code == 404


def test_invalid_query_is_rejected(client: TestClient) -> None:
    assert client.get("/catalog/items", params={"category": "nope"}).status_code == 422
    assert client.get("/catalog/items", params={"limit": 501}).status_code == 422
    assert client.get("/catalog/items", params={"group": "DROP TABLE"}).status_code == 422


def test_items_include_steps(client: TestClient) -> None:
    horse = client.get("/catalog/items", params={"category": "horse", "limit": 1}).json()["items"][
        0
    ]
    assert [(s["slug"], s["name_pt"]) for s in horse["steps"]] == [
        ("study", "Estudado"),
        ("ride", "Montado"),
        ("bond", "Vínculo nível 4"),
    ]
    plant = client.get("/catalog/items", params={"category": "plant", "limit": 1}).json()["items"][
        0
    ]
    assert [(s["slug"], s["optional"], s["required_count"]) for s in plant["steps"]] == [
        ("done", False, 1)
    ]
