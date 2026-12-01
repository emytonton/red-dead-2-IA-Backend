"""Regras de progresso: etapas, validação de quantidades e cálculo de porcentagens."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.dataset import TRACKED_CATEGORIES, Category
from rdr2.catalog.models import CatalogItem, CatalogStep
from rdr2.catalog.repository import ItemFilters
from rdr2.catalog.schemas import ItemOut
from rdr2.core.schemas import Page
from rdr2.progress import repository
from rdr2.progress.schemas import (
    BulkIn,
    BulkOut,
    CategoryProgress,
    ProgressIn,
    ProgressOut,
    ProgressSummary,
    StepProgressOut,
)


class NotFoundError(Exception):
    def __init__(self, message: str, ids: list[int]) -> None:
        super().__init__(f"{message}: {ids}")


class InvalidCountError(Exception):
    pass


class UntrackedError(InvalidCountError):
    """Item de categoria sem progresso (ex.: personagens)."""


def _check_tracked(item: CatalogItem) -> None:
    if item.category not in TRACKED_CATEGORIES:
        raise UntrackedError(f"item {item.id} não tem progresso (categoria {item.category})")


def _check_count(step: CatalogStep, requested: int | None) -> int:
    if requested is None:
        return step.required_count
    if requested > step.required_count:
        raise InvalidCountError(f"'count' da etapa {step.id} vai de 1 a {step.required_count}")
    return requested


def _item_counts(item: CatalogItem, requested: int | None) -> dict[int, int]:
    """Marca todas as etapas obrigatórias do item. `count` só vale em itens de etapa única."""
    _check_tracked(item)
    if requested is not None and len(item.steps) != 1:
        raise InvalidCountError(f"item {item.id} tem várias etapas: marque cada etapa")
    return {step.id: _check_count(step, requested) for step in item.steps if not step.optional}


def _percent(done: int, total: int) -> float:
    return round(100 * done / total, 1) if total else 0.0


async def _progress(
    session: AsyncSession, user_id: uuid.UUID, items: list[CatalogItem]
) -> list[ProgressOut]:
    marks = await repository.step_progress(
        session, user_id, [step.id for item in items for step in item.steps]
    )
    result = []
    for item in items:
        steps = [
            StepProgressOut(
                step_id=step.id,
                slug=step.slug,
                count=marks[step.id].count if step.id in marks else 0,
                completed=step.id in marks and marks[step.id].count >= step.required_count,
            )
            for step in item.steps
        ]
        required = [out for out, step in zip(steps, item.steps, strict=True) if not step.optional]
        dates = [marks[step.id].updated_at for step in item.steps if step.id in marks]
        result.append(
            ProgressOut(
                item_id=item.id,
                completed=all(out.completed for out in required),
                steps=steps,
                updated_at=max(dates, default=None),
            )
        )
    return result


async def _item(session: AsyncSession, item_id: int) -> CatalogItem:
    items = await repository.items_by_id(session, [item_id])
    if item_id not in items:
        raise NotFoundError("Itens não encontrados", [item_id])
    return items[item_id]


async def list_progress(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters
) -> list[ProgressOut]:
    items = list(await repository.marked_items(session, user_id, filters))
    return await _progress(session, user_id, items)


async def set_item(
    session: AsyncSession, user_id: uuid.UUID, item_id: int, data: ProgressIn
) -> ProgressOut:
    item = await _item(session, item_id)
    await repository.upsert(session, user_id, _item_counts(item, data.count))
    await session.commit()
    return (await _progress(session, user_id, [item]))[0]


async def clear_item(session: AsyncSession, user_id: uuid.UUID, item_id: int) -> None:
    await repository.remove_items(session, user_id, [item_id])
    await session.commit()


async def set_step(
    session: AsyncSession, user_id: uuid.UUID, step_id: int, data: ProgressIn
) -> ProgressOut:
    step = await repository.get_step(session, step_id)
    if step is None:
        raise NotFoundError("Etapas não encontradas", [step_id])
    item = await _item(session, step.item_id)
    _check_tracked(item)
    await repository.upsert(session, user_id, {step.id: _check_count(step, data.count)})
    await session.commit()
    return (await _progress(session, user_id, [item]))[0]


async def clear_step(session: AsyncSession, user_id: uuid.UUID, step_id: int) -> None:
    await repository.remove_steps(session, user_id, [step_id])
    await session.commit()


async def bulk(session: AsyncSession, user_id: uuid.UUID, data: BulkIn) -> BulkOut:
    ids = sorted({entry.item_id for entry in data.set} | set(data.unset))
    items = await repository.items_by_id(session, ids)
    if missing_ids := [item_id for item_id in ids if item_id not in items]:
        raise NotFoundError("Itens não encontrados", missing_ids)
    counts: dict[int, int] = {}
    for entry in data.set:
        counts |= _item_counts(items[entry.item_id], entry.count)
    to_set = {entry.item_id for entry in data.set}
    unset = [item_id for item_id in data.unset if item_id not in to_set]
    await repository.upsert(session, user_id, counts)
    removed = await repository.remove_items(session, user_id, unset)
    await session.commit()
    return BulkOut(updated=len(to_set), removed=removed)


async def summary(session: AsyncSession, user_id: uuid.UUID) -> ProgressSummary:
    rows = {row[0]: row[1:] for row in await repository.summary(session, user_id)}
    categories = [
        CategoryProgress(
            category=category,
            total=rows[category.value][0],
            completed=rows[category.value][1],
            percent=_percent(rows[category.value][1], rows[category.value][0]),
            steps_total=rows[category.value][2],
            steps_completed=rows[category.value][3],
        )
        for category in Category
        if category.value in rows and category in TRACKED_CATEGORIES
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
