"""Tabelas do catálogo (populadas a partir do dataset curado pelo comando `seed`)."""

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from rdr2.db.base import Base


class CatalogGroup(Base):
    __tablename__ = "catalog_group"
    __table_args__ = (UniqueConstraint("category", "slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(40))
    slug: Mapped[str] = mapped_column(String(80))
    name_en: Mapped[str] = mapped_column(String(120))
    name_pt: Mapped[str | None] = mapped_column(String(120))
    source_url: Mapped[str | None] = mapped_column(String(500))


class CatalogItem(Base):
    __tablename__ = "catalog_item"
    __table_args__ = (
        UniqueConstraint("category", "slug"),
        Index("ix_catalog_item_category_position", "category", "position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(40))
    slug: Mapped[str] = mapped_column(String(80))
    group_id: Mapped[int | None] = mapped_column(
        ForeignKey("catalog_group.id", ondelete="SET NULL"), index=True
    )
    name_en: Mapped[str] = mapped_column(String(120))
    name_pt: Mapped[str | None] = mapped_column(String(120))
    description_en: Mapped[str | None] = mapped_column(Text)
    description_pt: Mapped[str | None] = mapped_column(Text)
    region: Mapped[str | None] = mapped_column(String(120))
    chapter: Mapped[str | None] = mapped_column(String(20))
    order: Mapped[int | None]
    parts: Mapped[int | None]
    target: Mapped[int | None]
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(40)), default=list)
    source_url: Mapped[str | None] = mapped_column(String(500))
    # Ordem estável de exibição dentro da categoria (posição no dataset).
    position: Mapped[int]

    group: Mapped[CatalogGroup | None] = relationship(lazy="joined")

    @property
    def required_count(self) -> int:
        """Quantas unidades o item exige para contar como concluído."""
        return self.target or 1
