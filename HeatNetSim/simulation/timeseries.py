#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 28.08.24, 20:29
#     Last change by Sina
#    *****************************************************************************
import pandas as pd
import numpy as np
from pathlib import Path
import logging
import copy
import time

from ..components.network import Network

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logger.setLevel(level=logging.WARNING)


def read_profiles(file, delimiter):
    profiles = pd.read_csv(Path(file), delimiter=delimiter)
    logger.info(f'Reading profiles from {file}.')
    #print(profiles)
    return profiles

def print_progress_bar(iteration, total, prefix='', suffix='', decimals=1, length=100, fill='█'):
    """
    Call in a loop to create terminal progress bar.
    the code is mentioned in : https://stackoverflow.com/questions/3173320/text-progress-bar-in-the-console
    """
    percent = ("{0:." + str(decimals) + "f}").format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    # logger.info('\r%s |%s| %s%% %s' % (prefix, bar, percent, suffix))
    print('\r%s |%s| %s%% %s' % (prefix, bar, percent, suffix), end="")
    # Print New Line on Complete
    if iteration == total:
        print("\n")


def check_profiles(profiles):
    if profiles['time'].dtype == int:
        print()
    elif profiles['time'].dtype == pd.Timestamp:
        print()
        # df['time'] = df['time'].apply(lambda x: pd.Timestamp.now() + pd.Timedelta(seconds=x))


def run_snapshot(network, time_step):
    network.time_step = time_step
    for i in range(len(network.substations)):
        network.substations[i+1].TES.time_step = time_step
    network = network.simulation(max_iter=100, tol=0.001, underrelaxation_factor=2.)
    return network


def not_converged(time_step, ts_variables):
    logger.error(f'CalculationNotConverged at time step {time_step}.')
    if not ts_variables["continue_on_divergence"]:
        raise ts_variables['errors'][0]


def update_network_topology(network):
    full_network = copy.deepcopy(network)  # make a copy of the fully connected network
    network_nodes = full_network.nodes
    network_pipes = full_network.pipelines
    network_resistances = full_network.resistances

    # Check which nodes need to be removed
    removed_nodes = dict()
    remaining_nodes = dict()
    for i, node in list(network_nodes.items()):
        if node.flow == 0:
            removed_nodes[i] = node
        else:
            remaining_nodes[i - len(removed_nodes)] = node

    # Check which pipelines need to be removed
    removed_pipes = dict()
    remaining_pipes = dict()
    for i, pipe in list(network_resistances.items()):
        if (pipe.inlet_index in removed_nodes.keys()) or (pipe.outlet_index in removed_nodes.keys()):
            pipe.valve = 1
        else:
            pipe.valve = 0
        if pipe.valve == 1:
            removed_pipes[i] = pipe
        else:
            pipe.inlet_index = list(remaining_nodes.keys())[list(remaining_nodes.values()).index(pipe.inlet)]
            pipe.outlet_index = list(remaining_nodes.keys())[list(remaining_nodes.values()).index(pipe.outlet)]
            remaining_pipes[i - len(removed_pipes)] = pipe

    return Network(nodes=remaining_nodes, pipelines=None, resistances=remaining_pipes)

