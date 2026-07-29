"""Create an immutable US-ETF daily data snapshot."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from data.paths import get_config_root, get_data_root
from data.preparation import DataPreparationError, DatasetPreparer

DEFAULT_UNIVERSE_CONFIG = get_config_root() / "universes" / "us_etf.yaml"
DEFAULT_DATA_ROOT = get_data_root()


def _parse_date(value: str) -> date:
    """Parse a user-supplied ISO-8601 date."""

    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("dates must use YYYY-MM-DD") from error


def main() -> int:
    """Prepare one dataset and print its manifest path."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start",
        default="2007-01-01",
        type=_parse_date,
        help="Inclusive start date",
    )
    parser.add_argument(
        "--end",
        default=date.today().isoformat(),
        type=_parse_date,
        help="Inclusive end date",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=DEFAULT_DATA_ROOT,
        help="Artifact root (default: INSIGHTQUANT_DATA_ROOT or data/)",
    )
    parser.add_argument(
        "--universe-config",
        type=Path,
        default=DEFAULT_UNIVERSE_CONFIG,
        help="Tracked static ETF-universe configuration",
    )
    args = parser.parse_args()

    try:
        prepared = DatasetPreparer(args.data_root, args.universe_config).prepare(
            args.start, args.end
        )
    except DataPreparationError as error:
        parser.error(str(error))

    print(f"Prepared dataset: {prepared.manifest.display_name}")
    print(f"Immutable snapshot ID: {prepared.manifest.dataset_id}")
    print(f"Manifest: {prepared.manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
