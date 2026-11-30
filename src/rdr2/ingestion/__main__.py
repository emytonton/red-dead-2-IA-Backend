"""CLI de ingestão.

Uso:
    uv run python -m rdr2.ingestion validate [data]
    uv run python -m rdr2.ingestion seed [data] [--prune]
"""

import argparse
import asyncio
import sys
from pathlib import Path

from rdr2.core.config import get_settings
from rdr2.db.session import create_engine, create_sessionmaker
from rdr2.ingestion.dataset_loader import Dataset, DatasetError, load_dataset
from rdr2.ingestion.seed import seed_catalog


def _load(root: Path) -> Dataset | None:
    try:
        return load_dataset(root)
    except DatasetError as exc:
        print(f"Dataset inválido ({len(exc.errors)} erro(s)):", file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return None


def _validate(root: Path) -> int:
    dataset = _load(root)
    if dataset is None:
        return 1
    print(f"Dataset válido: {len(dataset.files)} arquivo(s).")
    for category, count in sorted(dataset.counts().items()):
        print(f"  {category}: {count} item(ns)")
    return 0


async def _seed(root: Path, *, prune: bool) -> int:
    dataset = _load(root)
    if dataset is None:
        return 1
    engine = create_engine(get_settings().database_url.get_secret_value())
    try:
        async with create_sessionmaker(engine)() as session:
            report = await seed_catalog(session, dataset, prune=prune)
    finally:
        await engine.dispose()

    print(
        f"Catálogo atualizado: {report.groups} grupo(s), {report.items} item(ns), "
        f"{report.steps} etapa(s)."
    )
    if report.stale:
        action = "removidos" if report.pruned else "mantidos (use --prune para remover)"
        print(f"{len(report.stale)} item(ns)/etapa(s) fora do dataset {action}:")
        for key in report.stale:
            print(f"  - {key}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rdr2.ingestion")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="valida os arquivos YAML do dataset")
    validate.add_argument("root", nargs="?", type=Path, default=Path("data"))
    seed = commands.add_parser("seed", help="carrega o dataset no banco (upsert)")
    seed.add_argument("root", nargs="?", type=Path, default=Path("data"))
    seed.add_argument(
        "--prune",
        action="store_true",
        help="remove itens e etapas que saíram do dataset (apaga o progresso dos usuários neles)",
    )

    args = parser.parse_args(argv)
    if args.command == "validate":
        return _validate(args.root)
    # Os subcomandos são obrigatórios e o argparse rejeita qualquer outro: aqui só sobra "seed".
    return asyncio.run(_seed(args.root, prune=args.prune))


if __name__ == "__main__":
    raise SystemExit(main())
