from datetime import datetime
from typing import Annotated

from pydantic import Field

from rdr2.catalog.dataset import Category
from rdr2.core.schemas import ApiModel

ItemId = Annotated[int, Field(ge=1)]
MAX_BULK = 500


class ProgressIn(ApiModel):
    count: Annotated[int, Field(ge=1, le=10_000)] | None = None
    """Unidades feitas (só em itens/etapas com quantidade). Omitido: marca como feito."""


class StepProgressOut(ApiModel):
    step_id: int
    slug: str
    count: int
    """0 = não marcada."""
    completed: bool


class ProgressOut(ApiModel):
    item_id: int
    completed: bool
    """Todas as etapas obrigatórias feitas."""
    steps: list[StepProgressOut]
    updated_at: datetime | None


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
    steps_total: int
    """Etapas obrigatórias da categoria (ex.: estudar + esfolar de cada animal)."""
    steps_completed: int


class ProgressSummary(ApiModel):
    total: int
    completed: int
    percent: float
    categories: list[CategoryProgress]
