import uuid
from typing import Any

from fastapi.testclient import TestClient

from tests.integration.conftest import TokenFactory, auth, pytestmark  # noqa: F401


def item(client: TestClient, category: str, slug: str) -> dict[str, Any]:
    page = client.get("/catalog/items", params={"category": category, "limit": 500}).json()
    return next(i for i in page["items"] if i["slug"] == slug)


def step_id(entry: dict[str, Any], slug: str) -> int:
    return next(int(s["id"]) for s in entry["steps"] if s["slug"] == slug)


def test_mark_and_unmark_item(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    mission = item(client, "mission", "outlaws-from-the-west")

    first = client.put(f"/progress/items/{mission['id']}", headers=headers)
    again = client.put(f"/progress/items/{mission['id']}", headers=headers)
    assert first.status_code == again.status_code == 200
    body = again.json()
    assert body["completed"] is True
    # Marcar o item preenche as etapas obrigatórias; a medalha de ouro (opcional) fica de fora.
    assert {s["slug"]: s["count"] for s in body["steps"]} == {"complete": 1, "gold-medal": 0}

    listed = client.get("/progress/items", headers=headers, params={"category": "mission"}).json()
    assert [p["item_id"] for p in listed] == [mission["id"]]
    assert client.get("/progress/items", headers=headers, params={"category": "plant"}).json() == []

    assert client.delete(f"/progress/items/{mission['id']}", headers=headers).status_code == 204
    assert client.delete(f"/progress/items/{mission['id']}", headers=headers).status_code == 204
    assert client.get("/progress/items", headers=headers).json() == []


def test_animal_steps(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    wolf = item(client, "animal", "gray-wolf")
    assert [s["slug"] for s in wolf["steps"]] == ["study", "skin"]

    studied = client.put(f"/progress/steps/{step_id(wolf, 'study')}", headers=headers).json()
    assert studied["item_id"] == wolf["id"]
    assert studied["completed"] is False
    assert [s["completed"] for s in studied["steps"]] == [True, False]

    summary = client.get("/progress/summary", headers=headers).json()
    animals = next(c for c in summary["categories"] if c["category"] == "animal")
    assert (animals["completed"], animals["steps_completed"]) == (0, 1)
    assert animals["steps_total"] == 2 * animals["total"] - 13  # cães e gatos só têm "estudar"

    skinned = client.put(f"/progress/steps/{step_id(wolf, 'skin')}", headers=headers).json()
    assert skinned["completed"] is True

    removed = client.delete(f"/progress/steps/{step_id(wolf, 'skin')}", headers=headers)
    assert removed.status_code == 204
    assert client.get("/progress/items", headers=headers).json()[0]["completed"] is False


def test_domestic_animals_only_need_study(client: TestClient, make_token: TokenFactory) -> None:
    cat = item(client, "animal", "american-domestic-cat")
    assert [s["slug"] for s in cat["steps"]] == ["study"]
    done = client.put(f"/progress/steps/{step_id(cat, 'study')}", headers=auth(make_token()))
    assert done.json()["completed"] is True


def test_optional_step(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    mission = item(client, "mission", "eastward-bound")

    medal = client.put(f"/progress/steps/{step_id(mission, 'gold-medal')}", headers=headers)
    assert medal.json()["completed"] is False  # medalha sem concluir a missão não completa

    client.put(f"/progress/items/{mission['id']}", headers=headers)
    client.delete(f"/progress/items/{mission['id']}", headers=headers)
    # Desmarcar o item limpa todas as etapas, inclusive a opcional.
    assert client.get("/progress/items", headers=headers).json() == []


def test_counted_requirement(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    animals = item(client, "completion_requirement", "compendium-1")
    assert animals["target"] == 50
    assert animals["steps"][0]["required_count"] == 50

    partial = client.put(f"/progress/items/{animals['id']}", headers=headers, json={"count": 20})
    assert partial.json()["completed"] is False
    assert partial.json()["steps"][0]["count"] == 20

    too_many = client.put(f"/progress/items/{animals['id']}", headers=headers, json={"count": 51})
    assert too_many.status_code == 422

    by_step = client.put(
        f"/progress/steps/{animals['steps'][0]['id']}", headers=headers, json={"count": 30}
    )
    assert by_step.json()["steps"][0]["count"] == 30

    full = client.put(f"/progress/items/{animals['id']}", headers=headers)
    assert full.json()["steps"][0]["count"] == 50
    assert full.json()["completed"] is True


def test_count_validation(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    plant = item(client, "plant", "yarrow")
    wolf = item(client, "animal", "gray-wolf")

    above_one = client.put(f"/progress/items/{plant['id']}", headers=headers, json={"count": 2})
    multi_step = client.put(f"/progress/items/{wolf['id']}", headers=headers, json={"count": 1})
    step_above = client.put(
        f"/progress/steps/{step_id(wolf, 'study')}", headers=headers, json={"count": 2}
    )
    assert [above_one.status_code, multi_step.status_code, step_above.status_code] == [422] * 3
    assert "várias etapas" in multi_step.json()["detail"]


def test_unknown_item_and_step(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    missing_item = client.put("/progress/items/999999", headers=headers)
    missing_step = client.put("/progress/steps/999999", headers=headers)
    assert missing_item.status_code == missing_step.status_code == 404
    assert missing_step.json() == {"detail": "Etapas não encontradas: [999999]"}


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
    assert summary["percent"] == round(100 * 3 / summary["total"], 1)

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

    # Marcar e desmarcar o mesmo item na mesma chamada: vale o "set".
    both = client.post(
        "/progress/bulk", headers=headers, json={"set": [{"item_id": ids[0]}], "unset": [ids[0]]}
    )
    assert both.json() == {"updated": 1, "removed": 0}

    unknown = client.post("/progress/bulk", headers=headers, json={"unset": [999999]})
    assert unknown.status_code == 404

    wolf = item(client, "animal", "gray-wolf")
    bad_count = client.post(
        "/progress/bulk", headers=headers, json={"set": [{"item_id": wolf["id"], "count": 1}]}
    )
    assert bad_count.status_code == 422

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
    complete_step = step_id(mission, "complete")
    assert client.delete(f"/progress/items/{mission['id']}", headers=bob).status_code == 204
    assert client.delete(f"/progress/steps/{complete_step}", headers=bob).status_code == 204
    client.post("/progress/bulk", headers=bob, json={"unset": [mission["id"]]})
    client.delete("/me", headers=bob)
    alice_items = client.get("/progress/items", headers=alice).json()
    assert [(p["item_id"], p["completed"]) for p in alice_items] == [(mission["id"], True)]


def test_characters_have_no_progress(client: TestClient, make_token: TokenFactory) -> None:
    headers = auth(make_token())
    arthur = item(client, "character", "arthur-morgan")
    assert arthur["group"]["slug"] == "van-der-linde-gang"

    by_item = client.put(f"/progress/items/{arthur['id']}", headers=headers)
    by_step = client.put(f"/progress/steps/{arthur['steps'][0]['id']}", headers=headers)
    by_bulk = client.post(
        "/progress/bulk", headers=headers, json={"set": [{"item_id": arthur["id"]}]}
    )
    assert [by_item.status_code, by_step.status_code, by_bulk.status_code] == [422] * 3
    assert "não tem progresso" in by_item.json()["detail"]

    summary = client.get("/progress/summary", headers=headers).json()
    assert "character" not in [c["category"] for c in summary["categories"]]
    assert summary["total"] == sum(c["total"] for c in summary["categories"])
    missing = client.get(
        "/progress/missing", headers=headers, params={"category": "character"}
    ).json()
    assert missing["total"] == 0
