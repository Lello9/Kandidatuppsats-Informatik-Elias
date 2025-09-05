#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ******************************************************************************
#   Copyright (c) 2025.
#   Developed by Sina Dibos
#   Last change on 09.01.25, 11:43
#   Last change by Sina
# ******************************************************************************

import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.linear_model import LinearRegression

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import HeatNetSim as hns

# ~~~~~~~~~~~~~~~~~~~~~~ Prediction Functions ~~~~~~~~~~~~~~~~~~~~~~
def moving_average_predictor(historical_data, current_step, window_size=4):
    """
    Simple moving average predictor for heat demand forecasting
    
    Parameters
    ----------
    historical_data : array-like
        Time series of historical heat demand values
    current_step : int
        Current time step in the simulation
    window_size : int, optional
        Number of previous time steps to include in the moving average
        
    Returns
    -------
    float
        Predicted heat demand for the current time step
    """
    # Ensure historical_data is a numpy array of float type
    historical_data = np.array(historical_data, dtype=float)
    
    if current_step < window_size:
        return historical_data[current_step]
    
    # Safely calculate mean
    start_index = max(0, current_step - window_size)
    window_data = historical_data[start_index:current_step]
    
    return np.mean(window_data)

def regression_predictor(historical_data, current_step, window_size=4):
    """
    Linear regression predictor for heat demand forecasting
    
    Parameters
    ----------
    historical_data : array-like
        Time series of historical heat demand values
    current_step : int
        Current time step in the simulation
    window_size : int, optional
        Number of previous time steps to include in the regression model
        
    Returns
    -------
    float
        Predicted heat demand for the current time step
    """
    if current_step < window_size + 1:
        return historical_data[current_step]    
    X = np.arange(window_size).reshape(-1, 1)
    y = historical_data[current_step - window_size : current_step]
    model = LinearRegression()
    model.fit(X, y)
    return model.predict([[window_size]])[0]



# ~~~~~~~~~~~~~~~~~~~~~~ TES Configuration ~~~~~~~~~~~~~~~~~~~~~~
def configure_tes(network, tes_node_name="Accumulator_Tank"):
    """
    Configure thermal energy storage with fallback mechanisms
    
    Parameters
    ----------
    network : Network
        The district heating network object
    tes_node_name : str, optional
        Name of the TES node to find in the network
        
    Returns
    -------
    TES
        Configured thermal energy storage object
    """
    # Find TES node
    tes_node = None
    try:
        # Try to find the node by name or type
        if tes_node_name in network.nodes:
            tes_node = network.nodes[tes_node_name]
            print(f"Found TES node: {tes_node_name}")
        else:
            # Try to find by matching node_type
            tes_nodes = [n for n in network.nodes.values() 
                        if hasattr(n, 'node_type') and getattr(n, 'node_type') == "thermal_storage"]
            if tes_nodes:
                tes_node = tes_nodes[0]
                print(f"Found TES node by type: {getattr(tes_node, 'index', 'unknown')}")
            else:
                raise KeyError("No TES node found")
    except KeyError:
        print(f"⚠️ Warning: TES node '{tes_node_name}' not found in network!")
        print("Available nodes:", list(network.nodes.keys()))
        
        # Create emergency fallback TES
        print("Creating temporary TES node...")
        new_node_index = max([n if isinstance(n, int) else getattr(n, 'index', 0) 
                             for n in network.nodes.values()], default=0) + 1
        
        tes_node = hns.Node(
            index=new_node_index,
            node_type="thermal_storage",
            node_mode="storage",
            temperature=293.15,  # Initial temperature in K
            pressure=101325  # Standard atmospheric pressure in Pa
        )
        network.add_node(tes_node)
    
    # Check if TES attribute exists
    if not hasattr(tes_node, 'TES'):
        print("Warning: Node does not have a TES attribute. Creating one...")
        # Create a simple object with the required attributes
        class SimpleTES:
            def __init__(self):
                self.TES_capacity = 5e6
                self.charge_rate = 1e5
                self.discharge_rate = 1e5
                self.heat_loss_coeff = 0.02
                self.state_of_charge = 2.5e6  # 50% of capacity
            
            def charge(self, power):
                self.state_of_charge = min(self.TES_capacity, 
                                          self.state_of_charge + power * 900)  # 900 seconds
            
            def discharge(self, power):
                self.state_of_charge = max(0, 
                                          self.state_of_charge - power * 900)  # 900 seconds
        
        tes_node.TES = SimpleTES()
    
    # Configure TES parameters
    tes = tes_node.TES
    tes.TES_capacity = 5e6
    tes.charge_rate = 1e5
    tes.discharge_rate = 1e5
    tes.heat_loss_coeff = 0.02
    tes.state_of_charge = tes.TES_capacity * 0.5
    
    return tes

# ~~~~~~~~~~~~~~~~~~~~~~ Data Loading Functions ~~~~~~~~~~~~~~~~~~~~~~
def load_demand_data(path, delimiter=None):
    """
    Load demand data with flexible delimiter detection and column extraction
    
    Parameters
    ----------
    path : Path
        Path to the CSV file
    delimiter : str, optional
        Delimiter to use. If None, auto-detect.
    
    Returns
    -------
    numpy.ndarray
        Array of numeric heat demand values
    """
    # Auto-detect delimiter if not specified
    if delimiter is None:
        try:
            with open(path, 'r') as f:
                first_line = f.readline().strip()
                delimiter = ';' if ';' in first_line else ','
        except FileNotFoundError:
            print(f"Warning: File {path} not found. Using dummy data.")
            return np.linspace(10000, 50000, 100)  # Dummy data
    
    # Read CSV file with detected or specified delimiter
    try:
        df = pd.read_csv(path, delimiter=delimiter, header=None)
        
        # Extract heat demand values
        if df.shape[1] > 1:
            heat_demands = pd.to_numeric(df.iloc[:, 1], errors='coerce').fillna(0).values
        else:
            heat_demands = pd.to_numeric(df.iloc[:, 0], errors='coerce').fillna(0).values
        
        return heat_demands
    
    except Exception as e:
        print(f"Error loading {path}: {e}")
        return np.linspace(10000, 50000, 100)  # Dummy data

def load_pickle_data(path):
    """
    Load data from pickle (.pkl) files
    
    Parameters
    ----------
    path : Path
        Path to the pickle file
        
    Returns
    -------
    pandas.DataFrame or dict
        Loaded data from pickle file
    """
    import pickle
    
    try:
        with open(path, 'rb') as f:
            data = pickle.load(f)
        print(f"Successfully loaded pickle file: {path}")
        
        # If it's a DataFrame, return it directly
        if isinstance(data, pd.DataFrame):
            print(f"Loaded DataFrame with shape {data.shape} and columns: {data.columns.tolist()}")
            return data
        # If it's a dict, check if it contains DataFrames
        elif isinstance(data, dict):
            print(f"Loaded dictionary with keys: {list(data.keys())}")
            return data
        else:
            print(f"Warning: Unexpected data type in pickle: {type(data)}")
            return data
    except Exception as e:
        print(f"Error loading pickle file {path}: {e}")
        return None

