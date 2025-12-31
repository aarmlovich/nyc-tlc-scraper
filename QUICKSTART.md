# Quick Start Guide

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Examples

### List available files
```bash
python -m src.cli list
```

### Download all yellow taxi data for 2025
```bash
python -m src.cli download --trip-type yellow --year 2025
```

### Download specific month
```bash
python -m src.cli download --trip-type yellow --year 2025 --month 01
```

### View statistics
```bash
python -m src.cli stats
```

### List downloaded files
```bash
python -m src.cli list-downloaded
```

## First Time Setup

1. Install Python dependencies (see above)
2. (Optional) Copy and customize config file:
   ```bash
   cp config.example.yaml config.yaml
   ```
3. Start downloading data!

Files will be organized in the `data/` directory by trip type, year, and month.

