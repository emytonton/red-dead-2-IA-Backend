"""Rotas de progresso. Todas exigem login e só enxergam os dados do próprio usuário."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from rdr2.auth.dependencies import CurrentUser
from rdr2.catalog.dataset import Category, Chapter
from rdr2.catalog.repository import ItemFilters
from rdr2.catalog.router import Limit, Offset
from rdr2.catalog.schemas import ItemOut
from rdr2.core.schemas import Page
from rdr2.db.session import SessionDep
from rdr2.progress import service
from rdr2.progress.schemas import BulkIn, BulkOut, ProgressIn, ProgressOut, ProgressSummary

router = APIRouter(prefix="/progress", tags=["progress"])

IdPath = Annotated[int, Path(ge=1)]


def _http_error(exc: service.NotFoundError | service.InvalidCountError) -> HTTPException:
    if isinstance(exc, service.NotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))


@router.get("/summary")
async def summary(session: SessionDep, user: CurrentUser) -> ProgressSummary:
    return await service.summary(session, user.id)


@router.get("/items")
async def list_progress(
    session: SessionDep, user: CurrentUser, category: Category | None = None
) -> list[ProgressOut]:
    return await service.list_progress(session, user.id, ItemFilters(category=category))


@router.get("/missing")
async def missing(
    session: SessionDep,
    user: CurrentUser,
    category: Category | None = None,
    group: Annotated[str | None, Query(max_length=80, pattern=r"^[a-z0-9-]+$")] = None,
    chapter: Chapter | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> Page[ItemOut]:
    filters = ItemFilters(category=category, group=group, chapter=chapter)
    return await service.missing(session, user.id, filters, limit=limit, offset=offset)


@router.put("/items/{item_id}")
async def set_item(
    session: SessionDep, user: CurrentUser, item_id: IdPath, data: ProgressIn | None = None
) -> ProgressOut:
    """Marca todas as etapas obrigatórias do item."""
    try:
        return await service.set_item(session, user.id, item_id, data or ProgressIn())
    except (service.NotFoundError, service.InvalidCountError) as exc:
        raise _http_error(exc) from exc


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def clear_item(session: SessionDep, user: CurrentUser, item_id: IdPath) -> Response:
    """Desmarca todas as etapas do item (inclusive as opcionais)."""
    await service.clear_item(session, user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/steps/{step_id}")
async def set_step(
    session: SessionDep, user: CurrentUser, step_id: IdPath, data: ProgressIn | None = None
) -> ProgressOut:
    """Marca uma etapa e devolve o progresso do item dela."""
    try:
        return await service.set_step(session, user.id, step_id, data or ProgressIn())
    except (service.NotFoundError, service.InvalidCountError) as exc:
        raise _http_error(exc) from exc


@router.delete("/steps/{step_id}", status_code=status.HTTP_204_NO_CONTENT)
async def clear_step(session: SessionDep, user: CurrentUser, step_id: IdPath) -> Response:
    await service.clear_step(session, user.id, step_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/bulk")
async def bulk(session: SessionDep, user: CurrentUser, data: BulkIn) -> BulkOut:
    try:
        return await service.bulk(session, user.id, data)
    except (service.NotFoundError, service.InvalidCountError) as exc:
        raise _http_error(exc) from exc
