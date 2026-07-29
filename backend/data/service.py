"""Read verified immutable datasets for research and backtests."""

from pathlib import Path

import pandas as pd

from data.catalog import DatasetCatalog
from data.contracts import DatasetManifest
from data.paths import get_data_root


class DataService:
    """Expose immutable manifests and their verified normalized bars."""

    def __init__(
        self,
        data_root: Path | None = None,
    ):
        self.dataset_catalog = DatasetCatalog(data_root or get_data_root())

    def list_datasets(self) -> list[DatasetManifest]:
        """List completed immutable datasets available for research."""

        return self.dataset_catalog.list_manifests()

    def load_dataset_manifest(self, dataset_id: str) -> DatasetManifest:
        """Load and verify a dataset's immutable provenance record."""

        return self.dataset_catalog.verify_dataset(dataset_id)

    def load_dataset(self, dataset_id: str) -> pd.DataFrame:
        """Load verified bars using engine-compatible index names.

        The immutable contract uses ``(session_date, instrument_id)``. The
        backtest engine expects ``(date, ticker)``, so this adapter changes
        index labels only; it does not alter data values.
        """

        bars = self.dataset_catalog.load_bars(dataset_id)
        return bars.rename_axis(index={"session_date": "date", "instrument_id": "ticker"})
