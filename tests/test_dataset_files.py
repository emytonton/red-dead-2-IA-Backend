"""Valida o dataset curado real em `data/` (falha o CI se algum YAML estiver inválido)."""

from functools import cache
from pathlib import Path

import pytest

from rdr2.catalog.dataset import CATEGORY_RULES, Category, Chapter, Tag
from rdr2.ingestion.dataset_loader import Dataset, load_dataset

DATA = Path(__file__).resolve().parents[1] / "data"


@cache
def dataset() -> Dataset:
    return load_dataset(DATA)


def test_every_category_has_items() -> None:
    assert set(dataset().counts()) == set(Category)


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        (Category.CHALLENGE, 90),
        (Category.PLANT, 43),
        (Category.FISH, 30),
        (Category.CIGARETTE_CARD, 144),
        (Category.DREAMCATCHER, 20),
        (Category.DINOSAUR_BONE, 30),
        (Category.ROCK_CARVING, 10),
        (Category.HORSE, 19),
        (Category.EQUIPMENT, 74),
        (Category.GANG, 6),
        (Category.GANG_HIDEOUT, 9),
        (Category.BOUNTY, 21),
        (Category.TREASURE_HUNT, 8),
        (Category.POINT_OF_INTEREST, 50),
    ],
)
def test_fixed_size_categories(category: Category, expected: int) -> None:
    assert dataset().counts()[category] == expected


def test_every_chapter_has_missions() -> None:
    missions = dataset().items(Category.MISSION)
    assert {mission.chapter for mission in missions} == set(Chapter)


def test_portuguese_names_where_required() -> None:
    for category, rules in CATEGORY_RULES.items():
        if rules.requires_name_pt:
            assert all(item.name_pt for item in dataset().items(category)), category


def test_legendary_counts() -> None:
    def legendary(category: Category) -> int:
        return sum(Tag.LEGENDARY in item.tags for item in dataset().items(category))

    assert legendary(Category.ANIMAL) == 16
    assert legendary(Category.FISH) == 15


def test_weapons_follow_compendium_list() -> None:
    weapons = dataset().items(Category.WEAPON)
    assert sum(Tag.UNVERIFIED not in weapon.tags for weapon in weapons) == 60
