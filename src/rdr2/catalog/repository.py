"""Consultas ao catálogo."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.dataset import Category, Chapter
from rdr2.catalog.models import CatalogGroup, CatalogItem


@dataclass(frozen=True)
class ItemFilters:
    category: Category | None = None
    group: str | None = None
    chapter: Chapter | None = None
    search: str | None = None


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def apply_filters[S: Select[Any]](stmt: S, filters: ItemFilters) -> S:
    if filters.category:
        stmt = stmt.where(CatalogItem.category == filters.category.value)
    if filters.group:
        stmt = stmt.where(
            CatalogItem.group_id.in_(
                select(CatalogGroup.id).where(CatalogGroup.slug == filters.group)
            )
        )
    if filters.chapter:
        stmt = stmt.where(CatalogItem.chapter == filters.chapter.value)
    if filters.search:
        pattern = f"%{_escape_like(filters.search)}%"
        stmt = stmt.where(
            or_(
                CatalogItem.name_en.ilike(pattern, escape="\\"),
                CatalogItem.name_pt.ilike(pattern, escape="\\"),
            )
        )
    return stmt


ORDERING = (CatalogItem.category, CatalogItem.position)


async def list_items(
    session: AsyncSession, filters: ItemFilters, *, limit: int, offset: int
) -> tuple[Sequence[CatalogItem], int]:
    base = apply_filters(select(CatalogItem), filters)
    total = await session.scalar(select(func.count()).select_from(base.subquery()))
    rows = await session.scalars(base.order_by(*ORDERING).limit(limit).offset(offset))
    return rows.all(), total or 0


async def get_item(session: AsyncSession, item_id: int) -> CatalogItem | None:
    return await session.get(CatalogItem, item_id)


async def count_by_category(session: AsyncSession) -> dict[str, int]:
    rows = await session.execute(
        select(CatalogItem.category, func.count()).group_by(CatalogItem.category)
    )
    return dict(rows.tuples().all())


async def groups_with_counts(session: AsyncSession) -> Sequence[tuple[CatalogGroup, int]]:
    rows = await session.execute(
        select(CatalogGroup, func.count(CatalogItem.id))
        .join(CatalogItem, CatalogItem.group_id == CatalogGroup.id)
        .group_by(CatalogGroup.id)
        .order_by(CatalogGroup.category, func.min(CatalogItem.position))
    )
    return rows.tuples().all()
