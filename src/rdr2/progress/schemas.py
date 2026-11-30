from datetime import datetime
from typing import Annotated

from pydantic import Field

from rdr2.catalog.dataset import Category
from rdr2.core.schemas import ApiModel

ItemId = Annotated[int, Field(ge=1)]
MAX_BULK = 500


class ProgressIn(ApiModel):
    count: Annotated[int, Field(ge=1, le=10_000)] | None = None
    """Unidades feitas. Omitido: marca o item como concluído (o `target` inteiro)."""


class ProgressOut(ApiModel):
    item_id: int
    count: int
    completed: bool
    updated_at: datetime


class BulkSet(ProgressIn):
    item_id: ItemId


class BulkIn(ApiModel):
    set: Annotated[list[BulkSet], Field(default_factory=list, max_length=MAX_BULK)]
    unset: Annotated[list[ItemId], Field(default_factory=list, max_length=MAX_BULK)]


class BulkOut(ApiModel):
    updated: int
    removed: int


class CategoryProgress(ApiModel):
    category: Category
    total: int
    completed: int
    percent: float


class ProgressSummary(ApiModel):
    total: int
    completed: int
    percent: float
    categories: list[CategoryProgress]
