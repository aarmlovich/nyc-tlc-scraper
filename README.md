# NYC TLC Data Scraper

A Python tool for downloading and organizing NYC Taxi and Limousine Commission (TLC) trip record data in Parquet format. This scraper provides an easy-to-use command-line interface to download, organize, and manage TLC trip data from the official NYC website.

## Features

- **Web Scraping**: Automatically extracts parquet file URLs from the NYC TLC website
- **Smart Downloads**: Resume interrupted downloads, skip existing files, and validate downloads
- **Organized Storage**: Automatically organizes files by trip type, year, and month
- **Progress Tracking**: Visual progress bars for downloads
- **Metadata Tracking**: Maintains metadata about downloaded files
- **Filtering**: Filter downloads by trip type, year, and month
- **Statistics**: View statistics about downloaded files
- **Configuration**: YAML-based configuration file support
- **CLI Interface**: User-friendly command-line interface

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

### Setup

1. Clone or download this repository:
```bash
cd "TLC Data Analysis"
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. (Optional) Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### Basic Commands

#### List Available Files

List all available files on the TLC website:
```bash
python -m src.cli list
```

Filter by trip type:
```bash
python -m src.cli list --trip-type yellow --trip-type green
```

Filter by year:
```bash
python -m src.cli list --year 2024 --year 2025
```

Filter by month:
```bash
python -m src.cli list --month 01 --month 02
```

Combine filters:
```bash
python -m src.cli list --trip-type yellow --year 2025 --month 01
```

#### Download Files

Download all available files:
```bash
python -m src.cli download
```

Download specific trip types:
```bash
python -m src.cli download --trip-type yellow --trip-type green
```

Download specific years:
```bash
python -m src.cli download --year 2024 --year 2025
```

Download with custom data directory:
```bash
python -m src.cli download --data-dir /path/to/data
```

Skip validation (faster, but less safe):
```bash
python -m src.cli download --no-validate
```

Force re-download existing files:
```bash
python -m src.cli download --force
```

#### View Statistics

View statistics about downloaded files:
```bash
python -m src.cli stats
```

#### List Downloaded Files

List files that have already been downloaded:
```bash
python -m src.cli list-downloaded
```

Filter downloaded files:
```bash
python -m src.cli list-downloaded --trip-type yellow --year 2025
```

### Configuration File

You can use a configuration file to set default options. Copy the example configuration:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` to customize settings:

```yaml
data_dir: data

scraper:
  base_url: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  timeout: 30

downloader:
  max_retries: 3
  timeout: 30
  chunk_size: 8192
  verify_ssl: true

storage:
  validate_parquet: true
  cleanup_missing: true

filters:
  trip_types: [yellow, green]
  years: [2024, 2025]
  months: [01, 02, 03]
```

Note: The CLI currently doesn't automatically load config files, but the configuration module is available for future enhancements.

## Project Structure

```
.
├── src/
│   ├── __init__.py          # Package initialization
│   ├── scraper.py           # HTML scraper for extracting URLs
│   ├── downloader.py        # File download functionality
│   ├── storage.py           # Storage management and organization
│   ├── cli.py               # Command-line interface
│   ├── config.py            # Configuration management
│   └── main.py              # Main entry point
├── data/                    # Downloaded files (gitignored)
├── tests/                   # Unit tests
├── config.example.yaml      # Example configuration file
├── requirements.txt         # Python dependencies
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## File Organization

Downloaded files are organized in the following structure:

```
data/
├── yellow/
│   ├── 2025/
│   │   ├── 01/
│   │   │   └── yellow_tripdata_2025-01.parquet
│   │   └── 02/
│   │       └── yellow_tripdata_2025-02.parquet
│   └── 2024/
│       └── ...
├── green/
│   └── ...
├── fhv/
│   └── ...
├── fhvhv/
│   └── ...
└── .metadata.json           # Metadata tracking file
```

## Trip Types

The scraper supports downloading data for four trip types:

- **yellow**: Yellow taxi trips
- **green**: Green (Boro) taxi trips
- **fhv**: For-Hire Vehicle trips
- **fhvhv**: High Volume For-Hire Vehicle trips

## Data Source

Data is downloaded from the official NYC TLC Trip Record Data page:
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

The data is provided by the NYC Taxi and Limousine Commission and is available in Parquet format. Files are typically published monthly with a two-month delay.

## Features in Detail

### Resume Downloads

If a download is interrupted, the scraper can resume from where it left off. Partial files are automatically detected and resumed on the next run.

### File Validation

By default, downloaded Parquet files are validated to ensure they are properly formatted. This can be disabled with the `--no-validate` flag for faster downloads.

### Metadata Tracking

The scraper maintains a `.metadata.json` file in the data directory that tracks:
- File URLs
- Download timestamps
- File sizes
- Trip types, years, and months
- File paths

### Deduplication

The scraper automatically skips files that have already been downloaded. Use the `--force` flag to re-download existing files.

## Error Handling

The scraper includes robust error handling:
- Automatic retries for failed downloads (configurable, default: 3)
- Graceful handling of network errors
- Validation of downloaded files
- Detailed error logging

## Logging

Use the `-v` or `--verbose` flag to enable detailed logging:

```bash
python -m src.cli download --verbose
```

## Dependencies

- **requests**: HTTP library for downloading files
- **beautifulsoup4**: HTML parsing for scraping
- **lxml**: Fast XML/HTML parser (used by BeautifulSoup)
- **pyarrow**: Parquet file validation and processing
- **tqdm**: Progress bars for downloads
- **pyyaml**: YAML configuration file support

## Limitations

- The scraper depends on the structure of the NYC TLC website. If the website structure changes, the scraper may need updates.
- Large files may take significant time to download depending on your internet connection.
- Parquet file validation requires reading file headers, which can be slow for very large files.

## Future Enhancements

Potential improvements for future versions:
- Automatic configuration file loading in CLI
- Scheduled downloads (cron-style)
- Database storage option
- Data processing and analysis capabilities
- Multi-threaded downloads
- Cloud storage integration (S3, etc.)

## Contributing

This project is based on improving existing NYC TLC data downloader repositories. Contributions and improvements are welcome!

## License

This project is provided as-is for educational and research purposes. Please refer to the NYC TLC data usage policies when using the downloaded data.

## Acknowledgments

- NYC Taxi and Limousine Commission for providing the trip record data
- Existing GitHub repositories that provided inspiration:
  - [cvivieca/tlc_trip_record_data_downloader](https://github.com/cvivieca/tlc_trip_record_data_downloader)
  - [lykmapipo/NYC-TLC-Trip-Data](https://github.com/lykmapipo/NYC-TLC-Trip-Data)
  - [toddwschneider/nyc-taxi-data](https://github.com/toddwschneider/nyc-taxi-data)

## Support

For issues, questions, or suggestions, please open an issue on the repository or refer to the NYC TLC data documentation.

