"""Schema do dataset curado (arquivos YAML em `data/`).

Cada arquivo descreve itens de uma categoria. Os campos são intencionalmente genéricos;
regras específicas de cada categoria ficam em `CATEGORY_RULES`.
"""

from collections import Counter
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, model_validator

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class Category(StrEnum):
    MISSION = "mission"
    STRANGER_MISSION = "stranger_mission"
    ANIMAL = "animal"
    FISH = "fish"
    PLANT = "plant"
    CHALLENGE = "challenge"
    CIGARETTE_CARD = "cigarette_card"
    DREAMCATCHER = "dreamcatcher"
    DINOSAUR_BONE = "dinosaur_bone"
    ROCK_CARVING = "rock_carving"
    HORSE = "horse"
    WEAPON = "weapon"
    EQUIPMENT = "equipment"
    GANG = "gang"
    GANG_HIDEOUT = "gang_hideout"
    BOUNTY = "bounty"
    TREASURE_HUNT = "treasure_hunt"
    POINT_OF_INTEREST = "point_of_interest"
    COMPLETION_REQUIREMENT = "completion_requirement"
    CHARACTER = "character"


class Chapter(StrEnum):
    CHAPTER_1 = "chapter-1"
    CHAPTER_2 = "chapter-2"
    CHAPTER_3 = "chapter-3"
    CHAPTER_4 = "chapter-4"
    CHAPTER_5 = "chapter-5"
    CHAPTER_6 = "chapter-6"
    EPILOGUE_1 = "epilogue-1"
    EPILOGUE_2 = "epilogue-2"


