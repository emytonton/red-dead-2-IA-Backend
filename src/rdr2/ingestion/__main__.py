"""CLI de ingestão.

Uso:
    uv run python -m rdr2.ingestion validate [data]
"""

import argparse
import sys
from pathlib import Path

from rdr2.ingestion.dataset_loader import DatasetError, load_dataset


def _validate(root: Path) -> int:
    try:
        dataset = load_dataset(root)
    except DatasetError as exc:
        print(f"Dataset inválido ({len(exc.errors)} erro(s)):", file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print(f"Dataset válido: {len(dataset.files)} arquivo(s).")
    for category, count in sorted(dataset.counts().items()):
        print(f"  {category}: {count} item(ns)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rdr2.ingestion")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="valida os arquivos YAML do dataset")
    validate.add_argument("root", nargs="?", type=Path, default=Path("data"))

    args = parser.parse_args(argv)
    if args.command == "validate":
        return _validate(args.root)
    parser.error(f"comando desconhecido: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
