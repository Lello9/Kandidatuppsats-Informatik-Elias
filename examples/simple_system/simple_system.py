# import sys
# import os
# sys.path.append(os.path.dirname(__file__))

import HeatNetSim as hns
from pathlib import Path
import numpy as np

# read in data for demands
time_series_heat = hns.read_profiles(Path("./data/input/heat_demands.csv"), delimiter=';')
time_series_cooling = hns.read_profiles(Path("./data/input/cooling_demands.csv"), delimiter=';')
time_series_ebu_temp = hns.read_profiles(Path("./data/input/ebu_temperatures.csv"), delimiter=';')

time_series_waste_heat_demand = None
time_series_waste_heat_temp = None

network = hns.create_network_from_csv(Path('.'))

network, pressure, temperature, mass_flow = hns.timeseries_simulation.run_time_series_simulation\
    (network, time_series_heat, time_series_cooling, time_series_ebu_temp, time_series_waste_heat_demand, time_series_waste_heat_temp)

print(pressure)

# save data in csv
# np.savetxt(Path("./data/output/pressure.csv"), pressure, delimiter=',')
# np.savetxt(Path("./data/output/temperature.csv"), temperature, delimiter=",")
# np.savetxt(Path("./data/output/mass_flow.csv"), mass_flow, delimiter=",")