# ~~~~~~~~~~~~~~~~~~~~~~ Real Data Processing Functions ~~~~~~~~~~~~~~~~~~~~~~
def process_building_data(building_data_path, time_range=None):
    """
    Process real building district heating data for simulation
    
    Parameters
    ----------
    building_data_path : str or Path
        Path to the CSV or pickle file containing building data
    time_range : tuple, optional
        (start_date, end_date) to filter data, e.g., ('2022-01-01', '2022-01-31')
    
    Returns
    -------
    dict
        Dictionary containing processed data for simulation
    """
    # Detect file type and load accordingly
    file_path = Path(building_data_path)
    if file_path.suffix.lower() == '.pkl':
        # Load pickle file
        df = load_pickle_data(file_path)
        if df is None:
            print("Failed to load pickle data. Creating dummy data.")
            return create_dummy_building_data()
    else:
        # Load CSV file
        try:
            df = pd.read_csv(file_path, index_col='timestamp', parse_dates=True)
        except Exception as e:
            print(f"Error loading CSV file: {e}. Creating dummy data.")
            return create_dummy_building_data()
    
    # Convert dict to DataFrame if needed
    if isinstance(df, dict):
        if len(df) > 0 and isinstance(next(iter(df.values())), pd.DataFrame):
            print("Converting dict of DataFrames to a single DataFrame...")
            key = next(iter(df.keys()))
            df = df[key]
            print(f"Using DataFrame with key '{key}'")
        else:
            print("Could not find suitable DataFrame in the dictionary.")
            return create_dummy_building_data()
    
    # Filter by time range if specified
    if time_range:
        start_date, end_date = time_range
        df = df[(df.index >= start_date) & (df.index <= end_date)]
    
    # Check if we have the required columns
    required_columns = ['kwh', 'm3h', 'ft', 'rt']
    missing_columns = [col for col in required_columns if col not in df.columns]
    
    if missing_columns:
        print(f"Warning: Missing required columns: {missing_columns}")
        print("Available columns:", df.columns.tolist())
        print("Attempting to map to alternative column names...")
        
        # Try to map to other potential column names
        column_mapping = {
            'kwh': ['kwh', 'kWh', 'energy', 'power', 'mwh', 'MWh'],
            'm3h': ['m3h', 'flow', 'volume', 'flow_rate'],
            'ft': ['ft', 'flow_temp', 'supply_temp', 'forward_temp', 'temperature_supply'],
            'rt': ['rt', 'return_temp', 'temperature_return']
        }
        
        # Try mapping each missing column
        for required, alternatives in column_mapping.items():
            if required in missing_columns:
                for alt in alternatives:
                    if alt in df.columns:
                        print(f"Mapping '{alt}' to '{required}'")
                        df[required] = df[alt]
                        missing_columns.remove(required)
                        break
    
    # If we still have missing columns, try to derive them
    if missing_columns:
        print(f"Still missing columns: {missing_columns}")
        
        if 'kwh' in missing_columns and 'mwh' in df.columns:
            df['kwh'] = df['mwh'] * 1000
            missing_columns.remove('kwh')
            
        if 'dt' in missing_columns and 'ft' in df.columns and 'rt' in df.columns:
            df['dt'] = df['ft'] - df['rt']
        
        # If we still can't get all required columns, create dummy values
        for col in missing_columns:
            print(f"Creating dummy values for '{col}'")
            if col == 'kwh':
                df['kwh'] = np.random.uniform(10, 100, len(df))
            elif col == 'm3h':
                df['m3h'] = np.random.uniform(1, 10, len(df))
            elif col == 'ft':
                df['ft'] = np.random.uniform(60, 75, len(df))
            elif col == 'rt':
                df['rt'] = np.random.uniform(30, 45, len(df))
    
    # Calculate key values needed for simulation
    result = {
        'heat_demand_w': df['kwh'] * 1000,  # Convert kWh to W
        'flow_rate': df['m3h'],  # Flow rate in m³/h
        'supply_temp': df['ft'],  # Supply temperature
        'return_temp': df['rt'],  # Return temperature
        'timestamps': df.index,
    }
    
    # Add temperature difference if available or calculate it
    if 'dt' in df.columns:
        result['delta_t'] = df['dt']
    else:
        result['delta_t'] = df['ft'] - df['rt']
    
    # Add outdoor temperature if available
    if 'ot' in df.columns:
        result['outdoor_temp'] = df['ot']
    
    # Resample to ensure consistent time steps if needed (e.g., hourly)
    # This is critical for simulation stability
    desired_freq = '1H'  # 1 hour
    
    if df.index.to_series().diff().median().total_seconds() != 3600:
        print(f"Resampling data to {desired_freq} frequency...")
        for key in result:
            if key != 'timestamps':
                # Resample and handle missing values
                series = pd.Series(result[key], index=result['timestamps'])
                resampled = series.resample(desired_freq).mean().fillna(method='ffill')
                result[key] = resampled.values
        
        # Update timestamps after resampling
        result['timestamps'] = resampled.index
    
    print(f"Processed {len(result['timestamps'])} data points from {result['timestamps'][0]} to {result['timestamps'][-1]}")
    return result

# ~~~~~~~~~~~~~~~~~~~~~~ PKL Data Entry Point ~~~~~~~~~~~~~~~~~~~~~~
def run_large_pkl_simulation(pkl_file_path, sampling_method='seasonal', batch_size=720, peak_percentile=80, save_results=True, run_benchmark=False, control_strategy='rule_based', use_outdoor_temp=False):
    """
    Main entry point for running simulations with large PKL datasets
    
    Parameters
    ----------
    pkl_file_path : str
        Path to the pickle file containing district heating data
    sampling_method : str
        Method to sample the large dataset: 'time_window', 'seasonal', 'systematic', 'random'
    batch_size : int
        Size of each simulation batch in hours (default: 720 = 30 days)
    peak_percentile : int
        Percentile to use for peak threshold calculation (default: 80)
    save_results : bool
        Whether to save results to CSV and plots to PNG files
    run_benchmark : bool
        Whether to run benchmark comparison of different control strategies
    control_strategy : str
        Control strategy to use when not in benchmark mode: 'rule_based' (default) or 'time_of_use'
    use_outdoor_temp : bool
        Whether to incorporate outdoor temperature data into the simulation (default: False)
        
    Returns
    -------
    pandas.DataFrame
        Results of the simulation
    dict
        Analysis of the simulation results
    """
    print(f"Loading data from {pkl_file_path}...")
    
    # Process the building data from PKL file
    building_data = process_building_data(pkl_file_path)
    
    if isinstance(building_data, dict) and 'heat_demand_w' in building_data:
        print(f"Successfully processed building data with {len(building_data['heat_demand_w'])} data points")
        
        # Sample the dataset if it's very large (more than 20,000 points)
        if len(building_data['heat_demand_w']) > 20000:
            print(f"Large dataset detected ({len(building_data['heat_demand_w'])} points). Sampling using '{sampling_method}' method...")
            
            # Create a DataFrame from the building data for sampling
            df = pd.DataFrame({
                'heat_demand_w': building_data['heat_demand_w'],
                'flow_rate': building_data['flow_rate'],
                'supply_temp': building_data['supply_temp'],
                'return_temp': building_data['return_temp']
            }, index=building_data['timestamps'])
            
            sampling_params = {}
            
            if sampling_method == 'time_window':
                # Use the first year of data by default
                start_year = df.index[0].year
                sampling_params = {
                    'start_date': f"{start_year}-01-01",
                    'end_date': f"{start_year}-12-31"
                }
                print(f"Selecting data from {sampling_params['start_date']} to {sampling_params['end_date']}")
            
            # Sample the data
            sampled_df = sample_large_dataset(df, method=sampling_method, **sampling_params)
            
            # Convert back to dictionary format
            building_data = {
                'heat_demand_w': sampled_df['heat_demand_w'].values,
                'flow_rate': sampled_df['flow_rate'].values,
                'supply_temp': sampled_df['supply_temp'].values,
                'return_temp': sampled_df['return_temp'].values,
                'timestamps': sampled_df.index
            }
            
            print(f"Sampled dataset has {len(building_data['heat_demand_w'])} data points")
          # Initialize network
        network = hns.create_network_from_csv(Path('.'))
        print(f"Network loaded with {len(network.nodes)} nodes and {len(network.substations)} substations")
        
        # Decide whether to run benchmark comparison or single strategy
        if run_benchmark:
            print("Running benchmark comparison of different control strategies...")
            all_results, comparison_df = run_benchmark_comparison(
                building_data, network,
                peak_threshold_percentile=peak_percentile,
                batch_size=batch_size
            )
            
            # Return results for the specified control strategy
            if control_strategy in all_results:
                return all_results[control_strategy]['results_df'], all_results[control_strategy]['analysis']
            else:
                # Default to rule_based if specified strategy not found
                return all_results['rule_based']['results_df'], all_results['rule_based']['analysis']
        else:            # Run sequential simulations with single strategy
            print(f"Starting sequential batch simulations with {control_strategy} strategy...")
            results_df = run_sequential_simulations(
                building_data, network,
                control_strategy=control_strategy, 
                peak_threshold_percentile=peak_percentile,
                batch_size=batch_size,
                use_outdoor_temp=use_outdoor_temp
            )
        
        # Analyze results
        analysis = analyze_simulation_results(results_df)
        
        # Display summary results
        print("\n" + "="*50)
        print(" Simulation Results Summary ")
        print("="*50)
        print(f"Simulation period: {analysis['simulation_period']['start']} to {analysis['simulation_period']['end']}")
        print(f"Total hours simulated: {analysis['simulation_period']['total_hours']:.1f}")
        print(f"Peak reduction: {analysis['peak_reduction']['absolute_kw']:.1f} kW ({analysis['peak_reduction']['percentage']:.1f}%)")
        print(f"Energy shifted: {analysis['energy_metrics']['total_energy_shifted_kwh']:.1f} kWh")
        print(f"Cost savings: ${analysis['economic_metrics']['cost_savings']:.2f}")
        print(f"TES utilization: {analysis['tes_metrics']['utilization_percentage']:.1f}%")
        
        # Save results if requested
        if save_results:
            results_dir = Path("./results")
            results_dir.mkdir(exist_ok=True)
            
            # Save to CSV
            csv_path = results_dir / "simulation_results.csv"
            results_df.to_csv(csv_path)
            print(f"Results saved to {csv_path}")
            
            # Save visualization
            viz_path = results_dir / "simulation_visualization.png"
            visualize_annual_results(results_df, save_path=viz_path)
            
            # Save analysis results
            import json
            analysis_path = results_dir / "simulation_analysis.json"
            with open(analysis_path, 'w') as f:
                # Convert dates to strings for JSON serialization
                if isinstance(analysis['simulation_period']['start'], pd.Timestamp):
                    analysis['simulation_period']['start'] = analysis['simulation_period']['start'].strftime('%Y-%m-%d %H:%M:%S')
                if isinstance(analysis['simulation_period']['end'], pd.Timestamp):
                    analysis['simulation_period']['end'] = analysis['simulation_period']['end'].strftime('%Y-%m-%d %H:%M:%S')
                json.dump(analysis, f, indent=2)
            print(f"Analysis saved to {analysis_path}")
        
        return results_df, analysis
    else:
        print("Error: Failed to process building data")
        return None, None

