"""Etapas por item: progresso passa a ser marcado por etapa.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-30

A tabela `user_progress` é substituída por `user_step_progress`. Nenhum dado de usuário existia
em produção quando esta migração foi escrita; o downgrade recria a tabela antiga vazia.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "catalog_step",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_pt", sa.String(length=120), nullable=False),
        sa.Column("optional", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("required_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["catalog_item.id"],
            name=op.f("fk_catalog_step_item_id_catalog_item"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalog_step")),
        sa.UniqueConstraint("item_id", "slug", name=op.f("uq_catalog_step_item_id_slug")),
    )
    op.create_index(op.f("ix_catalog_step_item_id"), "catalog_step", ["item_id"])
    op.create_table(
        "user_step_progress",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("step_id", sa.Integer(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("count >= 1", name=op.f("ck_user_step_progress_count_positive")),
        sa.ForeignKeyConstraint(
            ["step_id"],
            ["catalog_step.id"],
            name=op.f("fk_user_step_progress_step_id_catalog_step"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "step_id", name=op.f("pk_user_step_progress")),
    )
    op.create_index(op.f("ix_user_step_progress_step_id"), "user_step_progress", ["step_id"])
    op.drop_index(op.f("ix_user_progress_item_id"), table_name="user_progress")
    op.drop_table("user_progress")


def downgrade() -> None:
    op.create_table(
        "user_progress",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("count >= 1", name=op.f("ck_user_progress_count_positive")),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["catalog_item.id"],
            name=op.f("fk_user_progress_item_id_catalog_item"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "item_id", name=op.f("pk_user_progress")),
    )
    op.create_index(op.f("ix_user_progress_item_id"), "user_progress", ["item_id"])
    op.drop_index(op.f("ix_user_step_progress_step_id"), table_name="user_step_progress")
    op.drop_table("user_step_progress")
    op.drop_index(op.f("ix_catalog_step_item_id"), table_name="catalog_step")
    op.drop_table("catalog_step")
