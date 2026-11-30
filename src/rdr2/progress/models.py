"""Progresso do usuário: uma linha por item marcado."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from rdr2.db.base import Base


class UserProgress(Base):
    """Item marcado pelo usuário.

    `count` guarda quantas unidades foram feitas. Para itens sem `target` é sempre 1; para
    requisitos de 100% com quantidade (ex.: "descubra 50 animais") vai de 1 até o `target`.
    """

    __tablename__ = "user_progress"
    __table_args__ = (CheckConstraint("count >= 1", name="count_positive"),)

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("catalog_item.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    count: Mapped[int] = mapped_column(default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