# ~~~~~~~~~~~~~~~~~~~~~~ Simulation Functions ~~~~~~~~~~~~~~~~~~~~~~
def run_rule_based_peak_shaving(network, time_steps, time_series_heat, predicted_heat, peak_threshold, tes):
    """
    Run a rule-based peak shaving simulation using a static threshold control strategy.
    
    This function implements a simple rule-based control strategy where:
    1. When predicted demand is below the peak threshold, the TES charges at maximum available rate
    2. When predicted demand exceeds the peak threshold, the TES discharges to maintain demand at threshold
    
    The simulation includes error handling and consistent results tracking.
    
    Parameters
    ----------
    network : Network
        The district heating network object
    time_steps : range
        Range of time steps to simulate
    time_series_heat : array-like
        Actual heat demand values
    predicted_heat : array-like
        Predicted heat demand values
    peak_threshold : float
        Static threshold for peak shaving (in Watts)
    tes : TES
        Thermal energy storage object
    
    Returns
    -------
    dict
        Dictionary with simulation results (state of charge, heat flow, demand values)
    dict
        Dictionary with error logs from the simulation
    """
    results = {
        'tes_state_of_charge': [],
        'tes_heat_flow': [],
        'baseline_heat_demand': [],
        'actual_heat_demand': []
    }
    error_log = {'errors': []}
    
    num_substations = len(getattr(network, 'substations', []))
    num_profiles_needed = max(num_substations, 1)
    
    # Initialize profiles with float64 dtype to avoid dtype warnings
    profiles_heat = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                               index=time_steps, dtype='float64')
    profiles_cooling = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                                  index=time_steps, dtype='float64')
    profiles_ebu_temp = pd.DataFrame({'warm': [65.0] * len(time_steps), 'cold': [20.0] * len(time_steps)}, 
                                   index=time_steps, dtype='float64')
                                   
    # Additional required profiles
    profiles_waste_heat_demand = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                                         index=time_steps, dtype='float64')
    profiles_waste_heat_temp = pd.DataFrame({'supply': [90.0] * len(time_steps), 'return': [50.0] * len(time_steps)}, 
                                       index=time_steps, dtype='float64')
    profiles_ambient_temp = pd.DataFrame({'ambient': [20.0] * len(time_steps)}, 
                                    index=time_steps, dtype='float64')
    
    # Create error log dict in the format expected by update_demands
    sim_error_log = {}
    
    print("\nStarting peak shaving simulation...")
    for t in time_steps:
        try:
            # Get demand values
            pred_demand = predicted_heat[t]
            actual_demand = time_series_heat[t]
            
            # TES Control Logic
            if pred_demand < peak_threshold:
                # Charge TES during low demand
                charge_pwr = min(tes.charge_rate, (tes.TES_capacity - tes.state_of_charge)/900)
                tes.charge(charge_pwr)
                adj_demand = actual_demand + charge_pwr
                heat_flow = -charge_pwr  # Negative for charging
            else:
                # Discharge TES during high demand
                discharge_pwr = min(actual_demand - peak_threshold, tes.discharge_rate, tes.state_of_charge/900)
                tes.discharge(discharge_pwr)
                adj_demand = actual_demand - discharge_pwr
                heat_flow = discharge_pwr  # Positive for discharging
            
            # Create modified profiles for this time step
            modified_profiles = profiles_heat.copy()
            modified_profiles_cooling = profiles_cooling.copy()
            
            # Distribute the adjusted demand across actual substations - explicitly cast to float
            demand_per_substation = float(adj_demand / max(num_substations, 1))
            for i in range(num_substations):
                modified_profiles.loc[t, str(i)] = demand_per_substation
            
            # Try to run simulation
            try:
                # Update demands with all required parameters
                try:
                    hns.update_demands(
                        t, network, sim_error_log, profiles_ebu_temp, 
                        modified_profiles, modified_profiles_cooling,
                        profiles_waste_heat_demand, profiles_waste_heat_temp, 
                        profiles_ambient_temp
                    )
                except Exception as update_error:
                    error_log['errors'].append(f"Time step {t} update_demands: {str(update_error)}")
                
                # Collect current step results regardless of simulation success
                results['tes_state_of_charge'].append(float(tes.state_of_charge))
                results['tes_heat_flow'].append(float(heat_flow))
                results['baseline_heat_demand'].append(float(actual_demand))
                results['actual_heat_demand'].append(float(adj_demand))
                
                if t % 10 == 0:
                    print(f"Completed time step {t}: TES state of charge = {tes.state_of_charge/1e6:.2f} MWh")
                    
            except Exception as sim_error:
                error_log['errors'].append(f"Time step {t} simulation: {str(sim_error)}")
                
                # Still add consistent data to results
                results['tes_state_of_charge'].append(float(tes.state_of_charge))
                results['tes_heat_flow'].append(float(heat_flow))
                results['baseline_heat_demand'].append(float(actual_demand))
                results['actual_heat_demand'].append(float(adj_demand))
                
        except Exception as e:
            print(f"Error at time step {t}: {e}")
            error_log['errors'].append(f"Time step {t}: {str(e)}")
            
            # Add consistent data to maintain array lengths
            results['tes_state_of_charge'].append(results['tes_state_of_charge'][-1] if results['tes_state_of_charge'] else 0)
            results['tes_heat_flow'].append(0.0)
            results['baseline_heat_demand'].append(float(time_series_heat[t]))
            results['actual_heat_demand'].append(float(time_series_heat[t]))
    
    # Verify all arrays are the same length
    lengths = [len(results[key]) for key in results]
    if len(set(lengths)) > 1:
        min_length = min(lengths)
        print(f"Warning: Result arrays have inconsistent lengths. Truncating to {min_length}.")
        for key in results:
            results[key] = results[key][:min_length]
    
    return results, error_log