def run_time_series(network, file_heat=None, file_cooling=None, file_ebu_temp=None, file_waste_heat_demand=None,
                    file_waste_heat_temp=None, file_ambient_temp=None):
    # create a copy of the input network
    full_network = copy.deepcopy(network)

    if network.use_TES == True:
        results_to_save = ['nodal_pressure', 'nodal_temperature', 'pipeline_massflow', 'heating_flow', 'cooling_flow',
                          'ebu_thermal_consumption', 'ebu_elec_consumption_HP', 'ebu_elec_consumption_chiller',
                          'elec_demand_HP_all', 'elec_demand_chiller_all', 'elec_demand_pump_all',
                          'elec_demand_substation_single', 'state_of_charge_TES', 'mode_TES', 'TES_capacity',
                           'waste_heat_electrolyzer']
    elif network.use_TES == False:
        results_to_save = ['nodal_pressure', 'nodal_temperature', 'pipeline_massflow', 'heating_flow', 'cooling_flow',
                           'ebu_thermal_consumption', 'ebu_elec_consumption_HP', 'ebu_elec_consumption_chiller',
                           'elec_demand_HP_all', 'elec_demand_chiller_all', 'elec_demand_pump_all',
                           'elec_demand_substation_single', 'waste_heat_electrolyzer']
    results_to_save = ['nodal_pressure', 'nodal_temperature', 'pipeline_massflow', 'heating_flow', 'cooling_flow',
                           'ebu_thermal_consumption', 'ebu_elec_consumption_HP', 'ebu_elec_consumption_chiller',
                           'elec_demand_HP_all', 'elec_demand_chiller_all', 'elec_demand_pump_all',
                           'elec_demand_substation_single']

    results = dict([(k, []) for k in results_to_save])

    # read profiles
    if file_heat is not None and file_cooling is not None and file_ebu_temp is not None:
        profiles_heat = file_heat
        profiles_cooling = file_cooling
        profiles_ebu_temp = file_ebu_temp
        time_steps = profiles_heat.index
    else:
        time_steps = range(5)  # test with 5 fictitious time steps
        print(f"Need input data for heating, cooling demand and temperature values of warm and cold pipeline.")

    if file_waste_heat_demand is not None:
        profiles_waste_heat_demand = file_waste_heat_demand
        profiles_waste_heat_temp = file_waste_heat_temp
    else:
        profiles_waste_heat_demand = None
        profiles_waste_heat_temp = None

    if file_ambient_temp is not None:
        profiles_ambient_temp = file_ambient_temp
    else:
        profiles_ambient_temp = None

    if len(profiles_heat.index) != len(profiles_cooling.index):
        print(f"Time steps of demand data do not fit!")
    if profiles_waste_heat_demand is not None:
        if (len(profiles_heat.index) != len(profiles_waste_heat_demand.index) or
                len(profiles_heat.index) != len(profiles_waste_heat_temp.index)):
            print(f"Time steps of waste heat demand data do not fit!")

    # set number of time steps in network
    full_network.time_steps = time_steps.stop

    # create error log to record the time step indices where error occurs
    error_log = list()

    # set time step length in network and pipelines
    delta_t = profiles_heat['Time'].iloc[1] - profiles_heat['Time'].iloc[0]
    full_network.delta_t = delta_t
    for i in range(len(network.pipelines)):
        full_network.pipelines[i + 1].delta_t = delta_t
    for i in range(len(network.substations)):
        full_network.substations[i + 1].TES.delta_t = delta_t
    full_network.energyBalancingUnits[1].TES.delta_t = delta_t

    return (full_network, results, time_steps, profiles_ebu_temp, profiles_heat, profiles_cooling,
            profiles_waste_heat_demand, profiles_waste_heat_temp, profiles_ambient_temp, error_log)

