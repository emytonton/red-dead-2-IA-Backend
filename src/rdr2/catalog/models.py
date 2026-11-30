"""Tabelas do catálogo (populadas a partir do dataset curado pelo comando `seed`)."""

from sqlalchemy import Boolean, ForeignKey, Index, String, Text, UniqueConstraint, false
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
    steps: Mapped[list["CatalogStep"]] = relationship(
        lazy="selectin", order_by="CatalogStep.position", cascade="all, delete-orphan"
    )


class CatalogStep(Base):
    """Etapa de um item. Todo item tem ao menos uma (a implícita "done")."""

    __tablename__ = "catalog_step"
    __table_args__ = (UniqueConstraint("item_id", "slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("catalog_item.id", ondelete="CASCADE"), index=True
    )
    slug: Mapped[str] = mapped_column(String(80))
    name_en: Mapped[str] = mapped_column(String(120))
    name_pt: Mapped[str] = mapped_column(String(120))
    optional: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Unidades exigidas para a etapa contar como feita (o `target` do item, ou 1).
    required_count: Mapped[int] = mapped_column(server_default="1")
    position: Mapped[int]