def run_time_of_use_control(network, time_steps, time_series_heat, predicted_heat, peak_threshold, tes, timestamps):
    """
    Run a time-of-use based control strategy for thermal energy storage
    
    This function implements a time-of-use strategy where:
    1. During off-peak hours (night: 10 PM - 6 AM), TES charges at maximum rate
    2. During peak hours (morning: 6 AM - 9 AM and evening: 5 PM - 8 PM), TES discharges
    3. During regular hours, follows a modified rule-based approach with reduced peak threshold
    
    Parameters
    ----------
    network : Network
        The district heating network object
    time_steps : range
        Range of time steps to simulate
    time_series_heat : array-like
        Actual heat demand values
    predicted_heat : array-like
        Predicted heat demand values
    peak_threshold : float
        Static threshold for peak shaving (in Watts)
    tes : TES
        Thermal energy storage object
    timestamps : array-like
        Array of timestamps corresponding to time_steps
        
    Returns
    -------
    dict
        Dictionary with simulation results (state of charge, heat flow, demand values)
    dict
        Dictionary with error logs from the simulation
    """
    results = {
        'tes_state_of_charge': [],
        'tes_heat_flow': [],
        'baseline_heat_demand': [],
        'actual_heat_demand': []
    }
    error_log = {'errors': []}
    
    num_substations = len(getattr(network, 'substations', []))
    num_profiles_needed = max(num_substations, 1)
    
    # Initialize profiles with float64 dtype to avoid dtype warnings
    profiles_heat = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                               index=time_steps, dtype='float64')
    profiles_cooling = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                                  index=time_steps, dtype='float64')
    profiles_ebu_temp = pd.DataFrame({'warm': [65.0] * len(time_steps), 'cold': [20.0] * len(time_steps)}, 
                                   index=time_steps, dtype='float64')
                                   
    # Additional required profiles
    profiles_waste_heat_demand = pd.DataFrame({str(i): [0.0] * len(time_steps) for i in range(num_profiles_needed)}, 
                                         index=time_steps, dtype='float64')
    profiles_waste_heat_temp = pd.DataFrame({'supply': [90.0] * len(time_steps), 'return': [50.0] * len(time_steps)}, 
                                       index=time_steps, dtype='float64')
    profiles_ambient_temp = pd.DataFrame({'ambient': [20.0] * len(time_steps)}, 
                                    index=time_steps, dtype='float64')
    
    # Create error log dict in the format expected by update_demands
    sim_error_log = {}
    
    # Determine if we have proper timestamps
    have_timestamps = True
    try:
        if isinstance(timestamps, pd.DatetimeIndex):
            hour_of_day = timestamps.hour
        else:
            # Try to convert to DatetimeIndex
            hour_of_day = pd.DatetimeIndex(timestamps).hour
    except:
        # If timestamps can't be converted, use a synthetic day/night cycle
        print("Warning: Using synthetic day/night cycle for time-of-use strategy")
        hour_of_day = [(t % 24) for t in time_steps]
        have_timestamps = False
    
    # Adjusted peak threshold (10% lower than the rule-based approach)
    adjusted_peak_threshold = peak_threshold * 0.9
    
    print("\nStarting time-of-use control simulation...")
    for t in time_steps:
        try:
            # Get demand values
            pred_demand = predicted_heat[t]
            actual_demand = time_series_heat[t]
            
            current_hour = hour_of_day[t]
            
            # TES Control Logic based on time of day
            if 22 <= current_hour or current_hour < 6:
                # Night hours (10 PM - 6 AM): Charge at maximum available rate
                charge_pwr = min(tes.charge_rate, (tes.TES_capacity - tes.state_of_charge)/900)
                tes.charge(charge_pwr)
                adj_demand = actual_demand + charge_pwr
                heat_flow = -charge_pwr  # Negative for charging
            elif (6 <= current_hour < 9) or (17 <= current_hour < 20):
                # Peak hours (6 AM - 9 AM and 5 PM - 8 PM): Discharge to minimize peaks
                discharge_pwr = min(actual_demand - adjusted_peak_threshold, 
                                    tes.discharge_rate, 
                                    tes.state_of_charge/900)
                discharge_pwr = max(0, discharge_pwr)  # Ensure non-negative
                tes.discharge(discharge_pwr)
                adj_demand = actual_demand - discharge_pwr
                heat_flow = discharge_pwr  # Positive for discharging
            else:
                # Regular hours: Modified rule-based approach
                if pred_demand < adjusted_peak_threshold:
                    # Charge only if we're not too full (keep some capacity for night charging)
                    if tes.state_of_charge < 0.8 * tes.TES_capacity:
                        charge_pwr = min(tes.charge_rate * 0.5,  # Charge at half rate during day
                                        (0.8 * tes.TES_capacity - tes.state_of_charge)/900)
                        tes.charge(charge_pwr)
                        adj_demand = actual_demand + charge_pwr
                        heat_flow = -charge_pwr  # Negative for charging
                    else:
                        # If we're already charged enough, maintain demand
                        adj_demand = actual_demand
                        heat_flow = 0
                else:
                    # Discharge if above adjusted threshold
                    discharge_pwr = min(actual_demand - adjusted_peak_threshold, 
                                       tes.discharge_rate, 
                                       tes.state_of_charge/900)
                    tes.discharge(discharge_pwr)
                    adj_demand = actual_demand - discharge_pwr
                    heat_flow = discharge_pwr  # Positive for discharging
            
            # Create modified profiles for this time step
            modified_profiles = profiles_heat.copy()
            modified_profiles_cooling = profiles_cooling.copy()
            
            # Distribute the adjusted demand across actual substations - explicitly cast to float
            demand_per_substation = float(adj_demand / max(num_substations, 1))
            for i in range(num_substations):
                modified_profiles.loc[t, str(i)] = demand_per_substation
            
            # Try to run simulation
            try:
                # Update demands with all required parameters
                try:
                    hns.update_demands(
                        t, network, sim_error_log, profiles_ebu_temp, 
                        modified_profiles, modified_profiles_cooling,
                        profiles_waste_heat_demand, profiles_waste_heat_temp, 
                        profiles_ambient_temp
                    )
                except Exception as update_error:
                    error_log['errors'].append(f"Time step {t} update_demands: {str(update_error)}")
                
                # Collect current step results regardless of simulation success
                results['tes_state_of_charge'].append(float(tes.state_of_charge))
                results['tes_heat_flow'].append(float(heat_flow))
                results['baseline_heat_demand'].append(float(actual_demand))
                results['actual_heat_demand'].append(float(adj_demand))
                
                if t % 10 == 0:
                    hour_str = f"{current_hour:02d}:00" if have_timestamps else f"(hour {current_hour})"
                    print(f"Completed time step {t} {hour_str}: TES state of charge = {tes.state_of_charge/1e6:.2f} MWh")
                    
            except Exception as sim_error:
                error_log['errors'].append(f"Time step {t} simulation: {str(sim_error)}")
                
                # Still add consistent data to results
                results['tes_state_of_charge'].append(float(tes.state_of_charge))
                results['tes_heat_flow'].append(float(heat_flow))
                results['baseline_heat_demand'].append(float(actual_demand))
                results['actual_heat_demand'].append(float(adj_demand))
                
        except Exception as e:
            print(f"Error at time step {t}: {e}")
            error_log['errors'].append(f"Time step {t}: {str(e)}")
            
            # Add consistent data to maintain array lengths
            results['tes_state_of_charge'].append(results['tes_state_of_charge'][-1] if results['tes_state_of_charge'] else 0)
            results['tes_heat_flow'].append(0.0)
            results['baseline_heat_demand'].append(float(time_series_heat[t]))
            results['actual_heat_demand'].append(float(time_series_heat[t]))
    
    # Verify all arrays are the same length
    lengths = [len(results[key]) for key in results]
    if len(set(lengths)) > 1:
        min_length = min(lengths)
        print(f"Warning: Result arrays have inconsistent lengths. Truncating to {min_length}.")
        for key in results:
            results[key] = results[key][:min_length]
    
    return results, error_log

