"""Download functionality for NYC TLC parquet files with progress tracking and resume support."""

import os
import logging
import hashlib
from pathlib import Path
from typing import Optional, Callable
from urllib.parse import urlparse

import requests
from tqdm import tqdm

logger = logging.getLogger(__name__)


class DownloadError(Exception):
    """Exception raised for download errors."""

    pass


class FileDownloader:
    """Downloads files with progress tracking, resume capability, and error handling."""

    def __init__(
        self,
        max_retries: int = 3,
        timeout: int = 30,
        chunk_size: int = 8192,
        verify_ssl: bool = True,
    ):
        """Initialize the downloader.

        Args:
            max_retries: Maximum number of retry attempts for failed downloads
            timeout: Request timeout in seconds
            chunk_size: Size of chunks to read/write at a time
            verify_ssl: Whether to verify SSL certificates
        """
        self.max_retries = max_retries
        self.timeout = timeout
        self.chunk_size = chunk_size
        self.verify_ssl = verify_ssl
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def download(
        self,
        url: str,
        destination: Path,
        resume: bool = True,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        show_progress: bool = True,
    ) -> bool:
        """Download a file from URL to destination.

        Args:
            url: URL of the file to download
            destination: Path where the file should be saved
            resume: Whether to resume partial downloads
            progress_callback: Optional callback function(bytes_downloaded, total_bytes)
            show_progress: Whether to show progress bar

        Returns:
            True if download was successful, False otherwise

        Raises:
            DownloadError: If download fails after all retries
        """
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)

        # Check if file already exists
        if destination.exists() and not resume:
            logger.info(f"File already exists: {destination}")
            return True

        # Try to resume partial download
        resume_pos = 0
        if resume and destination.exists():
            resume_pos = destination.stat().st_size
            logger.info(f"Resuming download from byte {resume_pos}")

        for attempt in range(1, self.max_retries + 1):
            try:
                return self._download_with_retry(
                    url, destination, resume_pos, progress_callback, show_progress
                )
            except (requests.RequestException, IOError) as e:
                logger.warning(
                    f"Download attempt {attempt}/{self.max_retries} failed: {e}"
                )
                if attempt == self.max_retries:
                    raise DownloadError(f"Failed to download {url} after {self.max_retries} attempts: {e}")
                # Clear partial file on retry (will resume from beginning)
                if destination.exists() and destination.stat().st_size > 0:
                    logger.info("Clearing partial file for retry")
                    resume_pos = 0

        return False

    def _download_with_retry(
        self,
        url: str,
        destination: Path,
        resume_pos: int,
        progress_callback: Optional[Callable[[int, int], None]],
        show_progress: bool,
    ) -> bool:
        """Perform the actual download with resume support.

        Args:
            url: URL to download
            destination: Destination path
            resume_pos: Byte position to resume from
            progress_callback: Optional progress callback
            show_progress: Whether to show progress bar

        Returns:
            True if successful

        Raises:
            requests.RequestException: If download fails
        """
        headers = {}
        if resume_pos > 0:
            headers["Range"] = f"bytes={resume_pos}-"

        response = self.session.get(
            url, headers=headers, stream=True, timeout=self.timeout, verify=self.verify_ssl
        )
        response.raise_for_status()

        # Get total file size
        total_size = int(response.headers.get("content-length", 0))
        if resume_pos > 0:
            # For resume, total size is remaining bytes + already downloaded
            content_range = response.headers.get("content-range", "")
            if content_range:
                # Content-Range: bytes 1000-5000/10000
                try:
                    total_size = int(content_range.split("/")[-1])
                except (ValueError, IndexError):
                    pass
        else:
            total_size = int(response.headers.get("content-length", 0))

        # Initialize progress bar
        mode = "ab" if resume_pos > 0 else "wb"
        progress_bar = None
        if show_progress:
            progress_bar = tqdm(
                total=total_size,
                initial=resume_pos,
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                desc=destination.name,
            )

        try:
            downloaded = resume_pos
            with open(destination, mode) as f:
                for chunk in response.iter_content(chunk_size=self.chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        if progress_bar:
                            progress_bar.update(len(chunk))

                        if progress_callback:
                            progress_callback(downloaded, total_size)

            if progress_bar:
                progress_bar.close()

            logger.info(f"Successfully downloaded: {destination}")
            return True

        except IOError as e:
            if progress_bar:
                progress_bar.close()
            raise DownloadError(f"Failed to write file {destination}: {e}")

    def verify_file_size(self, url: str, file_path: Path) -> bool:
        """Verify that downloaded file size matches expected size from server.

        Args:
            url: URL of the file
            file_path: Path to downloaded file

        Returns:
            True if sizes match, False otherwise
        """
        if not file_path.exists():
            return False

        try:
            response = self.session.head(url, timeout=self.timeout, verify=self.verify_ssl)
            response.raise_for_status()
            expected_size = int(response.headers.get("content-length", 0))
            actual_size = file_path.stat().st_size

            if expected_size > 0:
                return expected_size == actual_size
            return True  # Can't verify if server doesn't provide size
        except requests.RequestException as e:
            logger.warning(f"Could not verify file size: {e}")
            return True  # Assume OK if we can't verify

    def get_file_size(self, url: str) -> Optional[int]:
        """Get the size of a file from URL without downloading.

        Args:
            url: URL of the file

        Returns:
            File size in bytes, or None if unavailable
        """
        try:
            response = self.session.head(url, timeout=self.timeout, verify=self.verify_ssl)
            response.raise_for_status()
            return int(response.headers.get("content-length", 0)) or None
        except requests.RequestException as e:
            logger.warning(f"Could not get file size for {url}: {e}")
            return None

