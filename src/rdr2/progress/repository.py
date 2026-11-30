"""Consultas de progresso. Toda função recebe o `user_id` e filtra por ele."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Integer, Subquery, and_, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.dataset import TRACKED_CATEGORIES
from rdr2.catalog.models import CatalogItem, CatalogStep
from rdr2.catalog.repository import ORDERING, ItemFilters, apply_filters
from rdr2.progress.models import UserStepProgress


def _step_done() -> ColumnElement[bool]:
    return UserStepProgress.count >= CatalogStep.required_count


def item_state(user_id: uuid.UUID) -> Subquery:
    """Por item: etapas obrigatórias (`required`) e quantas delas o usuário já fez (`done`)."""
    required = ~CatalogStep.optional
    return (
        select(
            CatalogStep.item_id.label("item_id"),
            func.count().filter(required).label("required"),
            func.count().filter(and_(required, _step_done())).label("done"),
        )
        .outerjoin(
            UserStepProgress,
            and_(UserStepProgress.step_id == CatalogStep.id, UserStepProgress.user_id == user_id),
        )
        .group_by(CatalogStep.item_id)
        .subquery()
    )


async def items_by_id(session: AsyncSession, item_ids: Sequence[int]) -> dict[int, CatalogItem]:
    rows = await session.scalars(select(CatalogItem).where(CatalogItem.id.in_(item_ids)))
    return {item.id: item for item in rows}


async def get_step(session: AsyncSession, step_id: int) -> CatalogStep | None:
    return await session.get(CatalogStep, step_id)


async def step_progress(
    session: AsyncSession, user_id: uuid.UUID, step_ids: Sequence[int]
) -> dict[int, UserStepProgress]:
    rows = await session.scalars(
        select(UserStepProgress).where(
            UserStepProgress.user_id == user_id, UserStepProgress.step_id.in_(step_ids)
        )
    )
    return {row.step_id: row for row in rows}


async def upsert(session: AsyncSession, user_id: uuid.UUID, counts: dict[int, int]) -> None:
    if not counts:
        return
    stmt = insert(UserStepProgress).values(
        [
            {"user_id": user_id, "step_id": step_id, "count": count}
            for step_id, count in counts.items()
        ]
    )
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "step_id"],
            set_={"count": stmt.excluded.count, "updated_at": func.now()},
        )
    )


async def remove_steps(session: AsyncSession, user_id: uuid.UUID, step_ids: Sequence[int]) -> None:
    await session.execute(
        delete(UserStepProgress).where(
            UserStepProgress.user_id == user_id, UserStepProgress.step_id.in_(step_ids)
        )
    )


async def remove_items(session: AsyncSession, user_id: uuid.UUID, item_ids: Sequence[int]) -> int:
    """Apaga o progresso de todas as etapas dos itens. Retorna quantos itens tinham progresso."""
    touched = await session.scalar(
        select(func.count(func.distinct(CatalogStep.item_id)))
        .join(UserStepProgress, UserStepProgress.step_id == CatalogStep.id)
        .where(UserStepProgress.user_id == user_id, CatalogStep.item_id.in_(item_ids))
    )
    steps = select(CatalogStep.id).where(CatalogStep.item_id.in_(item_ids))
    await session.execute(
        delete(UserStepProgress).where(
            UserStepProgress.user_id == user_id, UserStepProgress.step_id.in_(steps)
        )
    )
    return touched or 0


async def marked_items(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters
) -> Sequence[CatalogItem]:
    """Itens com ao menos uma etapa marcada pelo usuário."""
    marked = (
        select(CatalogStep.item_id)
        .join(UserStepProgress, UserStepProgress.step_id == CatalogStep.id)
        .where(UserStepProgress.user_id == user_id)
    )
    stmt = apply_filters(select(CatalogItem), filters).where(CatalogItem.id.in_(marked))
    return (await session.scalars(stmt.order_by(*ORDERING))).all()


async def summary(
    session: AsyncSession, user_id: uuid.UUID
) -> list[tuple[str, int, int, int, int]]:
    """(categoria, itens, itens completos, etapas obrigatórias, etapas obrigatórias feitas)."""
    state = item_state(user_id)
    stmt = (
        select(
            CatalogItem.category,
            func.count(),
            func.count().filter(state.c.done >= state.c.required),
            func.sum(state.c.required).cast(Integer),
            func.sum(state.c.done).cast(Integer),
        )
        .join(state, state.c.item_id == CatalogItem.id)
        .group_by(CatalogItem.category)
    )
    return [
        (str(category), int(total), int(done), int(steps or 0), int(steps_done or 0))
        for category, total, done, steps, steps_done in await session.execute(stmt)
    ]


async def missing(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters, *, limit: int, offset: int
) -> tuple[Sequence[CatalogItem], int]:
    state = item_state(user_id)
    stmt = (
        apply_filters(select(CatalogItem), filters)
        .join(state, state.c.item_id == CatalogItem.id)
        .where(state.c.done < state.c.required)
        # Categorias sem progresso (ex.: personagens) nunca "faltam".
        .where(CatalogItem.category.in_([c.value for c in TRACKED_CATEGORIES]))
    )
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = await session.scalars(stmt.order_by(*ORDERING).limit(limit).offset(offset))
    return rows.all(), total or 0