def sample_large_dataset(df, method='time_window', **kwargs):
    """
    Sample a large dataset to make it manageable for simulation
    
    Parameters
    ----------
    df : pandas.DataFrame
        Input dataframe with timestamp index
    method : str
        Sampling method: 'time_window', 'random', 'systematic', 'seasonal'
    **kwargs :
        Additional parameters for specific sampling methods
        
    Returns
    -------
    pandas.DataFrame
        Sampled dataframe
    """
    if not isinstance(df, pd.DataFrame):
        print("Warning: Input is not a DataFrame. Returning original data.")
        return df
    
    # Make sure we have a datetime index
    if not isinstance(df.index, pd.DatetimeIndex):
        try:
            if 'timestamp' in df.columns:
                df = df.set_index('timestamp')
                df.index = pd.to_datetime(df.index)
            else:
                print("Warning: No datetime index or timestamp column found. Returning original data.")
                return df
        except Exception as e:
            print(f"Error converting index to datetime: {e}")
            return df
    
    # Different sampling strategies
    if method == 'time_window':
        # Extract a specific time window
        start_date = kwargs.get('start_date')
        end_date = kwargs.get('end_date')
        
        if start_date and end_date:
            return df.loc[start_date:end_date]
        else:
            print("Warning: time_window method requires start_date and end_date. Returning original data.")
            return df
    
    elif method == 'random':
        # Random sampling
        n_samples = kwargs.get('n_samples', min(10000, len(df)))
        return df.sample(n=n_samples)
    
    elif method == 'systematic':
        # Take every nth sample
        step = kwargs.get('step', max(1, len(df) // 10000))
        return df.iloc[::step]
    
    elif method == 'seasonal':
        # Take samples representing different seasons
        samples = []
        years = df.index.year.unique()
        
        for year in years:
            # Winter (January)
            winter = df[(df.index.year == year) & (df.index.month == 1)]
            winter_sample = winter.iloc[:24*7] if len(winter) >= 24*7 else winter  # One week or all available
            
            # Spring (April)
            spring = df[(df.index.year == year) & (df.index.month == 4)]
            spring_sample = spring.iloc[:24*7] if len(spring) >= 24*7 else spring
            
            # Summer (July)
            summer = df[(df.index.year == year) & (df.index.month == 7)]
            summer_sample = summer.iloc[:24*7] if len(summer) >= 24*7 else summer
            
            # Fall (October)
            fall = df[(df.index.year == year) & (df.index.month == 10)]
            fall_sample = fall.iloc[:24*7] if len(fall) >= 24*7 else fall
            
            samples.extend([winter_sample, spring_sample, summer_sample, fall_sample])
        
        return pd.concat(samples)
    
    else:
        print(f"Warning: Unknown sampling method '{method}'. Returning original data.")
        return df

def create_dummy_building_data():
    """
    Create dummy building data when real data cannot be loaded
    
    Returns
    -------
    dict
        Dictionary with dummy data
    """
    print("Creating dummy building data...")
    # Create a 7-day synthetic dataset
    start_time = pd.Timestamp('2022-01-01')
    end_time = start_time + pd.Timedelta(days=7)
    timestamps = pd.date_range(start=start_time, end=end_time, freq='h')  # Use 'h' instead of 'H' to avoid warning
    
    # Create synthetic daily pattern
    hours = np.array([h for h in range(24)])
    daily_pattern = 20 + 15 * np.sin(np.pi * (hours - 8) / 12)**2
    
    # Repeat for each day
    n_days = 7
    n_hours = 24 * n_days
    demand_pattern = np.tile(daily_pattern, n_days)
    
    # Add some random variation
    kwh = demand_pattern * (1 + 0.2 * np.random.randn(n_hours))
    
    # Flow rate proportional to demand
    flow = kwh / 20 + 0.5 * np.random.randn(n_hours)
    flow = np.maximum(0.1, flow)  # Ensure positive flow
    
    # Temperatures with daily variation
    supply_temp = 65 + 5 * np.sin(np.pi * np.arange(n_hours) / 24) + np.random.randn(n_hours)
    return_temp = supply_temp - 20 - 5 * kwh / max(kwh) + 2 * np.random.randn(n_hours)
    
    # Create result dictionary
    result = {
        'heat_demand_w': kwh * 1000,  # Convert to W
        'flow_rate': flow,
        'supply_temp': supply_temp,
        'return_temp': return_temp,
        'delta_t': supply_temp - return_temp,
        'timestamps': timestamps,
    }
    
    return result

def batch_process_large_dataset(df, batch_size=720, overlap=24):
    """
    Split a large dataset into manageable batches for simulation
    
    Parameters
    ----------
    df : pandas.DataFrame
        Input dataframe
    batch_size : int
        Size of each batch in hours (default: 720 hours = 30 days)
    overlap : int
        Overlap between consecutive batches in hours (default: 24 hours)
        
    Returns
    -------
    list
        List of dataframe batches
    """
    if not isinstance(df, pd.DataFrame):
        print("Warning: Input is not a DataFrame.")
        return [df]
    
    if len(df) <= batch_size:
        return [df]  # Single batch
    
    batches = []
    start_idx = 0
    
    while start_idx < len(df):
        end_idx = min(start_idx + batch_size, len(df))
        batch = df.iloc[start_idx:end_idx].copy()
        batches.append(batch)
        
        # Move to next batch with overlap
        start_idx = end_idx - overlap
    
    print(f"Split dataset into {len(batches)} batches of size {batch_size} with {overlap} hour overlap")
    return batches

def analyze_simulation_results(results_df, energy_price_peak=0.20, energy_price_offpeak=0.10):
    """
    Perform comprehensive analysis on simulation results
    
    Parameters
    ----------
    results_df : pandas.DataFrame
        DataFrame containing simulation results
    energy_price_peak : float
        Price of energy during peak hours ($/kWh)
    energy_price_offpeak : float
        Price of energy during off-peak hours ($/kWh)
        
    Returns
    -------
    dict
        Dictionary with analysis metrics
    """
    if not isinstance(results_df, pd.DataFrame) or len(results_df) == 0:
        return {"error": "No valid data to analyze"}
    
    # Calculate time step in hours
    if isinstance(results_df.index, pd.DatetimeIndex) and len(results_df) > 1:
        time_step_hours = (results_df.index[1] - results_df.index[0]).total_seconds() / 3600
    else:
        time_step_hours = 1.0  # Default to 1 hour
    
    # Calculate basic metrics
    baseline_peak = results_df['baseline_heat_demand'].max()
    actual_peak = results_df['actual_heat_demand'].max()
    peak_reduction = baseline_peak - actual_peak
    peak_reduction_percent = (peak_reduction / baseline_peak) * 100 if baseline_peak > 0 else 0
    
    # Calculate energy metrics
    total_energy_shifted = results_df['tes_heat_flow'].sum() * time_step_hours / 1000  # kWh
    
    # Count charging and discharging hours
    charging_hours = (results_df['tes_heat_flow'] < 0).sum() * time_step_hours
    discharging_hours = (results_df['tes_heat_flow'] > 0).sum() * time_step_hours
    
    # Calculate TES utilization
    max_tes_capacity = results_df['tes_state_of_charge'].max()
    avg_tes_soc = results_df['tes_state_of_charge'].mean()
    tes_utilization = avg_tes_soc / max_tes_capacity * 100 if max_tes_capacity > 0 else 0
    
    # Calculate economic benefits
    price_differential = energy_price_peak - energy_price_offpeak
    cost_savings = abs(total_energy_shifted) * price_differential
    
    # Calculate monthly statistics if we have datetime index
    monthly_stats = {}
    if isinstance(results_df.index, pd.DatetimeIndex):
        # Group by month
        monthly_data = results_df.groupby(pd.Grouper(freq='M'))
        
        for name, group in monthly_data:
            if len(group) > 0:
                month_name = name.strftime('%Y-%m')
                month_peak_reduction = group['baseline_heat_demand'].max() - group['actual_heat_demand'].max()
                month_energy_shifted = group['tes_heat_flow'].sum() * time_step_hours / 1000
                
                monthly_stats[month_name] = {
                    'peak_reduction_kw': month_peak_reduction / 1000,
                    'energy_shifted_kwh': month_energy_shifted,
                    'cost_savings': abs(month_energy_shifted) * price_differential
                }
    
    return {
        'simulation_period': {
            'start': results_df.index[0] if isinstance(results_df.index, pd.DatetimeIndex) else "N/A",
            'end': results_df.index[-1] if isinstance(results_df.index, pd.DatetimeIndex) else "N/A",
            'total_hours': len(results_df) * time_step_hours
        },
        'peak_reduction': {
            'absolute_w': peak_reduction,
            'absolute_kw': peak_reduction / 1000,
            'percentage': peak_reduction_percent
        },
        'energy_metrics': {
            'total_energy_shifted_kwh': abs(total_energy_shifted),
            'charging_hours': charging_hours,
            'discharging_hours': discharging_hours
        },
        'tes_metrics': {
            'capacity_wh': max_tes_capacity,
            'avg_state_of_charge_wh': avg_tes_soc,
            'utilization_percentage': tes_utilization
        },
        'economic_metrics': {
            'cost_savings': cost_savings,
            'price_differential': price_differential
        },
        'monthly_stats': monthly_stats
    }

def run_sequential_simulations(data, network, control_strategy='rule_based', peak_threshold_percentile=80, batch_size=720, time_window_size=168, use_outdoor_temp=False):
    """
    Run simulations on large datasets by processing in sequential batches
    
    Parameters
    ----------
    data : pandas.DataFrame or dict
        Input data, either DataFrame with heating data or dict from process_building_data()
    network : Network
        District heating network object
    control_strategy : str
        Control strategy to use: 'rule_based' (default), 'time_of_use', or other strategies
    peak_threshold_percentile : int
        Percentile to use for peak threshold calculation (default: 80%)
    batch_size : int
        Size of each simulation batch in hours (default: 720 = 30 days)
    time_window_size : int
        Size of time window for prediction in hours (default: 168 = 7 days)
    use_outdoor_temp : bool
        Whether to incorporate outdoor temperature data into the simulation (default: False)
    
    Returns
    -------
    dict
        Combined results from all simulation batches
    """
    # Initialize empty results
    all_results = {
        'tes_state_of_charge': [],
        'tes_heat_flow': [],
        'baseline_heat_demand': [],
        'actual_heat_demand': [],
        'timestamps': []
    }
    
    # Extract heat demand data and timestamps
    if isinstance(data, dict) and 'heat_demand_w' in data:
        time_series_heat = data['heat_demand_w']
        if 'timestamps' in data:
            timestamps = data['timestamps']
        else:
            timestamps = None
            
        # Extract outdoor temperature if available
        outdoor_temp = data.get('outdoor_temp', None)
    elif isinstance(data, pd.DataFrame):
        time_series_heat = data['heat_demand_w'].values
        timestamps = data.index
        
        # Extract outdoor temperature if available
        outdoor_temp = data['outdoor_temp'].values if 'outdoor_temp' in data.columns else None
    else:
        print("Error: Invalid data format")
        return None
    
    # Check if we should get outdoor temperature data but don't have it yet
    if use_outdoor_temp and outdoor_temp is None and timestamps is not None:
        try:
            from temperature_data import get_temperature_data
            
            # Get start and end dates from timestamps
            start_date = pd.Timestamp(timestamps[0]).to_pydatetime()
            end_date = pd.Timestamp(timestamps[-1]).to_pydatetime()
            
            print(f"Fetching outdoor temperature data for {start_date} to {end_date}")
            
            # Create temperature data directory if needed
            temp_dir = Path("./temp_data")
            temp_dir.mkdir(exist_ok=True)
            
            # Fetch temperature data for Borås (BE)
            temp_df = get_temperature_data('be', start_date, end_date, False, temp_dir)
            
            if temp_df is not None:
                # Create a datetime index from original timestamps for alignment
                dt_index = pd.DatetimeIndex(timestamps)
                
                # Create a Series with temperature data
                temp_series = pd.Series(temp_df['temperature'].values, index=temp_df['datetime'])
                
                # Resample to match our timestamps
                resampled_temp = temp_series.reindex(dt_index, method='nearest')
                
                # Convert to numpy array
                outdoor_temp = resampled_temp.values
                
                print(f"Successfully integrated {len(outdoor_temp)} outdoor temperature records")
            else:
                print("Warning: Failed to fetch temperature data, continuing without it")
                outdoor_temp = None
        except Exception as e:
            print(f"Error fetching temperature data: {e}")
            print("Continuing simulation without temperature data")
            outdoor_temp = None
    
    # Create batches for processing
    n_hours = len(time_series_heat)
    n_batches = (n_hours + batch_size - 1) // batch_size
    
    print(f"Processing {n_hours} hours of data in {n_batches} batches")
    
    # Configure TES once
    tes = configure_tes(network)
    
    # Process each batch
    for batch_idx in range(n_batches):
        start_idx = batch_idx * batch_size
        end_idx = min((batch_idx + 1) * batch_size, n_hours)
        
        print(f"\nProcessing batch {batch_idx + 1}/{n_batches} (hours {start_idx} to {end_idx})")
        
        # Extract batch data
        batch_heat = time_series_heat[start_idx:end_idx]
        batch_timestamps = timestamps[start_idx:end_idx]
        
        # Generate predictions
        predicted_heat = []
        for t in range(len(batch_heat)):
            # For predictions, look back at previous time steps (limited by window size)
            lookback_start = max(0, start_idx + t - time_window_size)
            lookback_end = start_idx + t
            historical_window = time_series_heat[lookback_start:lookback_end]
            
            # If we have enough historical data, use it; otherwise use current value
            if len(historical_window) >= 24:  # At least 24 hours of history
                pred = moving_average_predictor(historical_window, len(historical_window), 
                                               window_size=min(24, len(historical_window)))
            else:
                pred = batch_heat[t]
                
            predicted_heat.append(pred)
        
        predicted_heat = np.array(predicted_heat)
          # Set peak threshold for this batch
        batch_peak_threshold = np.percentile(predicted_heat, peak_threshold_percentile)
        print(f"Batch peak threshold: {batch_peak_threshold:.2f} W")
        
        # Run simulation for this batch based on selected control strategy
        time_steps = range(len(batch_heat))
        
        if control_strategy == 'rule_based':
            # Default rule-based peak shaving strategy
            batch_results, batch_errors = run_rule_based_peak_shaving(
                network, time_steps, batch_heat, predicted_heat, 
                batch_peak_threshold, tes
            )
        elif control_strategy == 'time_of_use':
            # Time of use strategy
            batch_results, batch_errors = run_time_of_use_control(
                network, time_steps, batch_heat, predicted_heat, 
                batch_peak_threshold, tes, batch_timestamps
            )
        else:
            # Unknown strategy, use rule-based as fallback
            print(f"Warning: Unknown control strategy '{control_strategy}'. Using rule-based instead.")
            batch_results, batch_errors = run_rule_based_peak_shaving(
                network, time_steps, batch_heat, predicted_heat, 
                batch_peak_threshold, tes
            )
        
        # Store batch results
        for key in ['tes_state_of_charge', 'tes_heat_flow', 'baseline_heat_demand', 'actual_heat_demand']:
            all_results[key].extend(batch_results[key])
        all_results['timestamps'].extend(batch_timestamps)
        
        if batch_errors and batch_errors.get('errors'):
            print(f"Batch {batch_idx + 1} had {len(batch_errors['errors'])} errors")
            
    # Convert to DataFrame for easier analysis
    results_df = pd.DataFrame({
        'tes_state_of_charge': all_results['tes_state_of_charge'],
        'tes_heat_flow': all_results['tes_heat_flow'],
        'baseline_heat_demand': all_results['baseline_heat_demand'],
        'actual_heat_demand': all_results['actual_heat_demand']
    }, index=all_results['timestamps'])
    
    print(f"Completed simulations for {n_hours} hours of data")
    return results_df

def visualize_annual_results(results_df, save_path=None):
    """
    Create visualizations for annual simulation results with improved formatting
    
    Parameters
    ----------
    results_df : pandas.DataFrame
        DataFrame containing simulation results with datetime index
    save_path : str, optional
        Path to save the visualization
    """
    if not isinstance(results_df, pd.DataFrame) or len(results_df) == 0:
        print("No valid data to visualize")
        return
    
    # Resample to daily values for better visualization of long periods
    daily_df = results_df.resample('D').agg({
        'tes_state_of_charge': 'mean',
        'tes_heat_flow': 'sum',
        'baseline_heat_demand': ['mean', 'max'],
        'actual_heat_demand': ['mean', 'max']
    })
    
    # Calculate monthly peak reduction
    monthly_peaks = results_df.resample('M').max()
    monthly_peak_reduction = monthly_peaks['baseline_heat_demand'] - monthly_peaks['actual_heat_demand']
    
    # Create figure with improved layout
    fig, axs = plt.subplots(5, 1, figsize=(14, 22))
    plt.subplots_adjust(hspace=0.3)  # Add more space between subplots
    
    # Set common x-axis formatting
    date_format = '%b %d' if len(results_df) <= 31*24*2 else '%b'  # Use month-only format for longer periods
    
    # Plot 1: TES State of Charge
    axs[0].plot(results_df.index, results_df['tes_state_of_charge']/1e6, alpha=0.5, color='purple', linewidth=0.5)
    axs[0].plot(daily_df.index, daily_df[('tes_state_of_charge', 'mean')]/1e6, color='darkblue', linewidth=1.5)
    axs[0].set_title('TES State of Charge (Daily Average)', fontsize=12)
    axs[0].set_ylabel('Energy (MWh)', fontsize=10)
    axs[0].grid(True, linestyle='--', alpha=0.7)
    # Reduce x-axis label size
    axs[0].tick_params(axis='x', labelsize=8, rotation=45)
    axs[0].tick_params(axis='y', labelsize=9)
    # Format date ticks
    if isinstance(results_df.index, pd.DatetimeIndex):
        axs[0].xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter(date_format))
    
    # Plot 2: Heat Demand - Original vs Modified
    axs[1].plot(daily_df.index, daily_df[('baseline_heat_demand', 'max')]/1000, color='red', label='Baseline Peak')
    axs[1].plot(daily_df.index, daily_df[('actual_heat_demand', 'max')]/1000, color='blue', label='With TES Peak')
    axs[1].set_title('Daily Peak Heat Demand', fontsize=12)
    axs[1].set_ylabel('Power (kW)', fontsize=10)
    axs[1].legend(fontsize=9)
    axs[1].grid(True, linestyle='--', alpha=0.7)
    axs[1].tick_params(axis='x', labelsize=8, rotation=45)
    axs[1].tick_params(axis='y', labelsize=9)
    if isinstance(results_df.index, pd.DatetimeIndex):
        axs[1].xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter(date_format))
    
    # Plot 3: Daily TES Activity (Charge/Discharge)
    daily_charge = daily_df[('tes_heat_flow', 'sum')]/3600  # Convert to kWh
    axs[2].bar(daily_df.index, daily_charge/1000, color='green', alpha=0.7)
    axs[2].set_title('Daily Energy Shifted (MWh)', fontsize=12)
    axs[2].set_ylabel('Energy (MWh)', fontsize=10)
    axs[2].grid(True, linestyle='--', alpha=0.7)
    axs[2].tick_params(axis='x', labelsize=8, rotation=45)
    axs[2].tick_params(axis='y', labelsize=9)
    if isinstance(results_df.index, pd.DatetimeIndex):
        axs[2].xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter(date_format))
    
    # Plot 4: Monthly Peak Reduction
    axs[3].bar(monthly_peaks.index, monthly_peak_reduction/1000, color='orange')
    axs[3].set_title('Monthly Peak Reduction', fontsize=12)
    axs[3].set_ylabel('Power (kW)', fontsize=10)
    axs[3].grid(True, linestyle='--', alpha=0.7)
    axs[3].tick_params(axis='x', labelsize=8, rotation=45)
    axs[3].tick_params(axis='y', labelsize=9)
    if isinstance(monthly_peaks.index, pd.DatetimeIndex):
        axs[3].xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter('%b %Y'))
    
    # NEW PLOT 5: TES Utilization Heatmap
    if isinstance(results_df.index, pd.DatetimeIndex):
        # Create a pivot table with hours of day vs day of week
        results_df_with_time = results_df.copy()
        results_df_with_time['hour'] = results_df_with_time.index.hour
        results_df_with_time['day_of_week'] = results_df_with_time.index.dayofweek
        
        # Calculate TES utilization percentage
        results_df_with_time['tes_utilization'] = results_df_with_time['tes_state_of_charge'] / results_df_with_time['tes_state_of_charge'].max() * 100
        
        # Create pivot table
        pivot = results_df_with_time.pivot_table(
            values='tes_utilization', 
            index='hour', 
            columns='day_of_week',
            aggfunc='mean'
        )
        
        # Create heatmap
        im = axs[4].imshow(pivot, cmap='viridis', aspect='auto')
        
        # Set labels
        day_labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        axs[4].set_xticks(np.arange(len(day_labels)))
        axs[4].set_xticklabels(day_labels)
        axs[4].set_yticks(np.arange(0, 24, 2))  # Every 2 hours
        axs[4].set_yticklabels([f"{h}:00" for h in range(0, 24, 2)])
        axs[4].set_title('TES Utilization Pattern by Hour and Day (%)', fontsize=12)
        axs[4].set_ylabel('Hour of Day', fontsize=10)
        axs[4].set_xlabel('Day of Week', fontsize=10)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=axs[4], orientation='vertical', pad=0.01)
        cbar.set_label('TES Utilization (%)', fontsize=9)
        cbar.ax.tick_params(labelsize=8)
        
        axs[4].tick_params(axis='both', labelsize=8)
    else:
        # Alternative plot if we don't have datetime index
        # Create a TES discharge pattern histogram
        pos_flow = results_df.loc[results_df['tes_heat_flow'] > 0, 'tes_heat_flow']
        neg_flow = results_df.loc[results_df['tes_heat_flow'] < 0, 'tes_heat_flow']
        
        if len(pos_flow) > 0 or len(neg_flow) > 0:
            axs[4].hist([pos_flow/1000, neg_flow/1000], bins=20, 
                       color=['darkred', 'darkblue'], 
                       label=['Discharge', 'Charge'], 
                       alpha=0.7)
            axs[4].set_title('Distribution of TES Charge/Discharge Power', fontsize=12)
            axs[4].set_xlabel('Power (kW)', fontsize=10)
            axs[4].set_ylabel('Frequency', fontsize=10)
            axs[4].legend(fontsize=9)
            axs[4].grid(True, linestyle='--', alpha=0.7)
            axs[4].tick_params(axis='both', labelsize=8)
        else:
            axs[4].text(0.5, 0.5, 'Insufficient data for charge/discharge histogram', 
                       horizontalalignment='center', verticalalignment='center',
                       transform=axs[4].transAxes)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Visualization saved to {save_path}")
    
    plt.show()

