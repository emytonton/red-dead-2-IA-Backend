"""Regras de leitura do catálogo."""

from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog import repository
from rdr2.catalog.dataset import Category
from rdr2.catalog.schemas import CategorySummary, GroupSummary, ItemOut
from rdr2.core.schemas import Page


async def categories(session: AsyncSession) -> list[CategorySummary]:
    totals = await repository.count_by_category(session)
    groups: dict[str, list[GroupSummary]] = {}
    for group, total in await repository.groups_with_counts(session):
        groups.setdefault(group.category, []).append(
            GroupSummary(slug=group.slug, name_en=group.name_en, name_pt=group.name_pt, total=total)
        )
    # Ordem fixa (a do enum), para o front montar menus estáveis.
    return [
        CategorySummary(
            category=category, total=totals[category.value], groups=groups.get(category, [])
        )
        for category in Category
        if category.value in totals
    ]


async def items(
    session: AsyncSession, filters: repository.ItemFilters, *, limit: int, offset: int
) -> Page[ItemOut]:
    rows, total = await repository.list_items(session, filters, limit=limit, offset=offset)
    return Page[ItemOut](
        items=[ItemOut.model_validate(row) for row in rows], total=total, limit=limit, offset=offset
    )
