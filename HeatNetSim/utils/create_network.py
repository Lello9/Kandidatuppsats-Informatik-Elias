#  #!/usr/bin/env python
#  -*- coding: utf-8 -*-
#  ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#   *****************************************************************************
import pandas as pd
import numpy as np
from collections import OrderedDict
from pathlib import Path
import pickle

from ..components.pipeline import Pipeline
from ..components.node import Node
from ..components.substation import Substation
from ..components.wasteHeatSource import WasteHeatSource
from ..components.energyBalancingUnit import EnergyBalancingUnit
from ..components.network import Network
from ..utils.exception import *

def read_nodes(path_to_file: Path) -> dict:
    """

    :param path_to_file:
    :return:
    """
    nodes = dict()
    df_node = pd.read_csv(path_to_file, delimiter=';')
    df_node = df_node.replace({np.nan: None})

    for row_index, row in df_node.iterrows():
        nodes[row['node_index']] = Node(node_index=row['node_index'],
                                        pressure_pa=row['pressure_pa'],
                                        # temperature=row['temperature_k'],
                                        # delta_T_pri=row['delta_T_pri'],
                                        altitude=row['altitude_m'],
                                        node_type=row['node_type'],
                                        node_mode=row['node_mode'])

    return nodes

def read_pipelines(path_to_file: Path, network_nodes: dict) -> dict:
    """

    :param path_to_file:
    :param network_nodes:
    :return:
    """

    pipelines = dict()
    df_pipe = pd.read_csv(path_to_file, delimiter=';')
    df_pipe = df_pipe.replace({np.nan: None})

    for row_index, row in df_pipe.iterrows():
        pipelines[row['pipeline_index']] = Pipeline(pipeline_index=row['pipeline_index'],
                                                    inlet=network_nodes[row['inlet_index']],
                                                    outlet=network_nodes[row['outlet_index']],
                                                    diameter=row['diameter_m'],
                                                    length=row['length_m'],
                                                    roughness=row['roughness_m'],
                                                    thickness_insulation=row['thickness_insulation_m'],
                                                    heat_conductivity=row['heat_conductivity_insulation'],
                                                    pipe_mode=row['pipe_mode'])

    return pipelines

def read_substations(path_to_file: Path, network_nodes: dict) -> dict:
    """

    :param path_to_file:
    :param network_nodes:
    :return:
    """
    substations = dict()
    df_substation = pd.read_csv(path_to_file, delimiter=';')
    df_substation = df_substation.replace({np.nan: None})

    for row_index, row in df_substation.iterrows():
        substations[row['substation_index']] = Substation(substation_index=row['substation_index'],
                                                          inlet=network_nodes[row['inlet_index']],
                                                          outlet=network_nodes[row['outlet_index']],
                                                          heat_demand_consumer=None,
                                                          heat_demand_pri=None,
                                                          cooling_demand_consumer=None,
                                                          cooling_demand_pri=None,
                                                          T_sec=row['T_set_sec'],
                                                          delta_T_sec=row['delta_T_sec'],
                                                          delta_T_pri=row['delta_T_pri'],
                                                          heat_exchange=row['heat_exchange'],
                                                          cooling_exchange=row['cooling_exchange'])
    return substations

def read_wasteHeatSource(path_to_file: Path, network_nodes: dict) -> dict:
    """

    :param path_to_file:
    :param network_nodes:
    :return:
    """
    wasteHeatSources = dict()
    df_wasteHeatSource = pd.read_csv(path_to_file, delimiter=';')
    df_wasteHeatSource = df_wasteHeatSource.replace({np.nan: None})

    for row_index, row in df_wasteHeatSource.iterrows():
        wasteHeatSources[row['waste_heat_index']] = WasteHeatSource(waste_heat_index=row['waste_heat_index'],
                                                                    inlet=network_nodes[row['inlet_index']],
                                                                    outlet=network_nodes[row['outlet_index']],
                                                                    cooling_demand_pri=None,
                                                                    T_sec=row['T_set_sec'],
                                                                    # delta_T_sec=row['delta_T_sec'],
                                                                    delta_T_pri=row['delta_T_pri'])
    return wasteHeatSources


def read_energyBalancingUnits(path_to_file: Path, network_nodes: dict) -> dict:
    """

    :param path_to_file:
    :param network_nodes:
    :return:
    """
    energyBalancingUnits = dict()
    df_energyBalancingUnit = pd.read_csv(path_to_file, delimiter=';')
    df_energyBalancingUnit = df_energyBalancingUnit.replace({np.nan: None})

    for row_index, row in df_energyBalancingUnit.iterrows():
        energyBalancingUnits[row['ebu_index']] = EnergyBalancingUnit(ebu_index=row['ebu_index'],
                                                                     inlet=network_nodes[row['inlet_index']],
                                                                     outlet=network_nodes[row['outlet_index']])
    return energyBalancingUnits

def create_network_from_csv(path_to_folder: Path) -> Network:
    """

    :param path_to_folder:
    :return:
    """
    all_files = list(path_to_folder.glob('*.csv'))
    # nodes = read_nodes(Path('./' + '_'.join(all_files[0].stem.split('_')[:-1]) + '_nodes.csv'))
    nodes = read_nodes(Path(str(path_to_folder) + '/' + '_'.join(all_files[0].stem.split('_')[:-1]) + '_nodes.csv'))

    network_components = {'node': nodes,  # the dataset should have at least node
                          'pipeline': None,
                          'substation': None,
                          'wasteHeatSource': None,
                          'energyBalancingUnit': None}

    for file in all_files:
        file_name = file.stem
        if 'node' in file_name:
            pass
        elif 'pipeline' in file_name:
            pipelines = read_pipelines(file, nodes)
            network_components['pipeline'] = pipelines
        elif 'substation' in file_name:
            substations = read_substations(file, nodes)
            network_components['substation'] = substations
        elif 'waste_heat' in file_name:
            wasteHeatSources = read_wasteHeatSource(file, nodes)
            network_components['wasteHeatSource'] = wasteHeatSources
        elif 'energybalancingunit' in file_name:
            energyBalancingUnits = read_energyBalancingUnits(file, nodes)
            network_components['energyBalancingUnit'] = energyBalancingUnits

        else:
            raise FileNameError(f'Please check the file name {file_name}.csv')

    return Network(nodes=network_components['node'],
                   pipelines=network_components['pipeline'],
                   substations=network_components['substation'],
                   wasteHeatSources=network_components['wasteHeatSource'],
                   energyBalancingUnits=network_components['energyBalancingUnit'])

def load_network_from_csv(path_to_folder: Path) -> Network:

    return Network(nodes=network_nodes,
                   pipelines=network_pipelines,
                   substations=network_substations,
                   wasteHeatSources=network_wasteHeatSources,
                   energyBalancingUnits=network_ebu)