def visualize_results(results_df, peak_threshold):
    """
    Create visualizations for peak shaving simulation results with improved formatting
    
    Parameters
    ----------
    results_df : DataFrame
        DataFrame containing simulation results
    peak_threshold : float
        Threshold for peak shaving
    """
    try:
        fig, axs = plt.subplots(4, 1, figsize=(10, 16))
        plt.subplots_adjust(hspace=0.3)  # Add space between subplots
        
        # Plot 1: TES State of Charge
        axs[0].plot(results_df['tes_state_of_charge']/1e6, color='purple')
        axs[0].set_title('TES State of Charge (MWh)', fontsize=12)
        axs[0].set_ylabel('Energy (MWh)', fontsize=10)
        axs[0].grid(True, linestyle='--', alpha=0.7)
        axs[0].tick_params(axis='x', labelsize=8)
        axs[0].tick_params(axis='y', labelsize=9)
        
        # Plot 2: TES Charge/Discharge Activity
        axs[1].plot(results_df['tes_heat_flow']/1e3, color='orange')
        axs[1].axhline(0, color='grey', linestyle='--')
        axs[1].set_title('TES Charge/Discharge Activity (kW)', fontsize=12)
        axs[1].set_ylabel('Power (kW)', fontsize=10)
        axs[1].grid(True, linestyle='--', alpha=0.7)
        axs[1].tick_params(axis='x', labelsize=8)
        axs[1].tick_params(axis='y', labelsize=9)
        
        # Plot 3: Demand Comparison
        axs[2].plot(results_df['baseline_heat_demand']/1e3, color='red', alpha=0.7, label='Baseline')
        axs[2].plot(results_df['actual_heat_demand']/1e3, color='blue', label='With TES')
        axs[2].axhline(peak_threshold/1e3, color='green', linestyle='--', label='Peak Threshold')
        axs[2].set_title('Demand Comparison (kW)', fontsize=12)
        axs[2].set_ylabel('Power (kW)', fontsize=10)
        axs[2].legend(fontsize=9)
        axs[2].grid(True, linestyle='--', alpha=0.7)
        axs[2].tick_params(axis='x', labelsize=8)
        axs[2].tick_params(axis='y', labelsize=9)
        
        # NEW PLOT 4: TES Efficiency Analysis
        # Calculate instantaneous efficiency as ratio of discharge to total (charge+discharge)
        if len(results_df) > 0:
            # Calculate cumulative energy in and out
            charge_energy = -results_df.loc[results_df['tes_heat_flow'] < 0, 'tes_heat_flow'].sum()
            discharge_energy = results_df.loc[results_df['tes_heat_flow'] > 0, 'tes_heat_flow'].sum()
            
            if charge_energy > 0:
                efficiency = (discharge_energy / charge_energy) * 100
            else:
                efficiency = 0
                
            # Calculate instantaneous SOC change vs theoretical
            soc_diff = results_df['tes_state_of_charge'].diff()
            theoretical_change = results_df['tes_heat_flow'].shift(1) * 900  # 900 seconds between steps
            
            # Filter out NaNs and zeros
            valid_idx = (theoretical_change != 0) & (~soc_diff.isna()) & (~theoretical_change.isna())
            efficiency_ratio = soc_diff[valid_idx] / theoretical_change[valid_idx]
            
            # Create a rolling efficiency window
            window_size = min(24, len(efficiency_ratio))
            if window_size > 0:
                rolling_efficiency = efficiency_ratio.rolling(window=window_size, min_periods=1).mean() * 100
                
                # Plot the rolling efficiency
                axs[3].plot(rolling_efficiency.index, rolling_efficiency, color='teal')
                axs[3].axhline(100, color='grey', linestyle='--')
                axs[3].set_ylim([0, 120])
                axs[3].set_title(f'TES Round-Trip Efficiency: {efficiency:.1f}%', fontsize=12)
                axs[3].set_ylabel('Efficiency (%)', fontsize=10)
                axs[3].grid(True, linestyle='--', alpha=0.7)
                axs[3].tick_params(axis='x', labelsize=8)
                axs[3].tick_params(axis='y', labelsize=9)
            else:
                axs[3].text(0.5, 0.5, f'Efficiency: {efficiency:.1f}%', 
                            horizontalalignment='center', 
                            verticalalignment='center',
                            transform=axs[3].transAxes,
                            fontsize=12)
        else:
            axs[3].text(0.5, 0.5, 'Insufficient data for efficiency calculation', 
                        horizontalalignment='center', 
                        verticalalignment='center',
                        transform=axs[3].transAxes)
        
        plt.tight_layout()
        plt.savefig('peak_shaving_results.png', dpi=300, bbox_inches='tight')
        plt.show()
    except Exception as plot_error:
        print(f"Error creating plots: {plot_error}")

