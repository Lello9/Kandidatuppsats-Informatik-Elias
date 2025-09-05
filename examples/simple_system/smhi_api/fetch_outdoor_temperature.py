"""
Script to fetch historical temperature data from SMHI for ST provider.
Saves temperature data in the interim folder for further processing.
"""

import sys
import os
import logging
from pathlib import Path
from datetime import datetime
import pandas as pd

# Import the SMHI historical API utility
from src.utils.smhi_api.smhi_historical import fetch_historical_weather, save_weather_data
from src.core.base_preprocessor.aim_config import get_interim_path, ensure_dir

# Configure better logging with file output directly in /workspace
log_file = Path("/workspace/smhi_temperature_fetch.log")

# Initialize logging only if not already configured
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.DEBUG,  # Use DEBUG level to capture more information
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),  # Output to console
            logging.FileHandler(log_file)  # Also save to file in /workspace
        ]
    )
    logging.info(f"Logs will be saved to: {log_file.absolute()}")

def fetch_and_save_temperature_data(
    station_id="97120",  # Stockholm station by default
    parameter="1",       # Temperature parameter (1 = temperature)
    start_date=None,     # Default: 2 years ago
    end_date=None,       # Default: today
    output_subfolder=None,  # Optional subfolder within interim/heat/st/
    hourly_resample=True    # New parameter to control hourly resampling
):
    """
    Fetch historical temperature data from SMHI and save to ST's interim folder.
    
    Args:
        station_id: SMHI weather station ID
        parameter: SMHI parameter ID (1=temperature, 2=precipitation, etc.)
        start_date: Start date for data retrieval (datetime object)
        end_date: End date for data retrieval (datetime object)
        output_subfolder: Optional subfolder to save data within interim/heat/st/
        hourly_resample: If True, resamples data to hourly intervals
    
    Returns:
        Path to the saved CSV file
    """
    # Set default dates if not provided
    if end_date is None:
        end_date = datetime.now()
    if start_date is None:
        start_date = datetime(end_date.year - 2, end_date.month, end_date.day)
    
    # Get the path to ST's interim folder
    output_folder = get_interim_path("heat", "st", output_subfolder)
    ensure_dir(output_folder)
    
    # Generate output filename with date information
    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")
    output_file = output_folder / f"temperature_station{station_id}_{start_str}_to_{end_str}.csv"
    
    # Log information about the operation
    logging.info(f"Fetching temperature data for station {station_id}")
    logging.info(f"Time period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    
    try:
        # Fetch data from SMHI
        weather_data = fetch_historical_weather(station_id, parameter, start_date, end_date)
        
        if not weather_data:
            logging.error("No data returned from SMHI API")
            return None
        
        # Save to CSV with hourly resampling if requested
        df = save_weather_data(weather_data, output_file, resample_hourly=hourly_resample)
        
        if hourly_resample:
            logging.info(f"Data resampled to hourly intervals ({len(df)} records)")
        
        # Optionally convert to other formats if needed
        # Save as pickle for faster loading in Python
        pickle_file = output_file.with_suffix('.pkl')
        df.to_pickle(pickle_file)
        logging.info(f"Also saved as pickle: {pickle_file}")
        
        return output_file
    
    except Exception as e:
        logging.error(f"Error fetching or saving temperature data: {e}")
        return None

# Function to attempt fetching from multiple stations
def fetch_with_fallback(
    primary_station_id,
    fallback_station_id,
    parameter,
    start_date,
    end_date,
    output_subfolder,
    hourly_resample=True
):
    """
    Try fetching temperature data from a primary station, falling back to a secondary
    station if the primary one fails.
    
    Args:
        primary_station_id: First station ID to try
        fallback_station_id: Fallback station ID if first fails
        parameter: SMHI parameter ID (1=temperature by default)
        start_date: Start date for data retrieval
        end_date: End date for data retrieval
        output_subfolder: Subfolder to save data
        hourly_resample: Whether to resample to hourly intervals
        
    Returns:
        Path to the saved file or None if both attempts fail
    """
    try:
        # Try first station
        logging.info(f"Attempting to fetch data for station {primary_station_id}")
        output_file = fetch_and_save_temperature_data(
            station_id=primary_station_id,
            parameter=parameter,
            start_date=start_date,
            end_date=end_date,
            output_subfolder=output_subfolder,
            hourly_resample=hourly_resample
        )
        
        # If first station fails, try fallback station
        if not output_file and fallback_station_id:
            logging.info(f"First station failed, trying fallback station {fallback_station_id}")
            output_file = fetch_and_save_temperature_data(
                station_id=fallback_station_id,
                parameter=parameter,
                start_date=start_date,
                end_date=end_date,
                output_subfolder=output_subfolder,
                hourly_resample=hourly_resample
            )
        
        return output_file
        
    except Exception as e:
        logging.exception("Unhandled exception occurred:")
        print(f"Error: {e}. Check logs in logs/smhi_temperature_fetch.log for details.")
        return None

if __name__ == "__main__":
    # Default values - can be modified when calling the script
    STATION_ID = "98210"    # Stockholm station
    PARAMETER = "1"         # Temperature parameter
    START_YEAR = 2014       # Updated to start from 2014
    END_YEAR = 2024         # Updated to go through 2025
    SUBFOLDER = "temperature"
    
    # Add hourly resampling flag (set to True by default)
    HOURLY_RESAMPLE = True
    
    # Parse command line arguments if provided
    if len(sys.argv) > 1:
        STATION_ID = sys.argv[1]
    if len(sys.argv) > 2:
        START_YEAR = int(sys.argv[2])
    if len(sys.argv) > 3:
        END_YEAR = int(sys.argv[3])
    
    # Create date objects
    start_date = datetime(START_YEAR, 1, 1)
    end_date = datetime(END_YEAR, 1, 12)
    
    # Try with default Stockholm station first
    STATION_ID = "97120"  # Alternate Stockholm station ID 
    # If that fails, try Uppsala station as fallback
    FALLBACK_STATION_ID = "98210"
    
    output_file = fetch_with_fallback(
        primary_station_id=STATION_ID,
        fallback_station_id=FALLBACK_STATION_ID,
        parameter=PARAMETER,
        start_date=start_date,
        end_date=end_date,
        output_subfolder=SUBFOLDER,
        hourly_resample=HOURLY_RESAMPLE
    )
    
    if output_file:
        print(f"Temperature data saved successfully to {output_file}")
    else:
        print("Failed to fetch and save temperature data. Check logs in logs/smhi_temperature_fetch.log")
