"""Carrega o dataset curado no banco (upsert idempotente por categoria + slug).

Itens que saíram do dataset não são apagados por padrão, porque apagar um item apaga o progresso
dos usuários nele (ON DELETE CASCADE). Use `prune=True` só quando isso for intencional.
"""

from dataclasses import dataclass

from sqlalchemy import delete, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.models import CatalogGroup, CatalogItem
from rdr2.ingestion.dataset_loader import Dataset


@dataclass(frozen=True)
class SeedReport:
    groups: int
    items: int
    stale: list[str]
    pruned: bool


async def seed_catalog(
    session: AsyncSession, dataset: Dataset, *, prune: bool = False
) -> SeedReport:
    group_rows: list[dict[str, object]] = []
    item_rows: list[dict[str, object]] = []
    positions: dict[str, int] = {}

    for file in dataset.files.values():
        category = file.category.value
        for group in file.groups:
            group_rows.append(
                {
                    "category": category,
                    "slug": group.slug,
                    "name_en": group.name_en,
                    "name_pt": group.name_pt,
                    "source_url": str(group.source_url) if group.source_url else None,
                }
            )
        for item in file.items:
            positions[category] = positions.get(category, 0) + 1
            item_rows.append(
                {
                    "category": category,
                    "slug": item.slug,
                    "group_slug": item.group,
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
                    "position": positions[category],
                }
            )

    if group_rows:
        stmt = insert(CatalogGroup).values(group_rows)
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=["category", "slug"],
                set_={c: stmt.excluded[c] for c in ("name_en", "name_pt", "source_url")},
            )
        )

    group_ids = {
        (category, slug): group_id
        for group_id, category, slug in (
            await session.execute(select(CatalogGroup.id, CatalogGroup.category, CatalogGroup.slug))
        ).all()
    }
    for row in item_rows:
        group_slug = row.pop("group_slug")
        row["group_id"] = group_ids[(str(row["category"]), str(group_slug))] if group_slug else None

    # Lotes menores que o limite de parâmetros do Postgres (32767).
    updatable = [c for c in item_rows[0] if c not in ("category", "slug")] if item_rows else []
    for start in range(0, len(item_rows), 500):
        stmt = insert(CatalogItem).values(item_rows[start : start + 500])
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=["category", "slug"],
                set_={c: stmt.excluded[c] for c in updatable},
            )
        )

    wanted = {(str(row["category"]), str(row["slug"])) for row in item_rows}
    existing = (await session.execute(select(CatalogItem.category, CatalogItem.slug))).all()
    stale = sorted(
        f"{category}/{slug}" for category, slug in existing if (category, slug) not in wanted
    )
    if prune and stale:
        keys = [tuple(key.split("/", 1)) for key in stale]
        await session.execute(
            delete(CatalogItem).where(tuple_(CatalogItem.category, CatalogItem.slug).in_(keys))
        )

    await session.commit()
    return SeedReport(groups=len(group_rows), items=len(item_rows), stale=stale, pruned=prune)
