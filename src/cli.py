"""Command-line interface for NYC TLC data scraper."""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Optional

from .scraper import TLCScraper
from .downloader import FileDownloader, DownloadError
from .storage import StorageManager

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """Set up logging configuration.

    Args:
        verbose: If True, set logging level to DEBUG
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def format_size(size_bytes: int) -> str:
    """Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string
    """
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def download_files(
    scraper: TLCScraper,
    downloader: FileDownloader,
    storage: StorageManager,
    files: List[dict],
    validate: bool = True,
    skip_existing: bool = True,
) -> tuple[int, int]:
    """Download a list of files.

    Args:
        scraper: TLC scraper instance
        downloader: File downloader instance
        storage: Storage manager instance
        files: List of file metadata dictionaries
        validate: Whether to validate parquet files after download
        skip_existing: Whether to skip files that already exist

    Returns:
        Tuple of (successful_downloads, failed_downloads)
    """
    successful = 0
    failed = 0

    for file_info in files:
        url = file_info["url"]
        trip_type = file_info["trip_type"]
        year = file_info["year"]
        month = file_info["month"]
        filename = file_info["filename"]

        # Check if already downloaded
        if skip_existing and storage.is_file_downloaded(url):
            logger.info(f"Skipping already downloaded file: {filename}")
            continue

        storage_path = storage.get_storage_path(trip_type, year, month, filename)

        try:
            logger.info(f"Downloading {filename}...")
            success = downloader.download(url, storage_path, resume=True, show_progress=True)

            if success:
                # Validate if requested
                if validate:
                    if storage.validate_parquet_file(storage_path):
                        logger.info(f"✓ Validated parquet file: {filename}")
                    else:
                        logger.warning(f"⚠ Parquet validation failed: {filename}")
                        # Still register it, but user should check

                # Register in storage
                file_size = storage_path.stat().st_size
                storage.register_file(
                    storage_path, url, trip_type, year, month, file_size
                )
                successful += 1
                logger.info(f"✓ Successfully downloaded: {filename}")
            else:
                failed += 1
                logger.error(f"✗ Failed to download: {filename}")

        except DownloadError as e:
            failed += 1
            logger.error(f"✗ Download error for {filename}: {e}")
        except Exception as e:
            failed += 1
            logger.error(f"✗ Unexpected error for {filename}: {e}", exc_info=True)

    return successful, failed


def cmd_list(args):
    """List available files on TLC website."""
    setup_logging(args.verbose)

    scraper = TLCScraper()

    try:
        files = scraper.get_files_by_filter(
            trip_types=args.trip_type, years=args.year, months=args.month
        )

        if not files:
            print("No files found matching criteria.")
            return

        print(f"\nFound {len(files)} files:\n")
        print(f"{'Trip Type':<12} {'Year':<6} {'Month':<6} {'Filename':<50}")
        print("-" * 80)

        for file_info in files:
            print(
                f"{file_info['trip_type']:<12} {file_info['year']:<6} "
                f"{file_info['month']:<6} {file_info['filename']:<50}"
            )
        print()

    except Exception as e:
        logger.error(f"Error listing files: {e}", exc_info=True)
        sys.exit(1)


def cmd_download(args):
    """Download files from TLC website."""
    setup_logging(args.verbose)

    # Initialize components
    scraper = TLCScraper()
    downloader = FileDownloader(max_retries=args.retries)
    storage = StorageManager(Path(args.data_dir))

    try:
        # Get files to download
        files = scraper.get_files_by_filter(
            trip_types=args.trip_type, years=args.year, months=args.month
        )

        if not files:
            print("No files found matching criteria.")
            return

        print(f"\nFound {len(files)} files to download.\n")

        # Download files
        successful, failed = download_files(
            scraper,
            downloader,
            storage,
            files,
            validate=args.validate,
            skip_existing=not args.force,
        )

        # Print summary
        print(f"\n{'='*60}")
        print(f"Download Summary:")
        print(f"  Successful: {successful}")
        print(f"  Failed: {failed}")
        print(f"  Total: {len(files)}")
        print(f"{'='*60}\n")

        if failed > 0:
            sys.exit(1)

    except Exception as e:
        logger.error(f"Error downloading files: {e}", exc_info=True)
        sys.exit(1)


def cmd_stats(args):
    """Show statistics about downloaded files."""
    setup_logging(args.verbose)

    storage = StorageManager(Path(args.data_dir))

    try:
        stats = storage.get_statistics()

        print(f"\n{'='*60}")
        print("Download Statistics")
        print(f"{'='*60}\n")
        print(f"Total files: {stats['total_files']}")
        print(f"Total size: {format_size(stats['total_size'])}")
        print()

        if stats["by_trip_type"]:
            print("By Trip Type:")
            for trip_type, size in sorted(stats["by_trip_type"].items()):
                print(f"  {trip_type:<12} {format_size(size)}")
            print()

        if stats["by_year"]:
            print("By Year:")
            for year, size in sorted(stats["by_year"].items()):
                print(f"  {year:<6} {format_size(size)}")
            print()

        print(f"{'='*60}\n")

    except Exception as e:
        logger.error(f"Error getting statistics: {e}", exc_info=True)
        sys.exit(1)


def cmd_list_downloaded(args):
    """List already downloaded files."""
    setup_logging(args.verbose)

    storage = StorageManager(Path(args.data_dir))

    try:
        files = storage.get_downloaded_files(
            trip_types=args.trip_type, years=args.year, months=args.month
        )

        if not files:
            print("No downloaded files found matching criteria.")
            return

        print(f"\nFound {len(files)} downloaded files:\n")
        print(
            f"{'Trip Type':<12} {'Year':<6} {'Month':<6} "
            f"{'Size':<12} {'Filename':<40}"
        )
        print("-" * 90)

        for file_info in files:
            size = format_size(file_info.get("file_size", 0))
            print(
                f"{file_info.get('trip_type', 'unknown'):<12} "
                f"{file_info.get('year', 'unknown'):<6} "
                f"{file_info.get('month', 'unknown'):<6} "
                f"{size:<12} {file_info.get('filename', 'unknown'):<40}"
            )
        print()

    except Exception as e:
        logger.error(f"Error listing downloaded files: {e}", exc_info=True)
        sys.exit(1)


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser.

    Returns:
        Configured ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description="NYC TLC Trip Record Data Scraper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging"
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data",
        help="Directory to store downloaded files (default: data)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # List command
    list_parser = subparsers.add_parser("list", help="List available files on TLC website")
    list_parser.add_argument(
        "--trip-type",
        action="append",
        choices=["yellow", "green", "fhv", "fhvhv"],
        help="Filter by trip type (can be used multiple times)",
    )
    list_parser.add_argument(
        "--year", action="append", help="Filter by year (can be used multiple times)"
    )
    list_parser.add_argument(
        "--month", action="append", help="Filter by month (can be used multiple times)"
    )
    list_parser.set_defaults(func=cmd_list)

    # Download command
    download_parser = subparsers.add_parser(
        "download", help="Download files from TLC website"
    )
    download_parser.add_argument(
        "--trip-type",
        action="append",
        choices=["yellow", "green", "fhv", "fhvhv"],
        help="Filter by trip type (can be used multiple times)",
    )
    download_parser.add_argument(
        "--year", action="append", help="Filter by year (can be used multiple times)"
    )
    download_parser.add_argument(
        "--month", action="append", help="Filter by month (can be used multiple times)"
    )
    download_parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Number of retry attempts for failed downloads (default: 3)",
    )
    download_parser.add_argument(
        "--validate",
        action="store_true",
        default=True,
        help="Validate parquet files after download (default: True)",
    )
    download_parser.add_argument(
        "--no-validate",
        action="store_false",
        dest="validate",
        help="Skip parquet file validation",
    )
    download_parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download files that already exist",
    )
    download_parser.set_defaults(func=cmd_download)

    # Stats command
    stats_parser = subparsers.add_parser(
        "stats", help="Show statistics about downloaded files"
    )
    stats_parser.set_defaults(func=cmd_stats)

    # List downloaded command
    list_downloaded_parser = subparsers.add_parser(
        "list-downloaded", help="List already downloaded files"
    )
    list_downloaded_parser.add_argument(
        "--trip-type",
        action="append",
        choices=["yellow", "green", "fhv", "fhvhv"],
        help="Filter by trip type (can be used multiple times)",
    )
    list_downloaded_parser.add_argument(
        "--year", action="append", help="Filter by year (can be used multiple times)"
    )
    list_downloaded_parser.add_argument(
        "--month", action="append", help="Filter by month (can be used multiple times)"
    )
    list_downloaded_parser.set_defaults(func=cmd_list_downloaded)

    return parser


def main():
    """Main entry point for CLI."""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()

