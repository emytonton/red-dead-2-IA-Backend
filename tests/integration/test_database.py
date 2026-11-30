"""Migrações e seed contra o banco real.

Os testes que mexem no catálogo restauram o dataset real no fim (com `--prune`), porque o banco
é compartilhado por toda a sessão de testes.
"""

import asyncio
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import create_async_engine

from rdr2.catalog.models import CatalogItem, CatalogStep
from rdr2.core import config
from rdr2.db.session import create_sessionmaker
from rdr2.ingestion.__main__ import main
from rdr2.ingestion.dataset_loader import load_dataset
from rdr2.ingestion.seed import seed_catalog
from tests.integration.conftest import ROOT, alembic_config, pytestmark  # noqa: F401

DATA = ROOT / "data"

TINY = """
category: mission
source: {url: "https://example.org", license: test}
items:
  - {slug: tiny-test-mission, name_en: Tiny, name_pt: Pequena, chapter: chapter-1, order: 99}
"""


async def _counts(database: str) -> tuple[int, int]:
    engine = create_async_engine(database)
    async with create_sessionmaker(engine)() as session:
        items = await session.scalar(select(func.count()).select_from(CatalogItem))
        steps = await session.scalar(select(func.count()).select_from(CatalogStep))
    await engine.dispose()
    return items or 0, steps or 0


async def _seed(database: str, root: Path, *, prune: bool = False) -> list[str]:
    engine = create_async_engine(database)
    async with create_sessionmaker(engine)() as session:
        report = await seed_catalog(session, load_dataset(root), prune=prune)
    await engine.dispose()
    return report.stale


async def _execute(database: str, sql: str) -> None:
    engine = create_async_engine(database)
    async with engine.begin() as conn:
        await conn.execute(text(sql))
    await engine.dispose()


def _expected() -> tuple[int, int]:
    dataset = load_dataset(DATA)
    steps = sum(len(f.steps_for(i)) for f in dataset.files.values() for i in f.items)
    return sum(dataset.counts().values()), steps


def test_migrations_roundtrip_and_match_models(database: str) -> None:
    config_ = alembic_config()
    command.downgrade(config_, "base")
    command.upgrade(config_, "head")
    # Falha se algum modelo mudou sem uma migração correspondente.
    command.check(config_)
    asyncio.run(_seed(database, DATA))
    assert asyncio.run(_counts(database)) == _expected()


def test_seed_is_idempotent(database: str) -> None:
    assert asyncio.run(_seed(database, DATA)) == []
    assert asyncio.run(_counts(database)) == _expected()


def test_seed_reports_and_prunes_stale_items_and_steps(database: str, tmp_path: Path) -> None:
    (tmp_path / "tiny.yaml").write_text(TINY, encoding="utf-8")
    try:
        # Um dataset sem grupos e sem etapas declaradas: tudo do dataset real vira "stale".
        stale = asyncio.run(_seed(database, tmp_path))
        assert "animal/gray-wolf" in stale

        # Etapa que saiu do dataset num item que continua nele.
        asyncio.run(
            _execute(
                database,
                "INSERT INTO catalog_step (item_id, slug, name_en, name_pt, position) "
                "SELECT id, 'extra', 'Extra', 'Extra', 99 FROM catalog_item "
                "WHERE category = 'plant' AND slug = 'yarrow'",
            )
        )
        stale = asyncio.run(_seed(database, DATA))
        assert stale == ["mission/tiny-test-mission", "plant/yarrow#extra"]
    finally:
        assert asyncio.run(_seed(database, DATA, prune=True)) == [
            "mission/tiny-test-mission",
            "plant/yarrow#extra",
        ]
    assert asyncio.run(_counts(database)) == _expected()


def test_prune_only_stale_step(database: str) -> None:
    asyncio.run(
        _execute(
            database,
            "INSERT INTO catalog_step (item_id, slug, name_en, name_pt, position) "
            "SELECT id, 'extra', 'Extra', 'Extra', 99 FROM catalog_item "
            "WHERE category = 'gang' AND slug = 'laramie-gang'",
        )
    )
    assert asyncio.run(_seed(database, DATA, prune=True)) == ["gang/laramie-gang#extra"]
    assert asyncio.run(_counts(database)) == _expected()


def test_seed_cli(
    database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RDR2_DATABASE_URL", database)
    config.get_settings.cache_clear()
    (tmp_path / "tiny.yaml").write_text(TINY, encoding="utf-8")
    try:
        assert main(["seed", str(tmp_path)]) == 0
        assert "mantidos (use --prune para remover)" in capsys.readouterr().out

        assert main(["seed", str(DATA), "--prune"]) == 0
        out = capsys.readouterr().out
        assert "removidos" in out
        assert "- mission/tiny-test-mission" in out

        assert main(["seed", str(DATA)]) == 0
        assert "fora do dataset" not in capsys.readouterr().out
    finally:
        config.get_settings.cache_clear()


def test_seed_cli_rejects_invalid_dataset(
    database: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "bad.yaml").write_text("category: nope\n", encoding="utf-8")
    assert main(["seed", str(tmp_path)]) == 1
    assert "Dataset inválido" in capsys.readouterr().err