def save_time_series_results(network, results, save_nodal_pressure=True, save_nodal_temperature=True,
                             save_pipeline_massflow=True, save_heating_flow=True, save_cooling_flow=True,
                             save_ebu_thermal_consumption=True, save_ebu_elec_consumption=True,
                             save_elec_demand_HP_all=True, save_elec_demand_chiller_all=True,
                             save_elec_demand_pump_all=True, save_elec_demand_HP_chiller_single=True,
                             save_state_of_charge_TES=True, save_waste_heat_electrolyzer=True):
    if save_nodal_pressure:
        results['nodal_pressure'].append([float(node.pressure) for node in network.nodes.values()])
    if save_nodal_temperature:
        results['nodal_temperature'].append([float(node.temperature) for node in network.nodes.values()])
    if save_pipeline_massflow:
        results['pipeline_massflow'].append([float(pipeline.flow_rate) for pipeline in network.pipelines.values()])
    if save_elec_demand_HP_chiller_single:
        results['elec_demand_substation_single'].append(
            [(float(substation.heatPump.P_el) + float(substation.compressionChiller.P_el) + float(substation.pump.P_el))
             for substation in network.substations.values()])
    if save_state_of_charge_TES:
        if network.location_TES == 'substations':
            results['state_of_charge_TES'].append([float(substation.TES.state_of_charge) for substation in
                                                       network.substations.values()])
            results['mode_TES'].append([substation.TES.mode for substation in
                                            network.substations.values()])
            results['TES_capacity'].append([float(substation.TES.TES_capacity) for substation in
                                                network.substations.values()])
        elif network.location_TES == 'ebu':
            results['state_of_charge_TES'].append([float(network.energyBalancingUnits[1].TES.state_of_charge)])
            results['mode_TES'].append([network.energyBalancingUnits[1].TES.mode])
            results['TES_capacity'].append([float(network.energyBalancingUnits[1].TES.TES_capacity)])

    (heating_flow, cooling_flow, p_el_HP, p_el_chiller, ebu_thermal_consumption, ebu_elec_consumption_HP,
     ebu_elec_consumption_chiller, p_el_pump) = network.calc_demand()
    electricity_demand_HP_all = p_el_HP
    electricity_demand_chiller_all = p_el_chiller
    electricity_demand_pump_all = p_el_pump

    if save_heating_flow:
        results['heating_flow'].append([float(network.heating_flow)])
    if save_cooling_flow:
        results['cooling_flow'].append([float(network.cooling_flow)])
    if save_ebu_thermal_consumption:
        results['ebu_thermal_consumption'].append([float(network.ebu_thermal_consumption)])
    if save_elec_demand_HP_all:
        results['elec_demand_HP_all'].append([float(electricity_demand_HP_all)])
    if save_elec_demand_chiller_all:
        results['elec_demand_chiller_all'].append([float(electricity_demand_chiller_all)])
    if save_elec_demand_pump_all:
        results['elec_demand_pump_all'].append([float(electricity_demand_pump_all)])
    if save_ebu_elec_consumption:
        results['ebu_elec_consumption_HP'].append([float(ebu_elec_consumption_HP)])
        results['ebu_elec_consumption_chiller'].append([float(ebu_elec_consumption_chiller)])
    if save_waste_heat_electrolyzer:
        results['waste_heat_electrolyzer'].append([float(network.wasteHeatSources[1].cooling_demand_pri)])

    return results

def update_demands(t, full_network, results, profiles_ebu_temp, profiles_heat, profiles_cooling,
                   profiles_waste_heat_demand, profiles_waste_heat_temp, profiles_ambient_temp, error_log,
                   delta_T_adapt=0):
    start = time.time()
    full_network.ebu_warm = profiles_ebu_temp['warm'].iloc[t] + delta_T_adapt
    full_network.ebu_cold = profiles_ebu_temp['cold'].iloc[t]

    for i in full_network.substations.keys():
        full_network.substations[int(i)].heatPump.ebu_warm = full_network.ebu_warm
        full_network.substations[int(i)].update_demands(profiles_heat[str(profiles_heat.columns[i])].iloc[t],
                                                        profiles_cooling[str(profiles_cooling.columns[i])].iloc[t])
    if profiles_ambient_temp is not None:
        full_network.update_ambient_temp(profiles_ambient_temp['temp'].iloc[t])
    if full_network.wasteHeatSources is not None:
        for i in full_network.wasteHeatSources.keys():
            full_network.wasteHeatSources[int(i)].ebu_cold = full_network.ebu_cold
            (full_network.wasteHeatSources[int(i)].update_demands
             (0, profiles_waste_heat_demand[str(profiles_waste_heat_demand.columns[i])].iloc[t],
              profiles_waste_heat_temp[str(profiles_waste_heat_temp.columns[i])].iloc[t]))

def controller(t, full_network):
    if t == 0:
        print(f"use TES")
        full_network.location_TES = 'substations'
        for i in range(len(full_network.substations)):
            full_network.substations[i + 1].TES.TES_capacity = 50000000  # J
            full_network.substations[i + 1].TES.state_of_charge = \
                (full_network.substations[i + 1].TES.TES_capacity * 0.5)
            full_network.substations[i + 1].P_el_PV = 1000  # <------ input from PV system in W
            full_network.substations[i + 1].P_el_discharge = 16000  # <------ discharge TES when higher than this value

    for i in range(0, len(full_network.substations)):
        full_network.substations[i + 1].controller_PV_TES()

