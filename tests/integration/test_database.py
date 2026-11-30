"""Migrações e seed contra o banco real."""

import asyncio

from alembic import command
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine

from rdr2.catalog.models import CatalogItem
from rdr2.db.session import create_sessionmaker
from rdr2.ingestion.dataset_loader import load_dataset
from rdr2.ingestion.seed import seed_catalog
from tests.integration.conftest import ROOT, alembic_config, pytestmark  # noqa: F401


def test_migrations_match_models(database: str) -> None:
    # Falha se algum modelo mudou sem uma migração correspondente.
    command.check(alembic_config())


def test_seed_is_idempotent(database: str) -> None:
    async def run() -> tuple[int, list[str]]:
        engine = create_async_engine(database)
        async with create_sessionmaker(engine)() as session:
            report = await seed_catalog(session, load_dataset(ROOT / "data"))
            total = await session.scalar(select(func.count()).select_from(CatalogItem))
        await engine.dispose()
        return total or 0, report.stale

    total, stale = asyncio.run(run())
    assert total == sum(load_dataset(ROOT / "data").counts().values())
    assert stale == []
