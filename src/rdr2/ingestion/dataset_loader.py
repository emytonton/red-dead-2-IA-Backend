"""Carrega e valida todos os arquivos YAML do dataset curado."""

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import ValidationError

from rdr2.catalog.dataset import Category, DatasetFile, Item


class DatasetError(Exception):
    """Um ou mais arquivos do dataset são inválidos."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class Dataset:
    files: dict[Path, DatasetFile] = field(default_factory=dict)

    def items(self, category: Category) -> list[Item]:
        return [
            item for file in self.files.values() if file.category is category for item in file.items
        ]

    def counts(self) -> dict[Category, int]:
        counts: dict[Category, int] = defaultdict(int)
        for file in self.files.values():
            counts[file.category] += len(file.items)
        return dict(counts)


def load_file(path: Path) -> DatasetFile:
    # safe_load: nunca instancia objetos Python arbitrários a partir do YAML.
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return DatasetFile.model_validate(raw)


def load_dataset(root: Path) -> Dataset:
    paths = sorted(root.rglob("*.yaml"))
    if not paths:
        raise DatasetError([f"nenhum arquivo .yaml encontrado em {root}"])

    errors: list[str] = []
    files: dict[Path, DatasetFile] = {}
    for path in paths:
        relative = path.relative_to(root)
        try:
            files[relative] = load_file(path)
        except yaml.YAMLError as exc:
            errors.append(f"{relative}: YAML inválido: {exc}")
        except ValidationError as exc:
            for error in exc.errors():
                location = ".".join(str(part) for part in error["loc"]) or "(arquivo)"
                errors.append(f"{relative}: {location}: {error['msg']}")

    seen: dict[tuple[Category, str], Path] = {}
    for relative, file in files.items():
        for item in file.items:
            key = (file.category, item.slug)
            if key in seen:
                errors.append(f"{relative}: slug '{item.slug}' já existe em {seen[key]}")
            else:
                seen[key] = relative

    if errors:
        raise DatasetError(errors)
    return Dataset(files=files)
