"""Data cache for storing and retrieving market data."""

import os
import pickle
from typing import Optional
from datetime import datetime, timedelta

import pandas as pd


class DataCache:
    """
    Simple file-based data cache.

    Caches market data to disk to avoid repeated API calls.
    """

    def __init__(self, cache_dir: str = ".cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_cache_path(self, key: str) -> str:
        """Get cache file path for a key."""
        return os.path.join(self.cache_dir, f"{key}.pkl")

    def get(self, key: str, max_age_days: int = 1) -> Optional[pd.DataFrame]:
        """
        Get cached data if available and not expired.

        Parameters
        ----------
        key : str
            Cache key.
        max_age_days : int
            Maximum age of cache in days.

        Returns
        -------
        pd.DataFrame or None
            Cached data or None if not found or expired.
        """
        path = self._get_cache_path(key)

        if not os.path.exists(path):
            return None

        # Check age
        mtime = datetime.fromtimestamp(os.path.getmtime(path))
        age = datetime.now() - mtime

        if age > timedelta(days=max_age_days):
            return None

        # Load
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except Exception:
            return None

    def set(self, key: str, data: pd.DataFrame) -> None:
        """
        Cache data.

        Parameters
        ----------
        key : str
            Cache key.
        data : pd.DataFrame
            Data to cache.
        """
        path = self._get_cache_path(key)

        try:
            with open(path, "wb") as f:
                pickle.dump(data, f)
        except Exception:
            pass

    def invalidate(self, key: str) -> None:
        """Invalidate cached data."""
        path = self._get_cache_path(key)
        if os.path.exists(path):
            os.remove(path)

    def clear(self) -> None:
        """Clear all cached data."""
        for f in os.listdir(self.cache_dir):
            if f.endswith(".pkl"):
                os.remove(os.path.join(self.cache_dir, f))