def load_ebu_temperatures(file_path):
    """
    Load EBU temperature profiles from CSV
    
    Parameters
    ----------
    file_path : Path
        Path to CSV file
    
    Returns
    -------
    pandas.DataFrame
        DataFrame with temperature profiles
    """
    try:
        return pd.read_csv(file_path)
    except Exception as e:
        print(f"Error loading EBU temperatures: {e}")
        return pd.DataFrame({'time': range(24), 'warm': [65]*24, 'cold': [20]*24})

def run_benchmark_comparison(building_data, network, peak_threshold_percentile=80, batch_size=720):
    """
    Run a benchmark comparison between different control strategies
    
    This function runs simulations for multiple control strategies on the same dataset
    and compares their performance, producing visualizations and summary metrics.
    
    Parameters
    ----------
    building_data : dict
        Dictionary containing heat demand data and other required information
    network : Network
        The district heating network object
    peak_threshold_percentile : int
        Percentile to use for peak threshold calculation (default: 80%)
    batch_size : int
        Size of each simulation batch in hours (default: 720 = 30 days)
        
    Returns
    -------
    dict
        Dictionary with simulation results for each strategy
    pandas.DataFrame
        DataFrame with comparative analysis of different strategies
    """
    print("\n" + "="*70)
    print(" BENCHMARK COMPARISON OF DIFFERENT CONTROL STRATEGIES ".center(70))
    print("="*70)
    
    # List of strategies to compare
    strategies = ['rule_based', 'time_of_use']
    
    # Dictionary to store results for each strategy
    all_results = {}
    
    # Run simulations for each strategy
    for strategy in strategies:
        print(f"\nRunning simulation with {strategy} strategy...")
        
        # Run the simulation with current strategy
        results_df = run_sequential_simulations(
            building_data, network,
            control_strategy=strategy, 
            peak_threshold_percentile=peak_threshold_percentile,
            batch_size=batch_size
        )
        
        # Analyze results
        analysis = analyze_simulation_results(results_df)
        
        # Store results
        all_results[strategy] = {
            'results_df': results_df,
            'analysis': analysis
        }
        
        # Display summary results
        print(f"\nResults for {strategy} strategy:")
        print(f"Peak reduction: {analysis['peak_reduction']['absolute_kw']:.1f} kW ({analysis['peak_reduction']['percentage']:.1f}%)")
        print(f"Energy shifted: {analysis['energy_metrics']['total_energy_shifted_kwh']:.1f} kWh")
        print(f"Cost savings: ${analysis['economic_metrics']['cost_savings']:.2f}")
        print(f"TES utilization: {analysis['tes_metrics']['utilization_percentage']:.1f}%")
    
    # Create comparative analysis
    comparison_data = {}
    metrics = [
        'peak_reduction_percentage', 
        'energy_shifted_kwh', 
        'cost_savings', 
        'tes_utilization'
    ]
    
    for metric in metrics:
        comparison_data[metric] = []
        for strategy in strategies:
            if metric == 'peak_reduction_percentage':
                value = all_results[strategy]['analysis']['peak_reduction']['percentage']
            elif metric == 'energy_shifted_kwh':
                value = abs(all_results[strategy]['analysis']['energy_metrics']['total_energy_shifted_kwh'])
            elif metric == 'cost_savings':
                value = all_results[strategy]['analysis']['economic_metrics']['cost_savings']
            elif metric == 'tes_utilization':
                value = all_results[strategy]['analysis']['tes_metrics']['utilization_percentage']
            else:
                value = 0
            comparison_data[metric].append(value)
    
    # Create DataFrame for comparison
    comparison_df = pd.DataFrame(comparison_data, index=strategies)
    
    # Display comparison table
    print("\n" + "="*70)
    print(" STRATEGY COMPARISON SUMMARY ".center(70))
    print("="*70)
    print(comparison_df.round(2))
    
    # Create visualization of comparison
    if len(strategies) > 1:
        try:
            # Create a bar chart comparing metrics across strategies
            fig, axs = plt.subplots(2, 2, figsize=(16, 12))
            axs = axs.flatten()
            
            for i, metric in enumerate(metrics):
                axs[i].bar(strategies, comparison_data[metric], color=['steelblue', 'darkred'])
                axs[i].set_title(f'Comparison: {metric.replace("_", " ").title()}', fontsize=12)
                axs[i].set_ylabel(metric.split('_')[-1], fontsize=10)
                axs[i].grid(True, linestyle='--', alpha=0.7)
                
                # Add values on top of bars
                for j, value in enumerate(comparison_data[metric]):
                    axs[i].text(j, value + max(comparison_data[metric])*0.03, 
                             f'{value:.2f}', ha='center', fontsize=9)
            
            plt.tight_layout()
            
            # Save comparison figure
            comparison_path = Path("./results/strategy_comparison.png")
            plt.savefig(comparison_path, dpi=300)
            print(f"\nComparison visualization saved to {comparison_path}")
            
            # Create time series comparison of selected days
            if all(isinstance(all_results[s]['results_df'].index, pd.DatetimeIndex) for s in strategies):
                # Select a representative week if available
                if len(all_results[strategies[0]]['results_df']) >= 24*7:
                    # Find a week with significant activity
                    main_df = all_results[strategies[0]]['results_df']
                    activity = main_df['tes_heat_flow'].abs().rolling(24*7).sum()
                    if not activity.isna().all():
                        start_idx = activity.idxmax() - pd.Timedelta(days=3)
                        end_idx = start_idx + pd.Timedelta(days=7)
                        
                        # Create comparative plot
                        fig, axs = plt.subplots(3, 1, figsize=(16, 14))
                        
                        # Plot 1: Heat demand comparison
                        for strategy in strategies:
                            df = all_results[strategy]['results_df']
                            df = df.loc[start_idx:end_idx]
                            axs[0].plot(df.index, df['actual_heat_demand']/1000, 
                                     label=f'{strategy} demand')
                        
                        # Add baseline
                        axs[0].plot(df.index, df['baseline_heat_demand']/1000, 
                                 'k--', label='Baseline demand')
                        
                        axs[0].set_title('Heat Demand Comparison', fontsize=12)
                        axs[0].set_ylabel('Power (kW)', fontsize=10)
                        axs[0].legend(fontsize=9)
                        axs[0].grid(True, linestyle='--', alpha=0.7)
                        
                        # Plot 2: TES State of Charge comparison
                        for strategy in strategies:
                            df = all_results[strategy]['results_df']
                            df = df.loc[start_idx:end_idx]
                            axs[1].plot(df.index, df['tes_state_of_charge']/1e6, 
                                     label=f'{strategy} SOC')
                        
                        axs[1].set_title('TES State of Charge Comparison', fontsize=12)
                        axs[1].set_ylabel('Energy (MWh)', fontsize=10)
                        axs[1].legend(fontsize=9)
                        axs[1].grid(True, linestyle='--', alpha=0.7)
                        
                        # Plot 3: TES Heat Flow comparison
                        for strategy in strategies:
                            df = all_results[strategy]['results_df']
                            df = df.loc[start_idx:end_idx]
                            axs[2].plot(df.index, df['tes_heat_flow']/1000, 
                                     label=f'{strategy} heat flow')
                        
                        axs[2].set_title('TES Heat Flow Comparison', fontsize=12)
                        axs[2].set_ylabel('Power (kW)', fontsize=10)
                        axs[2].axhline(0, color='gray', linestyle='-', alpha=0.5)
                        axs[2].legend(fontsize=9)
                        axs[2].grid(True, linestyle='--', alpha=0.7)
                        
                        plt.tight_layout()
                        
                        # Save time series comparison
                        ts_path = Path("./results/time_series_comparison.png")
                        plt.savefig(ts_path, dpi=300)
                        print(f"Time series comparison saved to {ts_path}")
        
        except Exception as e:
            print(f"Warning: Failed to create comparison visualization: {e}")
    
    # Create results directory if it doesn't exist
    results_dir = Path("./results")
    results_dir.mkdir(exist_ok=True)
    
    # Save comparison results to CSV
    comparison_csv_path = results_dir / "strategy_comparison.csv"
    comparison_df.to_csv(comparison_csv_path)
    print(f"Comparison results saved to {comparison_csv_path}")
    
    # Save individual results for each strategy
    for strategy in strategies:
        strategy_csv_path = results_dir / f"{strategy}_results.csv"
        all_results[strategy]['results_df'].to_csv(strategy_csv_path)
        print(f"{strategy} results saved to {strategy_csv_path}")
    
    return all_results, comparison_df

