"""Preferências, exportação e exclusão dos dados do usuário (LGPD)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from rdr2.catalog.models import CatalogItem, CatalogStep
from rdr2.progress.models import UserStepProgress
from rdr2.users.models import UserSettings
from rdr2.users.schemas import DataExport, ExportedProgress, SettingsIn, SettingsOut


async def get_settings(session: AsyncSession, user_id: uuid.UUID) -> SettingsOut:
    row = await session.get(UserSettings, user_id)
    if row is None:
        return SettingsOut()
    return SettingsOut.model_validate(row)


async def update_settings(
    session: AsyncSession, user_id: uuid.UUID, data: SettingsIn
) -> SettingsOut:
    values = {
        "current_chapter": data.current_chapter.value if data.current_chapter else None,
        "language": data.language,
    }
    stmt = insert(UserSettings).values(user_id=user_id, **values)
    await session.execute(stmt.on_conflict_do_update(index_elements=["user_id"], set_=values))
    await session.commit()
    return SettingsOut.model_validate(data)


async def export_data(session: AsyncSession, user_id: uuid.UUID) -> DataExport:
    rows = await session.execute(
        select(
            CatalogItem.category,
            CatalogItem.slug,
            CatalogStep.slug,
            UserStepProgress.count,
            UserStepProgress.updated_at,
        )
        .join(CatalogStep, CatalogStep.id == UserStepProgress.step_id)
        .join(CatalogItem, CatalogItem.id == CatalogStep.item_id)
        .where(UserStepProgress.user_id == user_id)
        .order_by(CatalogItem.category, CatalogItem.position, CatalogStep.position)
    )
    return DataExport(
        user_id=user_id,
        exported_at=datetime.now(UTC),
        settings=await get_settings(session, user_id),
        progress=[
            ExportedProgress(
                category=category, slug=slug, step=step, count=count, updated_at=updated_at
            )
            for category, slug, step, count, updated_at in rows.all()
        ],
    )


async def delete_data(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(delete(UserStepProgress).where(UserStepProgress.user_id == user_id))
    await session.execute(delete(UserSettings).where(UserSettings.user_id == user_id))
    await session.commit()
