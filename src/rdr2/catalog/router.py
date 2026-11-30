"""Rotas públicas do catálogo (não exigem login)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from rdr2.catalog import repository, service
from rdr2.catalog.dataset import Category, Chapter
from rdr2.catalog.schemas import CategorySummary, ItemOut
from rdr2.core.schemas import Page
from rdr2.db.session import SessionDep

router = APIRouter(prefix="/catalog", tags=["catalog"])

Limit = Annotated[int, Query(ge=1, le=500)]
Offset = Annotated[int, Query(ge=0, le=100_000)]


@router.get("/categories")
async def list_categories(session: SessionDep) -> list[CategorySummary]:
    return await service.categories(session)


@router.get("/items")
async def list_items(
    session: SessionDep,
    category: Category | None = None,
    group: Annotated[str | None, Query(max_length=80, pattern=r"^[a-z0-9-]+$")] = None,
    chapter: Chapter | None = None,
    q: Annotated[str | None, Query(min_length=2, max_length=80)] = None,
    limit: Limit = 100,
    offset: Offset = 0,
) -> Page[ItemOut]:
    filters = repository.ItemFilters(category=category, group=group, chapter=chapter, search=q)
    return await service.items(session, filters, limit=limit, offset=offset)


@router.get("/items/{item_id}")
async def get_item(session: SessionDep, item_id: Annotated[int, Path(ge=1)]) -> ItemOut:
    item = await repository.get_item(session, item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item não encontrado.")
    return ItemOut.model_validate(item)
