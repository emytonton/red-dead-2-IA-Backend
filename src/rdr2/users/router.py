"""Rotas do próprio usuário. Exigem login."""

from fastapi import APIRouter, Response, status

from rdr2.auth.dependencies import CurrentUser
from rdr2.db.session import SessionDep
from rdr2.users import service
from rdr2.users.schemas import DataExport, SettingsIn, SettingsOut

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/settings")
async def get_settings(session: SessionDep, user: CurrentUser) -> SettingsOut:
    return await service.get_settings(session, user.id)


@router.put("/settings")
async def update_settings(session: SessionDep, user: CurrentUser, data: SettingsIn) -> SettingsOut:
    return await service.update_settings(session, user.id, data)


@router.get("/export")
async def export_data(session: SessionDep, user: CurrentUser) -> DataExport:
    return await service.export_data(session, user.id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_data(session: SessionDep, user: CurrentUser) -> Response:
    """Apaga progresso e preferências. A conta de login (Supabase) é removida à parte."""
    await service.delete_data(session, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
