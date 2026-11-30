"""Consultas de progresso. Toda função recebe o `user_id` e filtra por ele."""

import uuid
from collections.abc import Sequence

from sqlalchemy import Integer, and_, case, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.models import CatalogItem
from rdr2.catalog.repository import ORDERING, ItemFilters, apply_filters
from rdr2.progress.models import UserProgress

_REQUIRED = func.coalesce(CatalogItem.target, 1)


def _join_user(user_id: uuid.UUID):  # type: ignore[no-untyped-def]
    return and_(UserProgress.item_id == CatalogItem.id, UserProgress.user_id == user_id)


async def list_entries(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters
) -> Sequence[tuple[UserProgress, CatalogItem]]:
    stmt = apply_filters(select(CatalogItem), filters).add_columns(UserProgress)
    stmt = stmt.join(UserProgress, _join_user(user_id)).order_by(*ORDERING)
    return [(progress, item) for item, progress in (await session.execute(stmt)).tuples()]


async def get_entry(session: AsyncSession, user_id: uuid.UUID, item_id: int) -> UserProgress | None:
    return await session.get(UserProgress, (user_id, item_id))


async def upsert(session: AsyncSession, user_id: uuid.UUID, counts: dict[int, int]) -> None:
    if not counts:
        return
    stmt = insert(UserProgress).values(
        [
            {"user_id": user_id, "item_id": item_id, "count": count}
            for item_id, count in counts.items()
        ]
    )
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "item_id"],
            set_={"count": stmt.excluded.count, "updated_at": func.now()},
        )
    )


async def remove(session: AsyncSession, user_id: uuid.UUID, item_ids: Sequence[int]) -> int:
    if not item_ids:
        return 0
    result = await session.execute(
        delete(UserProgress).where(
            UserProgress.user_id == user_id, UserProgress.item_id.in_(item_ids)
        )
    )
    return int(result.rowcount)  # type: ignore[attr-defined]


async def summary(session: AsyncSession, user_id: uuid.UUID) -> Sequence[tuple[str, int, int]]:
    """(categoria, total de itens, itens concluídos) para o usuário."""
    done = func.sum(case((UserProgress.count >= _REQUIRED, 1), else_=0)).cast(Integer)
    stmt = (
        select(CatalogItem.category, func.count(CatalogItem.id), func.coalesce(done, 0))
        .outerjoin(UserProgress, _join_user(user_id))
        .group_by(CatalogItem.category)
    )
    return (await session.execute(stmt)).tuples().all()


async def missing(
    session: AsyncSession, user_id: uuid.UUID, filters: ItemFilters, *, limit: int, offset: int
) -> tuple[Sequence[CatalogItem], int]:
    stmt = apply_filters(select(CatalogItem), filters).outerjoin(UserProgress, _join_user(user_id))
    stmt = stmt.where(func.coalesce(UserProgress.count, 0) < _REQUIRED)
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = await session.scalars(stmt.order_by(*ORDERING).limit(limit).offset(offset))
    return rows.all(), total or 0


async def existing_items(session: AsyncSession, item_ids: Sequence[int]) -> dict[int, CatalogItem]:
    rows = await session.scalars(select(CatalogItem).where(CatalogItem.id.in_(item_ids)))
    return {item.id: item for item in rows}
