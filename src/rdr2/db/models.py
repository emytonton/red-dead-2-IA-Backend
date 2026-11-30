"""Importa todos os modelos, para o Alembic e os testes enxergarem a metadata completa."""

from rdr2.catalog.models import CatalogGroup, CatalogItem, CatalogStep
from rdr2.db.base import Base
from rdr2.progress.models import UserStepProgress
from rdr2.users.models import UserSettings

__all__ = ["Base", "CatalogGroup", "CatalogItem", "CatalogStep", "UserSettings", "UserStepProgress"]
