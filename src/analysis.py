"""Analysis script for Yellow Cab market share relative to CPZ."""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Set, Tuple
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def load_cpz_zones(lookup_file: Path) -> Set[int]:
    """Load CPZ (Congestion Pricing Zone) location IDs.
    
    CPZ is defined as Manhattan south of 60th Street,
    which corresponds to Manhattan zones with service_zone = 'Yellow Zone'.
    
    Args:
        lookup_file: Path to taxi_zone_lookup.csv
        
    Returns:
        Set of LocationID integers in the CPZ
    """
    zones = pd.read_csv(lookup_file)
    cpz_zones = zones[
        (zones['Borough'] == 'Manhattan') & 
        (zones['service_zone'] == 'Yellow Zone')
    ]
    return set(cpz_zones['LocationID'].tolist())


def categorize_trip(pu_location: int, do_location: int, cpz_zones: Set[int]) -> str:
    """Categorize a trip based on CPZ origin/destination.
    
    Args:
        pu_location: Pickup location ID
        do_location: Dropoff location ID
        cpz_zones: Set of CPZ location IDs
        
    Returns:
        Category string: 'Internal', 'Inbound', 'Outbound', or 'External'
    """
    pu_in_cpz = pu_location in cpz_zones if pd.notna(pu_location) else False
    do_in_cpz = do_location in cpz_zones if pd.notna(do_location) else False
    
    if pu_in_cpz and do_in_cpz:
        return 'Internal'
    elif not pu_in_cpz and do_in_cpz:
        return 'Inbound'
    elif pu_in_cpz and not do_in_cpz:
        return 'Outbound'
    else:
        return 'External'


def process_file(file_path: Path, trip_type: str, cpz_zones: Set[int]) -> pd.DataFrame:
    """Process a single parquet file and categorize trips.
    
    Args:
        file_path: Path to parquet file
        trip_type: Type of trip ('yellow', 'green', 'fhv', 'fhvhv')
        cpz_zones: Set of CPZ location IDs
        
    Returns:
        DataFrame with columns: trip_type, category, year, month
    """
    try:
        # Read parquet file
        df = pd.read_parquet(file_path)
        
        # Handle different column names for different trip types
        if trip_type == 'yellow':
            pu_col, do_col = 'PULocationID', 'DOLocationID'
        elif trip_type == 'green':
            pu_col, do_col = 'PULocationID', 'DOLocationID'
        elif trip_type == 'fhv':
            pu_col, do_col = 'PUlocationID', 'DOlocationID'  # Different case!
        elif trip_type == 'fhvhv':
            pu_col, do_col = 'PULocationID', 'DOLocationID'
        else:
            raise ValueError(f"Unknown trip type: {trip_type}")
        
        # Extract location IDs
        pu_locations = df[pu_col].astype('Int64')  # Use nullable integer
        do_locations = df[do_col].astype('Int64')
        
        # Categorize trips (vectorized approach for better performance)
        pu_in_cpz = pu_locations.isin(cpz_zones).fillna(False)
        do_in_cpz = do_locations.isin(cpz_zones).fillna(False)
        
        categories = pd.Series('External', index=df.index)
        categories.loc[pu_in_cpz & do_in_cpz] = 'Internal'
        categories.loc[~pu_in_cpz & do_in_cpz] = 'Inbound'
        categories.loc[pu_in_cpz & ~do_in_cpz] = 'Outbound'
        
        # Extract year and month from filename
        # Format: {trip_type}_tripdata_{year}-{month}.parquet
        filename = file_path.name
        parts = filename.replace('.parquet', '').split('_')
        year = parts[2].split('-')[0]
        month = parts[2].split('-')[1]
        
        # Aggregate counts by category within this file
        result = pd.DataFrame({
            'category': categories,
            'trip_type': trip_type,
            'year': year,
            'month': month
        })
        
        # Aggregate counts
        aggregated = result.groupby(['trip_type', 'category', 'year', 'month']).size().reset_index(name='count')
        
        return aggregated
        
    except Exception as e:
        logger.error(f"Error processing {file_path}: {e}")
        return pd.DataFrame()


