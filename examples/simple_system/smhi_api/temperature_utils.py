"""
Utility functions for working with outdoor temperature data from SMHI.
Provides helper functions for temperature data retrieval and processing.
"""

import logging
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Tuple, Optional, List, Dict, Union

from src.core.base_preprocessor.aim_config import (
    get_interim_path, ensure_dir, get_external_temperature_path
)
from src.utils.smhi_api.smhi_config import get_station_ids
from src.utils.smhi_api.fetch_outdoor_temperature import fetch_with_fallback

def get_temperature_data_path(energy_type: str, company: str, use_external: bool = False) -> Path:
    """
    Get the path where temperature data should be stored.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
        use_external: Whether to use external data directory
        
    Returns:
        Path to temperature data directory
    """
    if use_external:
        path = get_external_temperature_path(energy_type, company)
    else:
        path = get_interim_path(energy_type, company, "temperature")
    
    ensure_dir(path)
    return path

def find_temperature_files(energy_type: str, company: str, use_external: bool = False) -> List[Path]:
    """
    Find all temperature data files for a company.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
        use_external: Whether to check external data directory
        
    Returns:
        List of paths to temperature files
    """
    path = get_temperature_data_path(energy_type, company, use_external)
    
    # Look for both CSV and pickle files
    csv_files = list(path.glob("temperature_*.csv"))
    pkl_files = list(path.glob("temperature_*.pkl"))
    
    return csv_files + pkl_files

def get_temperature_date_range(files: List[Path]) -> Tuple[Optional[datetime], Optional[datetime]]:
    """
    Extract the min and max dates covered by temperature files.
    
    Args:
        files: List of temperature file paths
        
    Returns:
        Tuple of (min_date, max_date) or (None, None) if no valid dates found
    """
    min_date = None
    max_date = None
    
    for file in files:
        # Extract dates from filename if possible
        if "_to_" in file.stem:
            try:
                parts = file.stem.split('_')
                for i, part in enumerate(parts):
                    if part == "to" and i > 0 and i < len(parts) - 1:
                        start_date_str = parts[i-1]
                        end_date_str = parts[i+1]
                        
                        # Parse dates from filename (format: YYYYMMDD)
                        start_date = datetime.strptime(start_date_str, "%Y%m%d")
                        end_date = datetime.strptime(end_date_str, "%Y%m%d")
                        
                        # Update min and max dates
                        if min_date is None or start_date < min_date:
                            min_date = start_date
                        if max_date is None or end_date > max_date:
                            max_date = end_date
            except (ValueError, IndexError):
                continue
    
    return min_date, max_date

def fetch_temperature_if_needed(
    energy_type: str, 
    company: str, 
    start_date: datetime, 
    end_date: datetime,
    force_fetch: bool = False
) -> Optional[Path]:
    """
    Fetch temperature data only if no existing data covers the required date range.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
        start_date: Start date needed
        end_date: End date needed
        force_fetch: Whether to force fetching even if data exists
        
    Returns:
        Path to temperature file or None if fetch failed
    """
    if not force_fetch:
        # Check if we already have temperature data covering this range
        temp_files = find_temperature_files(energy_type, company)
        if temp_files:
            min_date, max_date = get_temperature_date_range(temp_files)
            if min_date and max_date and min_date <= start_date and max_date >= end_date:
                logging.info(f"Found existing temperature data covering {start_date} to {end_date}")
                return temp_files[0]  # Return the first matching file
    
    # Need to fetch data
    logging.info(f"Fetching temperature data for {company} from {start_date} to {end_date}")
    
    # Get station IDs
    primary_station_id, fallback_station_id = get_station_ids(energy_type, company)
    
    # Get temperature folder
    temperature_folder = "temperature"
    ensure_dir(get_interim_path(energy_type, company, temperature_folder))
    
    # Fetch the data
    return fetch_with_fallback(
        primary_station_id=primary_station_id,
        fallback_station_id=fallback_station_id,
        parameter="1",  # Temperature parameter
        start_date=start_date,
        end_date=end_date,
        output_subfolder=temperature_folder,
        hourly_resample=True
    )

