from typing import Any

import pytest
from pydantic import ValidationError

from rdr2.catalog.dataset import Chapter, DatasetFile, Tag

SOURCE = {"url": "https://example.org/wiki", "license": "CC BY-SA 3.0"}


def mission(slug: str, order: int, **extra: Any) -> dict[str, Any]:
    return {
        "slug": slug,
        "name_en": slug.title(),
        "name_pt": slug.title(),
        "chapter": "chapter-1",
        "order": order,
        **extra,
    }


def test_valid_mission_file() -> None:
    file = DatasetFile.model_validate(
        {
            "category": "mission",
            "source": SOURCE,
            "items": [mission("first", 1, tags=["optional"]), mission("second", 2)],
        }
    )
    assert file.items[0].chapter is Chapter.CHAPTER_1
    assert file.items[0].tags == {Tag.OPTIONAL}


def test_mission_requires_chapter_and_order() -> None:
    with pytest.raises(ValidationError, match=r"'chapter' é obrigatório.*'order' é obrigatório"):
        DatasetFile.model_validate(
            {"category": "mission", "source": SOURCE, "items": [{"slug": "x", "name_en": "X"}]}
        )


def test_rejects_duplicate_slugs_and_orders() -> None:
    with pytest.raises(ValidationError, match=r"itens repetidos.*'order' repetido"):
        DatasetFile.model_validate(
            {"category": "mission", "source": SOURCE, "items": [mission("a", 1), mission("a", 1)]}
        )


def test_animal_requires_known_group() -> None:
    with pytest.raises(ValidationError, match="grupo desconhecido 'wolf'"):
        DatasetFile.model_validate(
            {
                "category": "animal",
                "source": SOURCE,
                "groups": [{"slug": "fox", "name_en": "Fox"}],
                "items": [{"slug": "gray-wolf", "name_en": "Gray Wolf", "group": "wolf"}],
            }
        )


@pytest.mark.parametrize("slug", ["Upper", "with space", "trailing-", "acentuação"])
def test_rejects_invalid_slugs(slug: str) -> None:
    with pytest.raises(ValidationError):
        DatasetFile.model_validate(
            {"category": "mission", "source": SOURCE, "items": [mission(slug, 1)]}
        )


def test_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        DatasetFile.model_validate(
            {"category": "mission", "source": SOURCE, "items": [mission("a", 1, giver="Dutch")]}
        )


def test_mission_requires_portuguese_name() -> None:
    with pytest.raises(ValidationError, match="'name_pt' é obrigatório em mission"):
        DatasetFile.model_validate(
            {"category": "mission", "source": SOURCE, "items": [mission("a", 1, name_pt=None)]}
        )


def test_order_is_unique_per_group() -> None:
    challenge = {"category": "challenge", "source": SOURCE}
    groups = [{"slug": "bandit", "name_en": "Bandit"}, {"slug": "explorer", "name_en": "Explorer"}]

    def rank(slug: str, group: str) -> dict[str, Any]:
        return {"slug": slug, "name_en": slug, "name_pt": slug, "group": group, "order": 1}

    DatasetFile.model_validate(
        {**challenge, "groups": groups, "items": [rank("b1", "bandit"), rank("e1", "explorer")]}
    )
    with pytest.raises(ValidationError, match="'order' repetido"):
        DatasetFile.model_validate(
            {**challenge, "groups": groups, "items": [rank("b1", "bandit"), rank("b2", "bandit")]}
        )


STEPS = [
    {"slug": "study", "name_en": "Studied", "name_pt": "Estudado"},
    {"slug": "skin", "name_en": "Skinned", "name_pt": "Esfolado"},
    {"slug": "bonus", "name_en": "Bonus", "name_pt": "Bônus", "optional": True},
]


def animal_file(items: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "category": "animal",
        "source": SOURCE,
        "groups": [{"slug": "wolf", "name_en": "Wolf"}],
        "steps": STEPS,
        "items": items,
        **extra,
    }


def wolf(slug: str = "gray-wolf", **extra: Any) -> dict[str, Any]:
    return {"slug": slug, "name_en": "Gray Wolf", "name_pt": "Lobo", "group": "wolf", **extra}


def test_steps_default_override_and_implicit() -> None:
    file = DatasetFile.model_validate(animal_file([wolf(), wolf("dog", steps=["study"])]))
    assert [s.slug for s in file.steps_for(file.items[0])] == ["study", "skin", "bonus"]
    assert [s.slug for s in file.steps_for(file.items[1])] == ["study"]

    plain = DatasetFile.model_validate(
        {"category": "mission", "source": SOURCE, "items": [mission("a", 1)]}
    )
    assert [s.slug for s in plain.steps_for(plain.items[0])] == ["done"]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (animal_file([wolf()], steps=[*STEPS, STEPS[0]]), r"etapas repetidas: \['study'\]"),
        (animal_file([wolf()], steps=[STEPS[2]]), "pelo menos uma etapa obrigatória"),
        (animal_file([wolf(steps=["fly"])]), r"etapas desconhecidas \['fly'\]"),
        (animal_file([wolf(steps=["bonus"])]), "gray-wolf: precisa de pelo menos uma etapa"),
        (animal_file([wolf(target=3)]), "'target' não podem ter várias etapas"),
        (animal_file([wolf(group=None)]), "'group' é obrigatório em animal"),
        (
            animal_file([wolf()], groups=[{"slug": "wolf", "name_en": "W"}] * 2),
            "grupos repetidos",
        ),
    ],
    ids=[
        "dup-steps",
        "all-optional",
        "unknown-step",
        "item-only-optional",
        "target",
        "group",
        "dup-groups",
    ],
)
def test_step_and_group_rules(data: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        DatasetFile.model_validate(data)
