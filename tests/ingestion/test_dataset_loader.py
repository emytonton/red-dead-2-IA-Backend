from pathlib import Path

import pytest

from rdr2.catalog.dataset import Category
from rdr2.ingestion.__main__ import main
from rdr2.ingestion.dataset_loader import DatasetError, load_dataset

MISSIONS = """
category: mission
source: {url: "https://example.org/wiki", license: CC BY-SA 3.0}
items:
  - {slug: first, name_en: First, name_pt: Primeira, chapter: chapter-1, order: 1}
"""


def write(root: Path, name: str, content: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_loads_nested_files(tmp_path: Path) -> None:
    write(tmp_path, "missions/chapter-1.yaml", MISSIONS)
    dataset = load_dataset(tmp_path)
    assert dataset.counts() == {Category.MISSION: 1}
    assert [item.slug for item in dataset.items(Category.MISSION)] == ["first"]


def test_rejects_slug_repeated_across_files(tmp_path: Path) -> None:
    write(tmp_path, "a.yaml", MISSIONS)
    write(tmp_path, "b.yaml", MISSIONS.replace("order: 1", "order: 2"))
    with pytest.raises(DatasetError, match=r"slug 'first' já existe em a.yaml"):
        load_dataset(tmp_path)


def test_reports_errors_from_every_file(tmp_path: Path) -> None:
    write(tmp_path, "broken.yaml", "category: [unclosed")
    write(tmp_path, "invalid.yaml", "category: nope\n")
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(tmp_path)
    messages = "\n".join(exc_info.value.errors)
    assert "broken.yaml: YAML inválido" in messages
    assert "invalid.yaml: category" in messages


def test_yaml_tags_are_not_executed(tmp_path: Path) -> None:
    write(tmp_path, "evil.yaml", "!!python/object/apply:os.system ['echo pwned']\n")
    with pytest.raises(DatasetError, match="YAML inválido"):
        load_dataset(tmp_path)


def test_empty_folder_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(DatasetError, match="nenhum arquivo"):
        load_dataset(tmp_path)


def test_cli_validate(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "m.yaml", MISSIONS)
    assert main(["validate", str(tmp_path)]) == 0
    assert "mission: 1 item(ns)" in capsys.readouterr().out

    write(tmp_path, "bad.yaml", "category: nope\n")
    assert main(["validate", str(tmp_path)]) == 1
    assert "Dataset inválido" in capsys.readouterr().err
