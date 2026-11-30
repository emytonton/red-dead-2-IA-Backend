import uuid
from datetime import datetime
from typing import Literal

from rdr2.catalog.dataset import Category, Chapter
from rdr2.core.schemas import ApiModel

Language = Literal["pt", "en"]


class SettingsIn(ApiModel):
    current_chapter: Chapter | None = None
    language: Language = "pt"


class SettingsOut(SettingsIn):
    pass


class ExportedProgress(ApiModel):
    category: Category
    slug: str
    step: str
    count: int
    updated_at: datetime


class DataExport(ApiModel):
    user_id: uuid.UUID
    exported_at: datetime
    settings: SettingsOut
    progress: list[ExportedProgress]