class Tag(StrEnum):
    OPTIONAL = "optional"
    """Missão que pode ser pulada na história."""
    HONOR = "honor"
    """Missão de honra (de estranho, mas listada nos capítulos)."""
    CUTSCENE = "cutscene"
    """Entrada que é só uma cena, sem jogabilidade."""
    LEGENDARY = "legendary"
    """Variedade lendária de um animal ou peixe."""
    MISSION_SPECIFIC = "mission_specific"
    """Só acontece durante uma missão específica."""
    EXCLUSIVE = "exclusive"
    """Conteúdo de edição especial/pré-venda."""
    UNVERIFIED = "unverified"
    """Fontes divergem; conferir no jogo."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Model):
    url: HttpUrl
    license: Name


class Group(_Model):
    """Agrupamento dentro de uma categoria (ex.: a espécie de um animal)."""

    slug: Slug
    name_en: Name
    name_pt: Name | None = None
    source_url: HttpUrl | None = None


class Step(_Model):
    """Etapa de um item (ex.: animal "estudado" e "esfolado")."""

    slug: Slug
    name_en: Name
    name_pt: Name
    optional: bool = False
    """Etapa extra: não conta para o item ficar completo (ex.: medalha de ouro)."""


DEFAULT_STEP = Step(slug="done", name_en="Done", name_pt="Concluído")
"""Etapa única implícita dos itens sem etapas próprias."""


class Item(_Model):
    slug: Slug
    name_en: Name
    name_pt: Name | None = None
    group: Slug | None = None
    description_en: Text | None = None
    description_pt: Text | None = None
    region: Name | None = None
    """Estado e/ou área do mapa onde o item fica."""
    chapter: Chapter | None = None
    order: int | None = Field(default=None, ge=1)
    parts: int | None = Field(default=None, ge=1)
    """Quantidade de partes (ex.: missões de estranho em vários encontros)."""
    target: int | None = Field(default=None, ge=1)
    """Quantidade exigida (ex.: requisito de 100% "descubra 50 espécies")."""
    tags: frozenset[Tag] = frozenset()
    steps: tuple[Slug, ...] | None = None
    """Subconjunto das etapas do arquivo; omitido = todas."""
    source_url: HttpUrl | None = None


class CategoryRules(_Model):
    requires_chapter: bool = False
    requires_order: bool = False
    requires_group: bool = False
    requires_name_pt: bool = False
    tracked: bool = True
    """`False` = só enciclopédia: sem progresso e fora da % de conclusão."""


CATEGORY_RULES: dict[Category, CategoryRules] = {
    Category.MISSION: CategoryRules(
        requires_chapter=True, requires_order=True, requires_name_pt=True
    ),
    Category.STRANGER_MISSION: CategoryRules(requires_name_pt=True),
    Category.ANIMAL: CategoryRules(requires_group=True, requires_name_pt=True),
    # Os peixes lendários não têm nome PT-BR na wiki.
    Category.FISH: CategoryRules(requires_group=True),
    Category.PLANT: CategoryRules(requires_group=True, requires_name_pt=True),
    Category.CHALLENGE: CategoryRules(
        requires_group=True, requires_order=True, requires_name_pt=True
    ),
    Category.CIGARETTE_CARD: CategoryRules(requires_group=True),
    Category.DREAMCATCHER: CategoryRules(requires_order=True, requires_name_pt=True),
    Category.DINOSAUR_BONE: CategoryRules(
        requires_group=True, requires_order=True, requires_name_pt=True
    ),
    Category.ROCK_CARVING: CategoryRules(requires_order=True, requires_name_pt=True),
    # Sem fonte PT-BR para estas listas; nomes próprios ficam no original.
    Category.HORSE: CategoryRules(),
    Category.WEAPON: CategoryRules(requires_group=True),
    Category.EQUIPMENT: CategoryRules(requires_group=True),
    Category.GANG: CategoryRules(),
    Category.GANG_HIDEOUT: CategoryRules(),
    Category.BOUNTY: CategoryRules(requires_group=True, requires_order=True),
    Category.TREASURE_HUNT: CategoryRules(),
    Category.POINT_OF_INTEREST: CategoryRules(requires_group=True),
    Category.COMPLETION_REQUIREMENT: CategoryRules(
        requires_group=True, requires_order=True, requires_name_pt=True
    ),
    # Nomes próprios; bio PT-BR só quando a wiki PT-BR tem a página.
    Category.CHARACTER: CategoryRules(requires_group=True, tracked=False),
}

TRACKED_CATEGORIES = frozenset(
    category for category, rules in CATEGORY_RULES.items() if rules.tracked
)


def _duplicates(values: list[str]) -> list[str]:
    return sorted(value for value, count in Counter(values).items() if count > 1)


class DatasetFile(_Model):
    category: Category
    source: Source
    groups: tuple[Group, ...] = ()
    steps: tuple[Step, ...] = ()
    """Etapas dos itens deste arquivo; vazio = cada item tem só a etapa implícita."""
    items: tuple[Item, ...] = Field(min_length=1)

    def steps_for(self, item: Item) -> tuple[Step, ...]:
        if not self.steps:
            return (DEFAULT_STEP,)
        if item.steps is None:
            return self.steps
        return tuple(step for step in self.steps if step.slug in item.steps)

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        rules = CATEGORY_RULES[self.category]
        errors: list[str] = []

        if dup := _duplicates([group.slug for group in self.groups]):
            errors.append(f"grupos repetidos: {dup}")
        if dup := _duplicates([item.slug for item in self.items]):
            errors.append(f"itens repetidos: {dup}")

        if dup := _duplicates([step.slug for step in self.steps]):
            errors.append(f"etapas repetidas: {dup}")
        if self.steps and all(step.optional for step in self.steps):
            errors.append("é preciso pelo menos uma etapa obrigatória")

        group_slugs = {group.slug for group in self.groups}
        step_slugs = {step.slug for step in self.steps}
        for item in self.items:
            if item.steps is not None:
                if unknown := sorted(set(item.steps) - step_slugs):
                    errors.append(f"{item.slug}: etapas desconhecidas {unknown}")
                elif all(step.optional for step in self.steps_for(item)):
                    errors.append(f"{item.slug}: precisa de pelo menos uma etapa obrigatória")
            if item.target is not None and len(self.steps_for(item)) > 1:
                errors.append(f"{item.slug}: itens com 'target' não podem ter várias etapas")
            if rules.requires_chapter and item.chapter is None:
                errors.append(f"{item.slug}: 'chapter' é obrigatório em {self.category}")
            if rules.requires_order and item.order is None:
                errors.append(f"{item.slug}: 'order' é obrigatório em {self.category}")
            if rules.requires_group and item.group is None:
                errors.append(f"{item.slug}: 'group' é obrigatório em {self.category}")
            if rules.requires_name_pt and item.name_pt is None:
                errors.append(f"{item.slug}: 'name_pt' é obrigatório em {self.category}")
            if item.group is not None and item.group not in group_slugs:
                errors.append(f"{item.slug}: grupo desconhecido '{item.group}'")

        orders = [
            f"{item.chapter or '-'}:{item.group or '-'}:{item.order}"
            for item in self.items
            if item.order is not None
        ]
        if dup := _duplicates(orders):
            errors.append(f"'order' repetido no mesmo capítulo/grupo: {dup}")

        if errors:
            raise ValueError("; ".join(errors))
        return self
