import requests
import csv
from datetime import datetime
import logging
import pandas as pd
import io

def fetch_historical_weather(station_id, parameter, start_date, end_date):
    """
    Fetch historical weather data from SMHI API (corrected archive)
    
    Args:
        station_id (str): Weather station ID (e.g. '98210' for Stockholm)
        parameter (str): Measurement parameter ID (e.g. '1' for temperature)
        start_date (datetime): Start date of historical data
        end_date (datetime): End date of historical data
    
    Returns:
        list: Filtered weather data records
    """
    url = f"https://opendata-download-metobs.smhi.se/api/version/1.0/parameter/{parameter}/station/{station_id}/period/corrected-archive/data.csv"
    
    print(f"Fetching data from: {url}")
    print(f"Time range: {start_date} to {end_date}")
    
    try:
        logging.info(f"Making request to: {url}")
        response = requests.get(url)
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"Error response: {response.text[:500]}")
            return None
            
        response.raise_for_status()
        
        if not response.text.strip():
            print("API returned empty response")
            return None
        
        # Save the raw response for debugging
        debug_file = f"debug_smhi_response_{station_id}.csv"
        with open(debug_file, "w", encoding="utf-8") as f:
            f.write(response.text)
        print(f"Saved raw response to {debug_file}")
        
        # The SMHI CSV data uses semicolons as separators, not commas
        # Find where the actual data begins by looking for a line with 'Datum'
        lines = response.text.splitlines()
        data_start_line = None
        
        for i, line in enumerate(lines):
            if 'Datum' in line:
                data_start_line = i
                break
        
        if data_start_line is None:
            print("Could not find data header row")
            return None
        
        # Get the actual header line
        header_line = lines[data_start_line]
        
        # Parse the headers - they're separated by semicolons
        headers = header_line.split(';')
        while '' in headers:
            headers.remove('')  # Remove empty headers
            
        print(f"Found headers: {headers}")
        
        # Now parse the actual data rows
        data_rows = []
        for i in range(data_start_line + 1, len(lines)):
            line = lines[i].strip()
            if not line:
                continue
                
            # Split by semicolon
            values = line.split(';')
            
            # Only process if we have enough values
            if len(values) >= 4:  # Date, Time, Temperature, Quality
                row_data = {
                    'Date': values[0],
                    'Time': values[1],
                    'Temperature': values[2],
                    'Quality': values[3]
                }
                
                # Try to parse the date for filtering
                try:
                    row_date = datetime.strptime(row_data['Date'], '%Y-%m-%d')
                    row_time = datetime.strptime(row_data['Time'], '%H:%M:%S').time()
                    row_datetime = datetime.combine(row_date.date(), row_time)
                    
                    # Add datetime field to the row
                    row_data['datetime'] = row_datetime
                    
                    # Filter by date range
                    if start_date <= row_datetime <= end_date:
                        data_rows.append(row_data)
                except Exception as e:
                    print(f"Error parsing date/time in row: {values} - {e}")
        
        print(f"Successfully filtered to {len(data_rows)} rows within date range {start_date} to {end_date}")
        
        return data_rows

    except requests.exceptions.RequestException as e:
        print(f"API Error: {e}")
        return None

def save_weather_data(data, filename, resample_hourly=True):
    """
    Save weather data to CSV file with option to resample to hourly intervals.
    
    Args:
        data: List of weather data records
        filename: Output filename
        resample_hourly: If True, resamples to hourly frequency with interpolation
    """
    if not data:
        print("No data to save")
        return

    # Convert to DataFrame for easier processing
    df = pd.DataFrame(data)
    
    # If hourly resampling is requested
    if resample_hourly and 'datetime' in df.columns:
        print("Resampling data to hourly intervals...")
        
        # Convert temperature to numeric
        df['Temperature'] = pd.to_numeric(df['Temperature'], errors='coerce')
        
        # Set datetime as index
        df = df.set_index('datetime')
        
        # Resample to hourly frequency with linear interpolation
        # Keep only the Temperature column for resampling
        hourly_temps = df['Temperature'].resample('H').interpolate(method='linear')
        
        # Create new DataFrame with hourly data
        hourly_df = pd.DataFrame({'Temperature': hourly_temps})
        
        # Add Date and Time columns back
        hourly_df['Date'] = hourly_df.index.strftime('%Y-%m-%d')
        hourly_df['Time'] = hourly_df.index.strftime('%H:%M:%S')
        hourly_df['Quality'] = 'G'  # Assuming all interpolated values have good quality
        
        # Reset index to include datetime as a column
        hourly_df['datetime'] = hourly_df.index
        hourly_df = hourly_df.reset_index(drop=True)
        
        # Save hourly data
        hourly_df.to_csv(filename, index=False)
        print(f"Successfully saved {len(hourly_df)} hourly records to {filename}")
        return hourly_df
    else:
        # Save original data without resampling
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=data[0].keys(), delimiter=',')
            writer.writeheader()
            writer.writerows(data)
        print(f"Successfully saved {len(data)} records to {filename}")
        return pd.DataFrame(data)

# Example usage
if __name__ == "__main__":
    # Configuration
    STATION_ID = "98210"    # Stockholm station
    PARAMETER = "1"         # Temperature parameter
    START_DATE = datetime(2022, 1, 1)
    END_DATE = datetime(2022, 12, 31)
    OUTPUT_FILE = "stockholm_temperature_2022_hourly.csv"

    # Fetch and save data with hourly resampling
    weather_data = fetch_historical_weather(STATION_ID, PARAMETER, START_DATE, END_DATE)
    if weather_data:
        save_weather_data(weather_data, OUTPUT_FILE, resample_hourly=True)