def process_all_files(data_dir: Path, cpz_zones: Set[int]) -> pd.DataFrame:
    """Process all parquet files in the data directory.
    
    Args:
        data_dir: Root directory containing trip data
        cpz_zones: Set of CPZ location IDs
        
    Returns:
        DataFrame with aggregated trip counts by trip_type, category, year, month
    """
    all_results = []
    
    trip_types = ['yellow', 'green', 'fhv', 'fhvhv']
    
    for trip_type in trip_types:
        trip_dir = data_dir / trip_type
        if not trip_dir.exists():
            logger.warning(f"Directory not found: {trip_dir}")
            continue
            
        # Find all parquet files
        parquet_files = list(trip_dir.rglob('*.parquet'))
        logger.info(f"Processing {len(parquet_files)} {trip_type} files...")
        
        for file_path in parquet_files:
            result = process_file(file_path, trip_type, cpz_zones)
            if not result.empty:
                all_results.append(result)
    
    if not all_results:
        return pd.DataFrame()
    
    # Combine all results (already aggregated per file)
    if not all_results:
        return pd.DataFrame()
    
    combined = pd.concat(all_results, ignore_index=True)
    
    # Aggregate counts by trip_type, category, year, month (sum counts from individual files)
    aggregated = combined.groupby(['trip_type', 'category', 'year', 'month'])['count'].sum().reset_index()
    
    return aggregated


def calculate_market_share(aggregated: pd.DataFrame) -> pd.DataFrame:
    """Calculate Yellow Cab market share for each category and month.
    
    Args:
        aggregated: DataFrame with counts by trip_type, category, year, month
        
    Returns:
        DataFrame with market share percentages
    """
    # Pivot to get counts by trip type
    pivot = aggregated.pivot_table(
        index=['category', 'year', 'month'],
        columns='trip_type',
        values='count',
        fill_value=0
    ).reset_index()
    
    # Calculate total trips (all types)
    trip_types = ['yellow', 'green', 'fhv', 'fhvhv']
    pivot['total_trips'] = pivot[trip_types].sum(axis=1)
    
    # Calculate Yellow Cab market share
    pivot['yellow_share'] = (pivot['yellow'] / pivot['total_trips'] * 100).round(2)
    
    # Create date column for sorting/plotting
    pivot['date'] = pd.to_datetime(
        pivot['year'].astype(str) + '-' + pivot['month'].astype(str) + '-01'
    )
    
    # Sort by date and category
    pivot = pivot.sort_values(['date', 'category'])
    
    return pivot


def plot_market_share(market_share: pd.DataFrame, output_file: Path):
    """Create a line plot of Yellow Cab market share over time.
    
    Args:
        market_share: DataFrame with market share data
        output_file: Path to save the plot image
    """
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    
    # Prepare data for plotting
    categories = ['Internal', 'Inbound', 'Outbound', 'External']
    colors = {'Internal': '#1f77b4', 'Inbound': '#ff7f0e', 'Outbound': '#2ca02c', 'External': '#d62728'}
    
    fig, ax = plt.subplots(figsize=(14, 8))
    
    for category in categories:
        cat_data = market_share[market_share['category'] == category].copy()
        if not cat_data.empty:
            ax.plot(
                cat_data['date'],
                cat_data['yellow_share'],
                marker='o',
                label=category,
                color=colors.get(category, 'gray'),
                linewidth=2,
                markersize=6
            )
    
    ax.set_xlabel('Date', fontsize=12, fontweight='bold')
    ax.set_ylabel('Yellow Cab Market Share (%)', fontsize=12, fontweight='bold')
    ax.set_title('Yellow Cab Market Share by CPZ Category Over Time', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Format x-axis dates
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Saved plot to {output_file}")
    plt.close()


def main():
    """Main analysis function."""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Setup paths
    project_root = Path(__file__).parent.parent
    data_dir = project_root / 'data'
    lookup_file = project_root / 'taxi_zone_lookup.csv'
    output_dir = project_root / 'output'
    output_dir.mkdir(exist_ok=True)
    
    # Load CPZ zones
    logger.info("Loading CPZ zones...")
    cpz_zones = load_cpz_zones(lookup_file)
    logger.info(f"Loaded {len(cpz_zones)} CPZ zones")
    
    # Process all files
    logger.info("Processing parquet files...")
    aggregated = process_all_files(data_dir, cpz_zones)
    
    if aggregated.empty:
        logger.error("No data processed!")
        return
    
    logger.info(f"Processed data for {len(aggregated)} category-month combinations")
    
    # Calculate market share
    logger.info("Calculating market share...")
    market_share = calculate_market_share(aggregated)
    
    # Save results
    output_csv = output_dir / 'market_share_results.csv'
    market_share.to_csv(output_csv, index=False)
    logger.info(f"Saved results to {output_csv}")
    
    # Create plot
    logger.info("Creating visualization...")
    output_plot = output_dir / 'yellow_cab_market_share.png'
    plot_market_share(market_share, output_plot)
    
    # Print summary
    print("\n" + "="*60)
    print("Market Share Summary")
    print("="*60)
    summary_cols = ['category', 'year', 'month', 'yellow', 'total_trips', 'yellow_share']
    print(market_share[summary_cols].to_string(index=False))
    
    return market_share


if __name__ == '__main__':
    main()