# Example usage for PKL files
if __name__ == "__main__":
    # Check if PKL file path was provided as command-line argument
    if len(sys.argv) > 1 and sys.argv[1].endswith('.pkl'):
        pkl_file_path = sys.argv[1]
        print(f"Running simulation with PKL file: {pkl_file_path}")
          # Parse optional arguments
        sampling_method = 'seasonal'  # default
        batch_size = 720  # default: 30 days
        run_benchmark = False  # default: single strategy
        control_strategy = 'rule_based'  # default strategy
        use_outdoor_temp = False  # default: don't use temperature data
        
        # Check for additional command line arguments
        for i, arg in enumerate(sys.argv):
            if arg == '--sampling' and i+1 < len(sys.argv):
                sampling_method = sys.argv[i+1]
            elif arg == '--batch-size' and i+1 < len(sys.argv):
                batch_size = int(sys.argv[i+1])
            elif arg == '--benchmark':
                run_benchmark = True
            elif arg == '--strategy' and i+1 < len(sys.argv):
                control_strategy = sys.argv[i+1]
            elif arg == '--use-temperature' or arg == '--use-temp':
                use_outdoor_temp = True
          # Run the large PKL simulation
        results_df, analysis = run_large_pkl_simulation(
            pkl_file_path,
            sampling_method=sampling_method,
            batch_size=batch_size,
            save_results=True,
            run_benchmark=run_benchmark,
            control_strategy=control_strategy,
            use_outdoor_temp=use_outdoor_temp
        )
        
        sys.exit(0)  # Exit after PKL simulation

    # If no PKL file specified, run the standard simulation
    # ...existing code...





