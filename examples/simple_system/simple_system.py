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
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import HeatNetSim as hns
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt  # <--- Ny import

# read in data for demands
time_series_heat = hns.read_profiles(Path("./data/input/heat_demands.csv"), delimiter=';')
time_series_cooling = hns.read_profiles(Path("./data/input/cooling_demands.csv"), delimiter=';')
time_series_ebu_temp = hns.read_profiles(Path("./data/input/ebu_temperatures.csv"), delimiter=';')
time_series_ambient_temp = None

time_series_waste_heat_demand = None
time_series_waste_heat_temp = None

stop_at_time_step = 100  # eller 200, eller ett lagom värde du vill testa


time_series_heat = time_series_heat[:stop_at_time_step]
time_series_cooling = time_series_cooling[:stop_at_time_step]
time_series_ebu_temp = time_series_ebu_temp[:stop_at_time_step]

network = hns.create_network_from_csv(Path('.'))

# prepare simulation
(network, results, time_steps, profiles_ebu_temp, profiles_heat, profiles_cooling, profiles_waste_heat_demand,
 profiles_waste_heat_temp, profiles_ambient_temp, error_log) = \
    hns.run_time_series(network, time_series_heat, time_series_cooling, time_series_ebu_temp,
                        time_series_waste_heat_demand, time_series_waste_heat_temp, time_series_ambient_temp,
                        delta_t=900, simple_system=True)

# start simulation
for t in time_steps:
    hns.update_demands(t, network, results, profiles_ebu_temp, profiles_heat, profiles_cooling, profiles_waste_heat_demand,
               profiles_waste_heat_temp, profiles_ambient_temp, error_log)
    network, results = hns.simulation(t, network, profiles_heat, error_log, results, simple_system=True)
print(f"time series running completed")

# warning in case of negative pressure value
for i in time_steps:
    negative_value = any(x < 0 for x in results['nodal_pressure'][i])
    if negative_value:
        print(f"Warning: negative pressure value in results!")

# save data in csv
results = pd.DataFrame(data=results)
print(results)
print(results['nodal_temperature'])

# ======================== NYTT: Plotta temperaturer ========================

temperatures = results['nodal_temperature']

for i in range(len(temperatures[0])):  # för varje nod
    plt.plot([t[i] for t in temperatures], label=f'Nod {i+1}')

plt.xlabel("Tidssteg")
plt.ylabel("Temperatur (K)")
plt.title("Temperatur i noder över tid")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()
