# import sys
# import os
# sys.path.append(os.path.dirname(__file__))

import HeatNetSim as hns
from pathlib import Path
import numpy as np
import pandas as pd

# read in data for demands
time_series_heat = hns.read_profiles(Path("./data/input/heat_demands.csv"), delimiter=';')
time_series_cooling = hns.read_profiles(Path("./data/input/cooling_demands.csv"), delimiter=';')
time_series_ebu_temp = hns.read_profiles(Path("./data/input/ebu_temperatures.csv"), delimiter=';')

time_series_waste_heat_demand = None
time_series_waste_heat_temp = None

network = hns.create_network_from_csv(Path('.'))

# prepare simulation
network, results, time_steps, profiles_ebu_temp, profiles_heat, profiles_cooling, profiles_waste_heat_demand, profiles_waste_heat_temp = hns.timeseries.run_time_series\
    (network, time_series_heat, time_series_cooling, time_series_ebu_temp, time_series_waste_heat_demand, time_series_waste_heat_temp)

# start simulation
for t in time_steps:
    network, results = hns.simulation(t, network, results, profiles_ebu_temp, profiles_heat, profiles_cooling, profiles_waste_heat_demand, profiles_waste_heat_temp)
print(f"time series running completed")

results_pressure = pd.DataFrame(data=results['nodal_pressure'])
results_flow_rate = pd.DataFrame(data=results['pipeline_flowrate'])

print(results_pressure)
print(results_flow_rate)