def simulation(t, full_network, profiles_heat, error_log, results):
    try:
        start_simulation = time.time()
        network = run_snapshot(full_network, t)
        finish_simulation = time.time()
    except RuntimeError:
        error_log.append([full_network, profiles_heat.iloc[t]])
    finish = time.time()

    results = save_time_series_results(full_network, results, save_nodal_pressure=True, save_nodal_temperature=True,
                                       save_pipeline_massflow=True, save_heating_flow=True, save_cooling_flow=True,
                                       save_ebu_thermal_consumption=True, save_ebu_elec_consumption=True, 
                                       save_elec_demand_HP_all=True, save_elec_demand_chiller_all=True,
                                       save_elec_demand_pump_all=True, save_elec_demand_HP_chiller_single=True,
                                       save_state_of_charge_TES=True, save_waste_heat_electrolyzer=False)
    return full_network, results

def simulation_old(t, full_network, results, profiles_ebu_temp, profiles_heat, profiles_cooling,
                   profiles_waste_heat_demand, profiles_waste_heat_temp, profiles_ambient_temp, error_log):
    start = time.time()
    full_network.ebu_warm = profiles_ebu_temp['warm'].iloc[t]
    full_network.ebu_cold = profiles_ebu_temp['cold'].iloc[t]

    for i in full_network.substations.keys():
        full_network.substations[int(i)].heatPump.ebu_warm = full_network.ebu_warm
        full_network.substations[int(i)].update_demands(profiles_heat[str(profiles_heat.columns[i])].iloc[t],
                                                        profiles_cooling[str(profiles_cooling.columns[i])].iloc[t])
    if profiles_ambient_temp is not None:
        full_network.update_ambient_temp(profiles_ambient_temp['temp'].iloc[t])
    if full_network.wasteHeatSources is not None:
        for i in full_network.wasteHeatSources.keys():
            full_network.wasteHeatSources[int(i)].ebu_cold = full_network.ebu_cold
            (full_network.wasteHeatSources[int(i)].update_demands
             (0, profiles_waste_heat_demand[str(profiles_waste_heat_demand.columns[i])].iloc[t],
              profiles_waste_heat_temp[str(profiles_waste_heat_temp.columns[i])].iloc[t]))

    ############################################## CONTROLLER SUBSTATION ##############################################

    if t == 0:
        print(f"use TES")
        full_network.location_TES = 'substations'
        for i in range(len(full_network.substations)):
            full_network.substations[i + 1].TES.TES_capacity = 50000000  # J
            full_network.substations[i + 1].TES.state_of_charge = \
                (full_network.substations[i + 1].TES.TES_capacity * 0.5)
            full_network.substations[i + 1].P_el_PV = 1000  # <------ input from PV system in W
            full_network.substations[i + 1].P_el_discharge = 16000  # <------ discharge TES when higher than this value

    for i in range(0, len(full_network.substations)):
        full_network.substations[i + 1].controller_PV_TES()
    ############################################## CONTROLLER SUBSTATION ##############################################

    try:
        start_simulation = time.time()
        network = run_snapshot(full_network, t)
        finish_simulation = time.time()
    except RuntimeError:
        error_log.append([full_network, profiles_heat.iloc[t]])
    finish = time.time()

    results = save_time_series_results(full_network, results, save_nodal_pressure=True, save_nodal_temperature=True,
                                       save_pipeline_massflow=True, save_heating_flow=True, save_cooling_flow=True,
                                       save_ebu_thermal_consumption=True, save_ebu_elec_consumption=True,
                                       save_elec_demand_HP_all=True, save_elec_demand_chiller_all=True,
                                       save_elec_demand_pump_all=True, save_elec_demand_HP_chiller_single=True,
                                       save_state_of_charge_TES=True)
    return full_network, results