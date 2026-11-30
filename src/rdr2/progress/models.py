"""Progresso do usuário: uma linha por etapa marcada."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from rdr2.db.base import Base


class UserStepProgress(Base):
    """Etapa marcada pelo usuário.

    `count` guarda quantas unidades foram feitas: 1 na maioria das etapas; até o `required_count`
    em requisitos com quantidade (ex.: "descubra 50 animais"). Um item está completo quando todas
    as suas etapas obrigatórias têm `count >= required_count`.
    """

    __tablename__ = "user_step_progress"
    __table_args__ = (CheckConstraint("count >= 1", name="count_positive"),)

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    step_id: Mapped[int] = mapped_column(
        ForeignKey("catalog_step.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    count: Mapped[int] = mapped_column(default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