def load_temperature_data(file_path: Path) -> pd.DataFrame:
    """
    Load temperature data from a file.
    
    Args:
        file_path: Path to temperature data file (CSV or pickle)
        
    Returns:
        DataFrame with temperature data
    """
    if file_path.suffix.lower() == '.csv':
        return pd.read_csv(file_path, parse_dates=['datetime'])
    elif file_path.suffix.lower() == '.pkl':
        return pd.read_pickle(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_path.suffix}")

def find_and_load_temperature_data(
    energy_type: str,
    company: str,
    start_date: datetime,
    end_date: datetime
) -> Optional[pd.DataFrame]:
    """
    Find temperature data files and load the data for a specific date range.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
        start_date: Start date needed
        end_date: End date needed
        
    Returns:
        DataFrame with temperature data or None if no data found
    """
    # Try to find existing files first
    temp_files = find_temperature_files(energy_type, company)
    
    if not temp_files:
        # No files found, fetch new data
        file_path = fetch_temperature_if_needed(energy_type, company, start_date, end_date)
        if not file_path:
            return None
        temp_files = [file_path]
    
    # Load data from all matching files
    dfs = []
    for file in temp_files:
        try:
            df = load_temperature_data(file)
            if 'datetime' not in df.columns and df.index.name != 'datetime':
                # Ensure we have a datetime column or index
                if 'Date' in df.columns and 'Time' in df.columns:
                    df['datetime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'])
            
            # Filter to the required date range
            if 'datetime' in df.columns:
                df = df[(df['datetime'] >= start_date) & (df['datetime'] <= end_date)]
            elif df.index.name == 'datetime':
                df = df[(df.index >= start_date) & (df.index <= end_date)]
                
            dfs.append(df)
        except Exception as e:
            logging.warning(f"Error loading temperature data from {file}: {e}")
    
    if not dfs:
        return None
        
    # Combine all dataframes
    return pd.concat(dfs)

def prepare_temperature_for_synthetic_data(
    energy_type: str = 'heat',
    company: str = 'be', 
    start_date: Optional[datetime] = None, 
    end_date: Optional[datetime] = None,
    sequence_length: int = 24 * 30,  # Default: 30 days of hourly data
    force_fetch: bool = False
) -> pd.DataFrame:
    """
    Fetch and prepare outdoor temperature data for use in synthetic data generation.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
        start_date: Start date for data range, defaults to one year ago
        end_date: End date for data range, defaults to current date
        sequence_length: Desired sequence length for synthetic data
        force_fetch: Whether to force fetching even if data exists
        
    Returns:
        DataFrame with temperature data formatted for synthetic data generation
    """
    # Set default dates if not provided
    if end_date is None:
        end_date = datetime.now()
    if start_date is None:
        # Default to getting enough data for a year
        days_needed = max(sequence_length // 24 + 10, 365)  # Add buffer
        start_date = end_date - timedelta(days=days_needed)
    
    logging.info(f"Preparing temperature data for {company} from {start_date} to {end_date}")
    
    # Fetch temperature data if needed
    temp_file = fetch_temperature_if_needed(energy_type, company, start_date, end_date, force_fetch)
    
    if not temp_file:
        logging.error(f"Failed to fetch temperature data for {company}")
        return None
    
    # Load the temperature data
    df = load_temperature_data(temp_file)
    
    # Ensure datetime is properly formatted
    if 'datetime' not in df.columns:
        if 'Date' in df.columns and 'Time' in df.columns:
            df['datetime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'])
    
    # Set datetime as index if it's not already
    if df.index.name != 'datetime':
        df = df.set_index('datetime')
    
    # Make sure we have hourly data with no gaps
    df = df.resample('H').interpolate(method='linear')
    
    # Reset index to have datetime as a column
    df = df.reset_index()
    
    # Ensure we have a temperature column with consistent naming
    if 'Temperature' in df.columns:
        df.rename(columns={'Temperature': 'temperature'}, inplace=True)
    
    return df
