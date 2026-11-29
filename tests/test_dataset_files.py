"""Valida o dataset curado real em `data/` (falha o CI se algum YAML estiver inválido)."""

from pathlib import Path

from rdr2.catalog.dataset import Category, Chapter, Tag
from rdr2.ingestion.dataset_loader import load_dataset

DATA = Path(__file__).resolve().parents[1] / "data"


def test_dataset_is_valid() -> None:
    dataset = load_dataset(DATA)
    assert dataset.counts()[Category.MISSION] > 0
    assert dataset.counts()[Category.ANIMAL] > 0


def test_every_chapter_has_missions() -> None:
    missions = load_dataset(DATA).items(Category.MISSION)
    assert {mission.chapter for mission in missions} == set(Chapter)


def test_every_item_has_portuguese_name_and_source() -> None:
    dataset = load_dataset(DATA)
    for category in Category:
        for item in dataset.items(category):
            assert item.name_pt, f"{category}/{item.slug} sem name_pt"
            assert item.source_url or category is Category.ANIMAL, item.slug


def test_sixteen_legendary_animals() -> None:
    animals = load_dataset(DATA).items(Category.ANIMAL)
    assert sum(Tag.LEGENDARY in animal.tags for animal in animals) == 16
