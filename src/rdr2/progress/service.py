"""Regras de progresso: validação de quantidades e cálculo de porcentagens."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.dataset import Category
from rdr2.catalog.models import CatalogItem
from rdr2.catalog.repository import ItemFilters
from rdr2.catalog.schemas import ItemOut
from rdr2.core.schemas import Page
from rdr2.progress import repository
from rdr2.progress.models import UserProgress
from rdr2.progress.schemas import (
    BulkIn,
    BulkOut,
    CategoryProgress,
    ProgressIn,
    ProgressOut,
    ProgressSummary,
)


class ItemNotFoundError(Exception):
    def __init__(self, item_ids: list[int]) -> None:
        super().__init__(f"itens inexistentes: {item_ids}")
        self.item_ids = item_ids


class InvalidCountError(Exception):
    def __init__(self, item_id: int, maximum: int) -> None:
        super().__init__(f"item {item_id}: 'count' deve ficar entre 1 e {maximum}")
        self.item_id = item_id
        self.maximum = maximum


def _count_for(item: CatalogItem, requested: int | None) -> int:
    if requested is None:
        return item.required_count
    if requested > item.required_count:
        raise InvalidCountError(item.id, item.required_count)
    return requested


def _out(entry: UserProgress, item: CatalogItem) -> ProgressOut:
    return ProgressOut(
        item_id=entry.item_id,
        count=entry.count,
        completed=entry.count >= item.required_count,
        updated_at=entry.updated_at,
    )


def _percent(done: int, total: int) -> float:
    return round(100 * done / total, 1) if total else 0.0


async def list_progress(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters
) -> list[ProgressOut]:
    return [
        _out(entry, item)
        for entry, item in await repository.list_entries(session, user_id, filters)
    ]


async def set_progress(
    session: AsyncSession, user_id: uuid.UUID, item_id: int, data: ProgressIn
) -> ProgressOut:
    items = await repository.existing_items(session, [item_id])
    if item_id not in items:
        raise ItemNotFoundError([item_id])
    await repository.upsert(session, user_id, {item_id: _count_for(items[item_id], data.count)})
    await session.commit()
    entry = await repository.get_entry(session, user_id, item_id)
    if entry is None:  # acabou de ser gravado; só falha se o banco mudar no meio
        raise RuntimeError("progresso não encontrado após gravar")
    await session.refresh(entry)
    return _out(entry, items[item_id])


async def clear_progress(session: AsyncSession, user_id: uuid.UUID, item_id: int) -> None:
    await repository.remove(session, user_id, [item_id])
    await session.commit()


async def bulk(session: AsyncSession, user_id: uuid.UUID, data: BulkIn) -> BulkOut:
    ids = sorted({entry.item_id for entry in data.set} | set(data.unset))
    items = await repository.existing_items(session, ids)
    if missing_ids := [item_id for item_id in ids if item_id not in items]:
        raise ItemNotFoundError(missing_ids)
    counts = {entry.item_id: _count_for(items[entry.item_id], entry.count) for entry in data.set}
    unset = [item_id for item_id in data.unset if item_id not in counts]
    await repository.upsert(session, user_id, counts)
    removed = await repository.remove(session, user_id, unset)
    await session.commit()
    return BulkOut(updated=len(counts), removed=removed)


async def summary(session: AsyncSession, user_id: uuid.UUID) -> ProgressSummary:
    rows = {
        category: (total, done)
        for category, total, done in await repository.summary(session, user_id)
    }
    categories = [
        CategoryProgress(
            category=category,
            total=rows[category.value][0],
            completed=rows[category.value][1],
            percent=_percent(rows[category.value][1], rows[category.value][0]),
        )
        for category in Category
        if category.value in rows
    ]
    total = sum(c.total for c in categories)
    done = sum(c.completed for c in categories)
    return ProgressSummary(
        total=total, completed=done, percent=_percent(done, total), categories=categories
    )


async def missing(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters, *, limit: int, offset: int
) -> Page[ItemOut]:
    rows, total = await repository.missing(session, user_id, filters, limit=limit, offset=offset)
    return Page[ItemOut](
        items=[ItemOut.model_validate(row) for row in rows], total=total, limit=limit, offset=offset
    )
