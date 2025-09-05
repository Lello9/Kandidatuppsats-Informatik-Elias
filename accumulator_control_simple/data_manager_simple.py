#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simplified DataManager for undergraduate thesis TES sizing experiments.
Focuses on core functionality for clean, understandable results.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

class SimpleDataManager:
    """
    Simplified data manager for thesis TES experiments.
    Loads customer data and prepares it for TES simulation testing.
    """
    
    def __init__(self, pkl_file_path=None):
        """Initialize with customer data file."""
        if pkl_file_path is None:
            # Default to the customer data file
            pkl_file_path = Path(__file__).parent / "customer_data" / "695328.pkl"
        
        self.data_file = Path(pkl_file_path)
        self.df = None
        self.stats = {}
        
        self._load_and_process()
    
    def _load_and_process(self):
        """Load and clean the customer data."""
        logging.info(f"Loading customer data from {self.data_file}")
        
        if not self.data_file.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_file}")
        
        # Load pickle file
        self.df = pd.read_pickle(self.data_file)
        
        # Ensure datetime index
        if not isinstance(self.df.index, pd.DatetimeIndex):
            self.df.index = pd.to_datetime(self.df.index)
        
        # Remove timezone if present
        if self.df.index.tz is not None:
            self.df.index = self.df.index.tz_localize(None)
        
        # Sort by time
        self.df = self.df.sort_index()
        
        # Use 'kwh' column as heat demand (already in kWh)
        if 'kwh' in self.df.columns:
            self.df['heat_demand_kwh'] = self.df['kwh']
        else:
            raise ValueError("No 'kwh' column found in data")
        
        # Simple interpolation for missing values
        missing_before = self.df['heat_demand_kwh'].isna().sum()
        self.df['heat_demand_kwh'] = self.df['heat_demand_kwh'].interpolate(method='linear')
        missing_after = self.df['heat_demand_kwh'].isna().sum()
        
        # Create simple outdoor temperature (dummy data for thesis simplicity)
        self._create_outdoor_temperature()
        
        # Calculate basic statistics
        self._calculate_statistics()
        
        logging.info(f"Data loaded successfully:")
        logging.info(f"  Records: {len(self.df):,}")
        logging.info(f"  Date range: {self.df.index.min().date()} to {self.df.index.max().date()}")
        logging.info(f"  Missing values interpolated: {missing_before - missing_after}")
        logging.info(f"  Average demand: {self.stats['mean_demand']:.1f} kWh")
        logging.info(f"  Peak demand: {self.stats['max_demand']:.1f} kWh")
    
    def _create_outdoor_temperature(self):
        """Create simple outdoor temperature for Swedish climate."""
        # Monthly average temperatures for Sweden
        monthly_temps = {1: -2, 2: -1, 3: 3, 4: 8, 5: 14, 6: 18,
                        7: 20, 8: 19, 9: 15, 10: 10, 11: 5, 12: 1}
        
        temperatures = []
        for dt in self.df.index:
            base_temp = monthly_temps[dt.month]
            daily_variation = 4 * np.sin((dt.hour - 6) * np.pi / 12)
            noise = np.random.normal(0, 1.5)
            temperatures.append(base_temp + daily_variation + noise)
        
        self.df['outdoor_temp'] = temperatures
    
    def _calculate_statistics(self):
        """Calculate basic statistics for thesis analysis."""
        demand = self.df['heat_demand_kwh']
        
        self.stats = {
            'mean_demand': demand.mean(),
            'median_demand': demand.median(),
            'max_demand': demand.max(),
            'min_demand': demand.min(),
            'std_demand': demand.std(),
            'total_records': len(demand),
            'date_range': (self.df.index.min(), self.df.index.max()),
            'peak_threshold_80': demand.quantile(0.8),
            'peak_threshold_90': demand.quantile(0.9),
            'peak_threshold_95': demand.quantile(0.95)
        }
    
    def get_experiment_data(self, start_date=None, end_date=None):
        """
        Get data for TES experiments.
        
        Args:
            start_date: Start date for experiment period
            end_date: End date for experiment period
            
        Returns:
            pd.DataFrame: Clean data for TES simulation
        """
        if start_date and end_date:
            mask = (self.df.index >= start_date) & (self.df.index <= end_date)
            data = self.df.loc[mask].copy()
        else:
            data = self.df.copy()
        
        # Return only essential columns
        experiment_data = pd.DataFrame(index=data.index)
        experiment_data['heat_demand_kwh'] = data['heat_demand_kwh']
        experiment_data['outdoor_temp'] = data['outdoor_temp']
        experiment_data['hour'] = data.index.hour
        experiment_data['month'] = data.index.month
        
        return experiment_data
    
    def suggest_tes_capacities(self):
        """
        Suggest TES capacities to test based on demand analysis.
        
        Returns:
            list: TES capacities in kWh for thesis experiments
        """
        mean_demand = self.stats['mean_demand']
        
        # Simple capacity suggestions based on hours of average demand
        capacities = [
            mean_demand * 2,    # 2 hours
            mean_demand * 4,    # 4 hours
            mean_demand * 6,    # 6 hours
            mean_demand * 8,    # 8 hours
            mean_demand * 12,   # 12 hours
            mean_demand * 16,   # 16 hours
            mean_demand * 20,   # 20 hours
            mean_demand * 24    # 24 hours
        ]
        
        # Round to nice numbers
        capacities = [round(cap, 0) for cap in capacities]
        
        return capacities
    
    def get_peak_analysis(self):
        """Get simple peak analysis for thesis results."""
        demand = self.df['heat_demand_kwh']
        
        # Find peak periods (above 80th percentile)
        peak_threshold = self.stats['peak_threshold_80']
        peak_periods = demand > peak_threshold
        
        # Calculate peak statistics
        peak_hours = peak_periods.sum()
        total_hours = len(demand)
        peak_percentage = (peak_hours / total_hours) * 100
        
        # Average peak magnitude
        peak_demands = demand[peak_periods]
        avg_peak_magnitude = peak_demands.mean()
        
        return {
            'peak_threshold_kwh': peak_threshold,
            'peak_hours': peak_hours,
            'peak_percentage': peak_percentage,
            'avg_peak_magnitude': avg_peak_magnitude,
            'max_peak': peak_demands.max(),
            'total_peak_energy': peak_demands.sum()
        }
    
    def get_summary_stats(self):
        """Get summary statistics for thesis documentation."""
        return self.stats.copy()
    
    def get_daily_profiles(self, sample_days=7):
        """Get sample daily profiles for visualization."""
        # Get first complete week of data
        start_date = self.df.index.min().normalize()
        end_date = start_date + pd.Timedelta(days=sample_days)
        
        mask = (self.df.index >= start_date) & (self.df.index < end_date)
        sample_data = self.df.loc[mask].copy()
        
        return sample_data[['heat_demand_kwh', 'outdoor_temp']]

# Test function
if __name__ == "__main__":
    print("Testing SimpleDataManager...")
    
    try:
        dm = SimpleDataManager()
        stats = dm.get_summary_stats()
        capacities = dm.suggest_tes_capacities()
        peak_analysis = dm.get_peak_analysis()
        
        print(f"✓ Data loaded successfully")
        print(f"✓ Mean demand: {stats['mean_demand']:.1f} kWh")
        print(f"✓ Peak threshold: {peak_analysis['peak_threshold_kwh']:.1f} kWh")
        print(f"✓ Suggested TES capacities: {capacities}")
        
    except Exception as e:
        print(f"✗ Error: {e}")