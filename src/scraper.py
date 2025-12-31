"""HTML scraper to extract parquet file URLs from NYC TLC website."""

import re
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

TLC_DATA_URL = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"

# Trip type patterns for URL matching
TRIP_TYPE_PATTERNS = {
    "yellow": r"yellow.*trip.*data",
    "green": r"green.*trip.*data",
    "fhv": r"for-hire.*vehicle.*trip.*data",
    "fhvhv": r"high.*volume.*for-hire.*vehicle.*trip.*data",
}

# Base URL for parquet files
PARQUET_BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/"


class TLCScraper:
    """Scraper for extracting parquet file URLs from NYC TLC website."""

    def __init__(self, base_url: str = TLC_DATA_URL):
        """Initialize the scraper.

        Args:
            base_url: URL of the TLC trip record data page
        """
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def fetch_page(self) -> str:
        """Fetch the TLC data page HTML.

        Returns:
            HTML content of the page

        Raises:
            requests.RequestException: If the request fails
        """
        try:
            response = self.session.get(self.base_url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Failed to fetch TLC data page: {e}")
            raise

    def extract_parquet_urls(self, html: Optional[str] = None) -> List[Dict[str, str]]:
        """Extract all parquet file URLs from the TLC website.

        Args:
            html: Optional HTML content. If None, fetches from website.

        Returns:
            List of dictionaries with keys: url, trip_type, year, month, filename
        """
        if html is None:
            html = self.fetch_page()

        soup = BeautifulSoup(html, "lxml")
        parquet_files = []

        # Find all links that point to parquet files
        # The TLC website uses links with href containing "trip-data" and "parquet"
        links = soup.find_all("a", href=True)

        for link in links:
            href = link.get("href", "")
            text = link.get_text(strip=True).lower()

            # Check if this is a parquet file link
            if ".parquet" in href.lower() or "parquet" in text:
                # Extract URL (handle both relative and absolute URLs)
                url = urljoin(self.base_url, href)

                # Parse filename and extract metadata
                metadata = self._parse_parquet_filename(url, text)
                if metadata:
                    parquet_files.append(metadata)

        # Also try to find direct parquet URLs in the HTML content
        parquet_urls_in_text = re.findall(
            r'https?://[^\s"<>]+\.parquet', html, re.IGNORECASE
        )
        for url in parquet_urls_in_text:
            metadata = self._parse_parquet_filename(url, "")
            if metadata and metadata not in parquet_files:
                parquet_files.append(metadata)

        logger.info(f"Extracted {len(parquet_files)} parquet file URLs")
        return parquet_files

    def _parse_parquet_filename(
        self, url: str, link_text: str
    ) -> Optional[Dict[str, str]]:
        """Parse parquet filename to extract metadata.

        Args:
            url: URL to the parquet file
            link_text: Link text (for context)

        Returns:
            Dictionary with metadata or None if parsing fails
        """
        # Parse URL to get filename
        parsed_url = urlparse(url)
        filename = parsed_url.path.split("/")[-1]

        # Remove URL encoding (%5F = _)
        filename = filename.replace("%5F", "_").replace("%5f", "_")

        # Pattern: {trip_type}_tripdata_{year}-{month}.parquet
        pattern = r"([a-z]+)_tripdata_(\d{4})-(\d{2})\.parquet"
        match = re.match(pattern, filename.lower())

        if match:
            trip_type = match.group(1)
            year = match.group(2)
            month = match.group(3)

            # Validate trip type
            valid_types = ["yellow", "green", "fhv", "fhvhv"]
            if trip_type not in valid_types:
                logger.warning(f"Unknown trip type: {trip_type} in {filename}")
                return None

            return {
                "url": url,
                "trip_type": trip_type,
                "year": year,
                "month": month,
                "filename": filename,
            }

        logger.debug(f"Could not parse filename: {filename}")
        return None

    def get_files_by_filter(
        self,
        trip_types: Optional[List[str]] = None,
        years: Optional[List[str]] = None,
        months: Optional[List[str]] = None,
    ) -> List[Dict[str, str]]:
        """Get parquet files filtered by criteria.

        Args:
            trip_types: List of trip types to include (yellow, green, fhv, fhvhv)
            years: List of years to include (e.g., ["2024", "2025"])
            months: List of months to include (e.g., ["01", "02"])

        Returns:
            Filtered list of parquet file metadata
        """
        all_files = self.extract_parquet_urls()

        filtered = []
        for file_info in all_files:
            # Filter by trip type
            if trip_types and file_info["trip_type"] not in trip_types:
                continue

            # Filter by year
            if years and file_info["year"] not in years:
                continue

            # Filter by month
            if months and file_info["month"] not in months:
                continue

            filtered.append(file_info)

        return filtered

