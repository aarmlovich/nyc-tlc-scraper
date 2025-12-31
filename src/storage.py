"""Storage management for organizing downloaded NYC TLC parquet files."""

import json
import logging
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Set
from datetime import datetime

import pyarrow.parquet as pq

logger = logging.getLogger(__name__)


class StorageManager:
    """Manages local storage organization and metadata tracking for downloaded files."""

    def __init__(self, base_dir: Path):
        """Initialize the storage manager.

        Args:
            base_dir: Base directory for storing downloaded files
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.base_dir / ".metadata.json"
        self.metadata: Dict[str, Dict] = self._load_metadata()

    def _load_metadata(self) -> Dict[str, Dict]:
        """Load metadata from JSON file.

        Returns:
            Dictionary mapping file paths to metadata
        """
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load metadata: {e}")
                return {}
        return {}

    def _save_metadata(self):
        """Save metadata to JSON file."""
        try:
            with open(self.metadata_file, "w") as f:
                json.dump(self.metadata, f, indent=2)
        except IOError as e:
            logger.error(f"Could not save metadata: {e}")

    def get_storage_path(
        self, trip_type: str, year: str, month: str, filename: str
    ) -> Path:
        """Get the storage path for a file based on trip type, year, and month.

        Args:
            trip_type: Type of trip (yellow, green, fhv, fhvhv)
            year: Year (e.g., "2025")
            month: Month (e.g., "01")
            filename: Original filename

        Returns:
            Path where the file should be stored
        """
        # Organize as: data/{trip_type}/{year}/{month}/{filename}
        storage_path = self.base_dir / trip_type / year / month / filename
        return storage_path

    def file_exists(self, storage_path: Path) -> bool:
        """Check if a file exists in storage.

        Args:
            storage_path: Path to check

        Returns:
            True if file exists
        """
        return storage_path.exists() and storage_path.is_file()

    def is_file_downloaded(self, url: str) -> bool:
        """Check if a file has already been downloaded.

        Args:
            url: URL of the file

        Returns:
            True if file is already downloaded
        """
        # Check metadata for URL
        for file_path, meta in self.metadata.items():
            if meta.get("url") == url:
                storage_path = self.base_dir / file_path
                if self.file_exists(storage_path):
                    return True
        return False

    def get_file_metadata(self, storage_path: Path) -> Optional[Dict]:
        """Get metadata for a stored file.

        Args:
            storage_path: Path to the file

        Returns:
            Metadata dictionary or None if not found
        """
        relative_path = storage_path.relative_to(self.base_dir)
        return self.metadata.get(str(relative_path))

    def register_file(
        self,
        storage_path: Path,
        url: str,
        trip_type: str,
        year: str,
        month: str,
        file_size: Optional[int] = None,
    ):
        """Register a downloaded file in metadata.

        Args:
            storage_path: Path where file is stored
            url: Original URL of the file
            trip_type: Type of trip
            year: Year
            month: Month
            file_size: File size in bytes (optional)
        """
        if not storage_path.exists():
            logger.warning(f"Cannot register non-existent file: {storage_path}")
            return

        relative_path = storage_path.relative_to(self.base_dir)
        file_size = file_size or storage_path.stat().st_size

        self.metadata[str(relative_path)] = {
            "url": url,
            "trip_type": trip_type,
            "year": year,
            "month": month,
            "filename": storage_path.name,
            "file_size": file_size,
            "downloaded_at": datetime.now().isoformat(),
        }

        self._save_metadata()

    def validate_parquet_file(self, file_path: Path) -> bool:
        """Validate that a file is a valid parquet file.

        Args:
            file_path: Path to the file

        Returns:
            True if valid parquet file, False otherwise
        """
        if not file_path.exists():
            return False

        try:
            # Try to read parquet file metadata
            parquet_file = pq.ParquetFile(file_path)
            # Check if we can read schema (basic validation)
            schema = parquet_file.schema
            return schema is not None and len(schema) > 0
        except Exception as e:
            logger.warning(f"Parquet validation failed for {file_path}: {e}")
            return False

    def get_downloaded_files(
        self,
        trip_types: Optional[List[str]] = None,
        years: Optional[List[str]] = None,
        months: Optional[List[str]] = None,
    ) -> List[Dict]:
        """Get list of downloaded files matching filters.

        Args:
            trip_types: Filter by trip types
            years: Filter by years
            months: Filter by months

        Returns:
            List of metadata dictionaries for matching files
        """
        filtered = []
        for file_path, meta in self.metadata.items():
            # Apply filters
            if trip_types and meta.get("trip_type") not in trip_types:
                continue
            if years and meta.get("year") not in years:
                continue
            if months and meta.get("month") not in months:
                continue

            # Check if file still exists
            full_path = self.base_dir / file_path
            if full_path.exists():
                meta_copy = meta.copy()
                meta_copy["path"] = str(full_path)
                filtered.append(meta_copy)

        return filtered

    def get_statistics(self) -> Dict:
        """Get statistics about downloaded files.

        Returns:
            Dictionary with statistics
        """
        stats = {
            "total_files": len(self.metadata),
            "total_size": 0,
            "by_trip_type": {},
            "by_year": {},
        }

        for file_path, meta in self.metadata.items():
            full_path = self.base_dir / file_path
            if full_path.exists():
                file_size = meta.get("file_size", full_path.stat().st_size)
                stats["total_size"] += file_size

                trip_type = meta.get("trip_type", "unknown")
                stats["by_trip_type"][trip_type] = stats["by_trip_type"].get(
                    trip_type, 0
                ) + file_size

                year = meta.get("year", "unknown")
                stats["by_year"][year] = stats["by_year"].get(year, 0) + file_size

        return stats

    def cleanup_missing_files(self):
        """Remove metadata entries for files that no longer exist."""
        missing_files = []
        for file_path, meta in self.metadata.items():
            full_path = self.base_dir / file_path
            if not full_path.exists():
                missing_files.append(file_path)

        for file_path in missing_files:
            del self.metadata[file_path]
            logger.info(f"Removed metadata for missing file: {file_path}")

        if missing_files:
            self._save_metadata()

    def delete_file(self, storage_path: Path) -> bool:
        """Delete a file and remove its metadata.

        Args:
            storage_path: Path to the file to delete

        Returns:
            True if successful, False otherwise
        """
        try:
            if storage_path.exists():
                storage_path.unlink()

            relative_path = storage_path.relative_to(self.base_dir)
            if str(relative_path) in self.metadata:
                del self.metadata[str(relative_path)]
                self._save_metadata()

            return True
        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            return False

