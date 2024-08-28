#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 28.08.24, 21:07
#     Last change by Sina
#    *****************************************************************************

import HeatNetSim as hns
from pathlib import Path
import pandas as pd

print(f"start HeatNetSim")

# read in data for demands
time_series_heat = hns.read_profiles(Path("./data/input/heat_demands.csv"), delimiter=';')
time_series_cooling = hns.read_profiles(Path("./data/input/cooling_demands.csv"), delimiter=';')
time_series_ebu_temp = hns.read_profiles(Path("./data/input/ebu_temperatures.csv"), delimiter=';')
time_series_ambient_temp = None

time_series_waste_heat_demand = None
time_series_waste_heat_temp = None

# create network
network = hns.create_network_from_csv(Path("./"))
network.use_TES = False
print(f"network is created")

# prepare simulation
(network, results, time_steps, profiles_ebu_temp, profiles_heat, profiles_cooling, profiles_waste_heat_demand,
 profiles_waste_heat_temp, profiles_ambient_temp, error_log) = \
    hns.run_time_series(network, time_series_heat, time_series_cooling, time_series_ebu_temp,
                        time_series_waste_heat_demand, time_series_waste_heat_temp, time_series_ambient_temp)

# start simulation
for t in time_steps:
    hns.update_demands(t, network, results, profiles_ebu_temp, profiles_heat, profiles_cooling,
                       profiles_waste_heat_demand, profiles_waste_heat_temp, profiles_ambient_temp, error_log)
    network.include_temperature_calculation = True
    network, results = hns.simulation(t, network, profiles_heat, error_log, results)

print(f"time series running completed")

# save data in csv
results = pd.DataFrame(data=results)
results.insert(0, 'Time', [0]* (time_series_heat.shape[0]), True)
results['Time'] = time_series_heat['Time'].iloc[:]
print(results)
results.to_csv(Path("./data/output/results.csv"))

