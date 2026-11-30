"""Carrega o dataset curado no banco (upsert idempotente por categoria + slug).

Itens e etapas que saíram do dataset não são apagados por padrão, porque isso apaga o progresso
dos usuários neles (ON DELETE CASCADE). Use `prune=True` só quando isso for intencional.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Table, delete, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.dataset import DatasetFile, Item
from rdr2.catalog.models import CatalogGroup, CatalogItem, CatalogStep
from rdr2.ingestion.dataset_loader import Dataset

Row = dict[str, Any]
# Lotes bem abaixo do limite de parâmetros do Postgres (32767).
BATCH = 500


@dataclass(frozen=True)
class SeedReport:
    groups: int
    items: int
    steps: int
    stale: list[str]
    """Itens (`categoria/slug`) e etapas (`categoria/slug#etapa`) que saíram do dataset."""
    pruned: bool


async def _upsert(session: AsyncSession, table: Any, rows: Sequence[Row], keys: list[str]) -> None:
    if not rows:
        return
    columns: Table = table.__table__
    update = [c for c in rows[0] if c not in keys]
    for start in range(0, len(rows), BATCH):
        stmt = insert(columns).values(list(rows[start : start + BATCH]))
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=keys, set_={c: stmt.excluded[c] for c in update}
            )
        )


def _group_row(category: str, group: Any) -> Row:
    return {
        "category": category,
        "slug": group.slug,
        "name_en": group.name_en,
        "name_pt": group.name_pt,
        "source_url": str(group.source_url) if group.source_url else None,
    }


def _item_row(category: str, item: Item, position: int, group_id: int | None) -> Row:
    return {
        "category": category,
        "slug": item.slug,
        "group_id": group_id,
        "name_en": item.name_en,
        "name_pt": item.name_pt,
        "description_en": item.description_en,
        "description_pt": item.description_pt,
        "region": item.region,
        "chapter": item.chapter.value if item.chapter else None,
        "order": item.order,
        "parts": item.parts,
        "target": item.target,
        "tags": sorted(tag.value for tag in item.tags),
        "source_url": str(item.source_url) if item.source_url else None,
        "position": position,
    }


def _step_rows(file: DatasetFile, item: Item, item_id: int) -> list[Row]:
    return [
        {
            "item_id": item_id,
            "slug": step.slug,
            "name_en": step.name_en,
            "name_pt": step.name_pt,
            "optional": step.optional,
            # O dataset garante que itens com `target` têm uma única etapa.
            "required_count": item.target or 1,
            "position": position,
        }
        for position, step in enumerate(file.steps_for(item), start=1)
    ]


async def seed_catalog(
    session: AsyncSession, dataset: Dataset, *, prune: bool = False
) -> SeedReport:
    files = list(dataset.files.values())

    group_rows = [_group_row(f.category.value, g) for f in files for g in f.groups]
    await _upsert(session, CatalogGroup, group_rows, ["category", "slug"])
    group_ids = {
        (category, slug): group_id
        for group_id, category, slug in await session.execute(
            select(CatalogGroup.id, CatalogGroup.category, CatalogGroup.slug)
        )
    }

    item_rows: list[Row] = []
    positions: dict[str, int] = {}
    for file in files:
        category = file.category.value
        for item in file.items:
            positions[category] = positions.get(category, 0) + 1
            group_id = group_ids[(category, item.group)] if item.group else None
            item_rows.append(_item_row(category, item, positions[category], group_id))
    await _upsert(session, CatalogItem, item_rows, ["category", "slug"])
    item_ids = {
        (category, slug): item_id
        for item_id, category, slug in await session.execute(
            select(CatalogItem.id, CatalogItem.category, CatalogItem.slug)
        )
    }

    step_rows = [
        row
        for file in files
        for item in file.items
        for row in _step_rows(file, item, item_ids[(file.category.value, item.slug)])
    ]
    await _upsert(session, CatalogStep, step_rows, ["item_id", "slug"])

    stale = await _stale(session, item_rows, step_rows, prune=prune)
    await session.commit()
    return SeedReport(
        groups=len(group_rows),
        items=len(item_rows),
        steps=len(step_rows),
        stale=stale,
        pruned=prune,
    )


async def _stale(
    session: AsyncSession, item_rows: list[Row], step_rows: list[Row], *, prune: bool
) -> list[str]:
    wanted_items = {(row["category"], row["slug"]) for row in item_rows}
    wanted_steps = {(row["item_id"], row["slug"]) for row in step_rows}

    stale_items = [
        (category, slug)
        for category, slug in await session.execute(select(CatalogItem.category, CatalogItem.slug))
        if (category, slug) not in wanted_items
    ]
    labels = [f"{category}/{slug}" for category, slug in stale_items]

    # Etapas que saíram de itens que continuam no dataset.
    stale_steps: list[int] = []
    rows = await session.execute(
        select(
            CatalogStep.id,
            CatalogStep.item_id,
            CatalogStep.slug,
            CatalogItem.category,
            CatalogItem.slug,
        ).join(CatalogItem, CatalogItem.id == CatalogStep.item_id)
    )
    for step_id, item_id, step_slug, category, item_slug in rows:
        if (category, item_slug) in wanted_items and (item_id, step_slug) not in wanted_steps:
            stale_steps.append(step_id)
            labels.append(f"{category}/{item_slug}#{step_slug}")

    if prune:
        if stale_steps:
            await session.execute(delete(CatalogStep).where(CatalogStep.id.in_(stale_steps)))
        if stale_items:
            await session.execute(
                delete(CatalogItem).where(
                    tuple_(CatalogItem.category, CatalogItem.slug).in_(set(stale_items))
                )
            )
    return sorted(labels)
