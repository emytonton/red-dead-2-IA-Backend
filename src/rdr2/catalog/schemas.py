from rdr2.catalog.dataset import Category, Chapter
from rdr2.core.schemas import ApiModel


class GroupOut(ApiModel):
    slug: str
    name_en: str
    name_pt: str | None


class GroupSummary(GroupOut):
    total: int


class CategorySummary(ApiModel):
    category: Category
    total: int
    groups: list[GroupSummary]


class ItemOut(ApiModel):
    id: int
    category: Category
    slug: str
    name_en: str
    name_pt: str | None
    description_en: str | None
    description_pt: str | None
    group: GroupOut | None
    region: str | None
    chapter: Chapter | None
    order: int | None
    parts: int | None
    target: int | None
    tags: list[str]
    source_url: str | None
