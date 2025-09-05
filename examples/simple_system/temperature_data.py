#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Temperature data utilities for HeatNetSim.
Provides functions to fetch and process outdoor temperature data from SMHI.
"""
import os
import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import requests
import numpy as np
import matplotlib.pyplot as plt
from typing import Optional, Dict, List, Union, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)

# Station IDs for different locations
STATION_IDS = {
    'stockholm': '97120',  # Stockholm
    'be': '72450',         # Borås
    'fallback': '98210'    # Uppsala (fallback)
}

def fetch_temperature_data(
    location='be',
    start_date=None,
    end_date=None,
    parameter='1',  # 1 = temperature
    save_path=None
) -> Optional[pd.DataFrame]:
    """
    Fetch historical temperature data from SMHI API.
    
    Parameters
    ----------
    location : str
        Location code ('be' for Borås, 'stockholm', etc.)
    start_date : datetime, optional
        Start date for data retrieval (default: 1 year ago)
    end_date : datetime, optional
        End date for data retrieval (default: today)
    parameter : str
        SMHI parameter ID (default: '1' for temperature)
    save_path : str or Path, optional
        Path to save the data (default: ./temp_data)
        
    Returns
    -------
    pd.DataFrame or None
        DataFrame with temperature data or None if retrieval failed
    """
    # Set default dates if not provided
    if end_date is None:
        end_date = datetime.now()
    if start_date is None:
        start_date = end_date - timedelta(days=365)  # Default to 1 year
    
    # Get station ID
    station_id = STATION_IDS.get(location, STATION_IDS['fallback'])
    
    # Create the base URL for SMHI API
    url = f"https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/{parameter}/station/{station_id}/period/corrected-archive/data.csv"
    
    logging.info(f"Fetching temperature data for {location} (station {station_id})")
    logging.info(f"Time range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    
    try:
        # Make the request to SMHI API
        response = requests.get(url)
        
        if response.status_code != 200:
            logging.error(f"API error: {response.status_code}")
            logging.error(f"Error response: {response.text[:500]}")
            
            # Try fallback station if needed
            if location != 'fallback':
                logging.info("Trying fallback station...")
                return fetch_temperature_data('fallback', start_date, end_date, parameter, save_path)
            return None
        
        # Process the CSV response
        csv_data = response.text
        
        # The SMHI CSV has metadata at the top - find where data begins
        lines = csv_data.splitlines()
        data_start_line = None
        
        for i, line in enumerate(lines):
            if 'Datum' in line:
                data_start_line = i
                break
        
        if data_start_line is None:
            logging.error("Could not find data header row")
            return None
            
        # Extract and parse the actual data
        header = lines[data_start_line].split(';')
        data_rows = []
        
        for i in range(data_start_line + 1, len(lines)):
            line = lines[i].strip()
            if not line:
                continue
                
            values = line.split(';')
            
            if len(values) >= 3:
                try:
                    date_str = values[0]
                    time_str = values[1]
                    temp_str = values[2]
                    
                    # Parse datetime and temperature
                    dt = datetime.strptime(f"{date_str} {time_str}", '%Y-%m-%d %H:%M:%S')
                    temp = float(temp_str.replace(',', '.'))  # Handle European decimal format
                    
                    # Only include data within requested range
                    if start_date <= dt <= end_date:
                        data_rows.append({
                            'datetime': dt,
                            'temperature': temp
                        })
                except Exception as e:
                    logging.warning(f"Error parsing row: {values} - {e}")
                    continue
        
        if not data_rows:
            logging.error("No data found within the specified date range")
            return None
            
        # Create DataFrame
        df = pd.DataFrame(data_rows)
        
        # Ensure hourly data with interpolation for missing values
        df.set_index('datetime', inplace=True)
        df = df.resample('H').interpolate(method='linear')
        df.reset_index(inplace=True)
        
        logging.info(f"Successfully retrieved {len(df)} temperature records")
        
        # Save data if path provided
        if save_path:
            save_dir = Path(save_path)
            save_dir.mkdir(exist_ok=True, parents=True)
            
            # Generate filename with date information
            start_str = start_date.strftime("%Y%m%d")
            end_str = end_date.strftime("%Y%m%d")
            filename = f"temperature_{location}_{start_str}_to_{end_str}.csv"
            
            # Save as CSV
            file_path = save_dir / filename
            df.to_csv(file_path, index=False)
            
            # Also save as pickle for faster loading
            pkl_path = file_path.with_suffix('.pkl')
            df.to_pickle(pkl_path)
            
            logging.info(f"Saved temperature data to {file_path} and {pkl_path}")
        
        return df
        
    except Exception as e:
        logging.error(f"Error fetching temperature data: {e}")
        
        # Try fallback if this wasn't already a fallback attempt
        if location != 'fallback':
            logging.info("Trying fallback station...")
            return fetch_temperature_data('fallback', start_date, end_date, parameter, save_path)
        
        return None

def load_temperature_data(file_path):
    """
    Load temperature data from a saved file.
    
    Parameters
    ----------
    file_path : str or Path
        Path to a temperature data file (CSV or PKL)
        
    Returns
    -------
    pd.DataFrame
        DataFrame with temperature data
    """
    file_path = Path(file_path)
    
    if file_path.suffix.lower() == '.csv':
        return pd.read_csv(file_path, parse_dates=['datetime'])
    elif file_path.suffix.lower() == '.pkl':
        return pd.read_pickle(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_path.suffix}")

def find_temperature_file(location='be', data_dir='./temp_data'):
    """
    Find the most recent temperature data file for a location.
    
    Parameters
    ----------
    location : str
        Location code ('be' for Borås, 'stockholm', etc.)
    data_dir : str or Path
        Directory to search for temperature files
        
    Returns
    -------
    Path or None
        Path to the most recent temperature file or None if not found
    """
    data_dir = Path(data_dir)
    
    if not data_dir.exists():
        return None
        
    # Find all temperature files for this location
    files = list(data_dir.glob(f"temperature_{location}_*.pkl"))
    if not files:
        files = list(data_dir.glob(f"temperature_{location}_*.csv"))
        
    if not files:
        return None
        
    # Sort by modification time to get the most recent
    files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return files[0]

def get_temperature_data(
    location='be',
    start_date=None,
    end_date=None,
    force_fetch=False,
    data_dir='./temp_data'
):
    """
    Get temperature data for a location, fetching only if needed.
    
    Parameters
    ----------
    location : str
        Location code ('be' for Borås, 'stockholm', etc.)
    start_date : datetime, optional
        Start date for data (default: 1 year ago)
    end_date : datetime, optional
        End date for data (default: today)
    force_fetch : bool
        Whether to force fetching new data even if files exist
    data_dir : str or Path
        Directory to store temperature data
        
    Returns
    -------
    pd.DataFrame or None
        DataFrame with temperature data or None if retrieval failed
    """
    # Set default dates
    if end_date is None:
        end_date = datetime.now()
    if start_date is None:
        start_date = end_date - timedelta(days=365)
    
    # Don't fetch if we have recent data unless forced
    if not force_fetch:
        temp_file = find_temperature_file(location, data_dir)
        
        if temp_file:
            try:
                # Load and check if it covers our date range
                df = load_temperature_data(temp_file)
                
                if 'datetime' in df.columns:
                    min_date = df['datetime'].min()
                    max_date = df['datetime'].max()
                    
                    if min_date <= start_date and max_date >= end_date:
                        logging.info(f"Using existing temperature data from {temp_file}")
                        
                        # Filter to our date range
                        mask = (df['datetime'] >= start_date) & (df['datetime'] <= end_date)
                        return df[mask]
            except Exception as e:
                logging.warning(f"Error loading existing temperature data: {e}")
    
    # Fetch new data if needed
    return fetch_temperature_data(location, start_date, end_date, '1', data_dir)

def visualize_temperature(df, title=None, save_path=None):
    """
    Visualize temperature data.
    
    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with temperature data
    title : str, optional
        Plot title
    save_path : str or Path, optional
        Path to save the visualization
        
    Returns
    -------
    matplotlib.figure.Figure
        The figure object
    """
    if df is None or len(df) == 0:
        logging.error("No temperature data to visualize")
        return None
        
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Plot temperature
    ax.plot(df['datetime'], df['temperature'], 'b-', alpha=0.7)
    
    # Add rolling average
    rolling_temp = df['temperature'].rolling(window=24).mean()
    ax.plot(df['datetime'], rolling_temp, 'r-', linewidth=2, 
            label='24-hour Moving Average')
    
    # Format the plot
    if title:
        ax.set_title(title, fontsize=14)
    else:
        ax.set_title('Outdoor Temperature', fontsize=14)
        
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Temperature (°C)', fontsize=12)
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.legend()
    
    fig.tight_layout()
    
    # Save if requested
    if save_path:
        fig.savefig(save_path, dpi=300, bbox_inches='tight')
        logging.info(f"Temperature visualization saved to {save_path}")
    
    return fig

# Example usage if this module is run directly
if __name__ == "__main__":
    # Create temp data directory in current folder
    DATA_DIR = Path("./temp_data")
    DATA_DIR.mkdir(exist_ok=True)
    
    # Default to one year of data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    # Fetch Borås temperature data
    temp_data = get_temperature_data('be', start_date, end_date, data_dir=DATA_DIR)
    
    if temp_data is not None:
        print(f"Retrieved {len(temp_data)} temperature records")
        print(f"Temperature range: {temp_data['temperature'].min():.1f}°C to {temp_data['temperature'].max():.1f}°C")
        
        # Create visualization
        viz_path = DATA_DIR / "temperature_visualization.png"
        visualize_temperature(temp_data, 
                            title=f"Borås Outdoor Temperature ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})",
                            save_path=viz_path)
        
        print(f"Visualization saved to {viz_path}")