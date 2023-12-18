#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#    *****************************************************************************
import math

import HeatNetSim.components.energyBalancingUnit
from pyparsing import col
from collections import OrderedDict
from scipy import sparse
import numpy as np


def create_connection_matrix(n_nodes: int, components: dict, component_type: int, sparse_matrix: bool = False):
    row_ind = list()
    col_ind = list()
    data = list()

    if not sparse_matrix:
        cnx = np.zeros((n_nodes, n_nodes))

    for comp in components.values():
        i = comp.inlet_index - 1
        j = comp.outlet_index - 1
        if sparse_matrix:
            row_ind.append(i)
            col_ind.append(j)
            data.append(component_type)
        else:
            cnx[i][j] = component_type
            cnx[j][i] = component_type

    if sparse_matrix:
        cnx = sparse.coo_matrix((data, (row_ind, col_ind)))
    return cnx

def forward_substitution(L, b):
    n_row = len(b)

    z = np.zeros(n_row)

    for row in range(n_row):
        res = b[row]
        for i in range(row - 1, -1):
            res = res - L[row, i] * z[i]
        z[row] = res
    return z

def backward_substitution(U, z):
    n_row = len(z)
    x = np.zeros(n_row)

    return x

def levenberg_marquardt_damping_factor(m, s, b):
    return 10 ** (m * math.log10(s + b))

def delete_matrix_rows_and_columns(matrix, to_remove):
    new_matrix = matrix

    new_matrix = np.delete(new_matrix, to_remove, 0)  # delete rows
    new_matrix = np.delete(new_matrix, to_remove, 1)  # delete columns

    return new_matrix

#############################################################################################################

def gas_mixture_transportation(connection, time_step):
    composition_history = connection.composition_history
    batch_location_history = connection.batch_location_history
    length = connection.length
    velocity = connection.flow_velocity
    if velocity is None:
        velocity = 0
    if velocity >= 0:
        outlet_composition = connection.outlet.gas_mixture.composition
    else:
        outlet_composition = connection.inlet.gas_mixture.composition

    while batch_location_history[0] >= length:  # if the head of a batch reached the end of the pipeline
        outlet_composition = composition_history[0]
        composition_history, batch_location_history = composition_history[1:], batch_location_history[1:]

    batch_location_history = np.append(batch_location_history, 0)
    composition_history = np.append(composition_history, connection.inlet.gas_mixture.composition)
    batch_location_history += time_step * velocity

    # update connection composition and batch location history
    connection.composition_history = composition_history
    connection.batch_location_history = batch_location_history
    return outlet_composition, connection

#############################################################################################################

def gas_mixture_transportation(total_length, section_length, mass_flow, inlet_composition, outlet_composition, rho,
                               cross_section_area, time_step, composition, location):

    velocity = mass_flow_to_velocity(mass_flow, rho, cross_section_area)

    while location[0] >= total_length:
        outlet_composition = composition[0]
        composition, location = composition[1:], location[1:]

    location = np.append(location, 0)
    composition = np.append(composition, inlet_composition)
    if (total_length / section_length).is_integer():
        for i in range(int(total_length / section_length)):
            location[np.where((location >= i * section_length) & (location <= (i + 1) * section_length))] += time_step * velocity[i]
    else:
        print("total length should be an integer multiple of section length.")
    return outlet_composition, location, composition

def temperature_transportation(total_length, section_length, mass_flow, inlet_temperature, outlet_temperature,
                               cross_section_area, time_step, temperature, location):

    velocity = mass_flow_to_velocity(mass_flow, rho, cross_section_area)

    while location[0] >= total_length:
        outlet_temperature = temperature[0]
        temperature, location = temperature[1:], location[1:]

    location = np.append(location, 0)
    temperature = np.append(temperature, inlet_temperature)
    if (total_length / section_length).is_integer():
        for i in range(int(total_length / section_length)):
            location[np.where((location >= i * section_length) & (location <= (i + 1) * section_length))] += time_step * velocity[i]
    else:
        print("total length should be an integer multiple of section length.")
    return outlet_temperature, location, temperature

def calculate_junction_composition(outlet_mass_flow_1, outlet_mass_flow_2, gas_mixture1, gas_mixture2,
                                    outlet_composition_1, outlet_composition_2):
    specific_gas_constant1 = 8314.46261815324 / gas_mixture1.MolarMass
    specific_gas_constant2 = 8314.46261815324 / gas_mixture2.MolarMass
    rho1 = gas_mixture1.P / specific_gas_constant1 / gas_mixture1.T / gas_mixture1.Z
    rho2 = gas_mixture2.P / specific_gas_constant2 / gas_mixture2.T / gas_mixture2.Z

    q1 = outlet_mass_flow_1 / rho1
    q2 = outlet_mass_flow_2 / rho2

    junction_gas_composition = dict()
    total_volumetric_flow_rate = q1 + q2
    for gas in outlet_composition_1.keys():
        junction_gas_composition[gas] = (outlet_composition_1[gas] * q1 + outlet_composition_2[
            gas] * q2) / total_volumetric_flow_rate
    return junction_gas_composition

#############################################################################################################

def calculate_nodal_inflow_states(nodes, connections, connections_energybalancingunit, mapping_connections, flow_matrix, time_step, delta_t, time_step_reset):
    # real time
    time_real = (time_step + 1) * delta_t
    # real time updated in case of temperature step
    time = (time_step - time_step_reset + 1) * delta_t

    nodal_total_inflow = np.sum(np.where(flow_matrix > 0, flow_matrix, 0), axis=1)

    nodal_gas_inflow_temperature = dict()
    i_nodes_dynamic = list()

    for i_node, node in nodes.items():  # iterate over all nodes
        inflow_from_node = np.where(flow_matrix[i_node-1] > 0)[0]  # find the supplying nodes
        if len(inflow_from_node) == 0:
            pass
        else:
            inflow_from_node += 1

        total_inflow = nodal_total_inflow[i_node-1]
        total_inflow_temperature_times_flow_rate = 0

        for inlet_index in inflow_from_node:
            inflow_rate = flow_matrix[i_node-1][inlet_index-1]
            if type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.pipeline.Pipeline:
                pipeline = connections[mapping_connections[i_node-1][inlet_index-1]]
                if nodes[inlet_index].inflow_time is not None:
                    t_arrive = nodes[inlet_index].inflow_time + pipeline.length / abs(pipeline.calc_flow_velocity())
                    if time > t_arrive:
                        nodes[i_node].inflow_time = t_arrive
                        time_history = ((time_real - (pipeline.length / abs(pipeline.calc_flow_velocity()))) // delta_t) * delta_t
                        if time_history not in nodes[inlet_index].temp_history.keys():
                            T_in = None
                        else:
                            T_in = nodes[inlet_index].temp_history[time_history if time_history > 0 else 0]
                        inflow_temperature = pipeline.calc_pipe_outlet_temp(inlet_temp=T_in)
                    else:
                        inflow_temperature = nodes[i_node].temperature
                else:
                    inflow_temperature = nodes[i_node].temperature
            elif type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.substation.Substation:
                inflow_temperature = connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp()
                if nodes[inlet_index].inflow_time is not None and nodes[inlet_index].inflow_time > 0:
                    nodes[i_node].inflow_time = nodes[inlet_index].inflow_time
            else:
                inflow_temperature = connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp()

            # Sum up flow rate * temperature
            total_inflow_temperature_times_flow_rate += inflow_rate * inflow_temperature

        nodal_gas_inflow_temperature[i_node] = total_inflow_temperature_times_flow_rate / total_inflow

    return nodal_gas_inflow_temperature


# def calculate_nodal_inflow_states(nodes, connections, connections_energybalancingunit, mapping_connections, flow_matrix, time_step, delta_t, time_step_reset):
#     # real time
#     time_real = (time_step + 1) * delta_t
#     # real time updated in case of temperature step
#     time = (time_step - time_step_reset + 1) * delta_t
#
#     # print(f"time step reset: {time_step_reset}")
#
#     nodal_total_inflow = np.sum(np.where(flow_matrix > 0, flow_matrix, 0), axis=1)
#
#     nodal_gas_inflow_temperature = dict()
#     i_nodes_dynamic = list()
#
#     for i_node, node in nodes.items():  # iterate over all nodes
#         inflow_from_node = np.where(flow_matrix[i_node-1] > 0)[0]  # find the supplying nodes
#         if len(inflow_from_node) == 0:
#             pass
#         else:
#             inflow_from_node += 1
#
#         total_inflow = nodal_total_inflow[i_node-1]
#         total_inflow_temperature_times_flow_rate = 0
#
#         for inlet_index in inflow_from_node:
#             inflow_rate = flow_matrix[i_node-1][inlet_index-1]
#             if type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.pipeline.Pipeline:
#                 pipeline = connections[mapping_connections[i_node-1][inlet_index-1]]
#                 # steady-state:
#                 # inflow_temperature = pipeline.calc_pipe_outlet_temp(inlet_temp=None)
#                 # dynamic:
#                 if nodes[inlet_index].inflow_time is not None:
#                     # t_arrive = nodes[inlet_index].inflow_time + (nodes[inlet_index].temperature - nodes[i_node].temperature) / \
#                     #          (pipeline.calc_flow_velocity() * (nodes[inlet_index].temperature - nodes[i_node].temperature)) * pipeline.length # long version
#                     t_arrive = nodes[inlet_index].inflow_time + pipeline.length / abs(pipeline.calc_flow_velocity())
#                     if time > t_arrive:
#                         nodes[i_node].inflow_time = t_arrive
#                         time_history = ((time_real - (pipeline.length / abs(pipeline.calc_flow_velocity()))) // delta_t) * delta_t
#                         if time_history not in nodes[inlet_index].temp_history.keys():
#                             T_in = None
#                         else:
#                             T_in = nodes[inlet_index].temp_history[time_history if time_history > 0 else 0]
#                         inflow_temperature = pipeline.calc_pipe_outlet_temp(inlet_temp=T_in)
#                     else:
#                         inflow_temperature = nodes[i_node].temperature
#                 else:
#                     inflow_temperature = nodes[i_node].temperature
#             elif type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.substation.Substation:
#                 inflow_temperature = connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp()
#                 if nodes[inlet_index].inflow_time is not None and nodes[inlet_index].inflow_time > 0:
#                     nodes[i_node].inflow_time = nodes[inlet_index].inflow_time
#             else:
#                 inflow_temperature = connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp()
#
#             # Sum up flow rate * temperature
#             total_inflow_temperature_times_flow_rate += inflow_rate * inflow_temperature
#
#         nodal_gas_inflow_temperature[i_node] = total_inflow_temperature_times_flow_rate / total_inflow
#
#     return nodal_gas_inflow_temperature



# def calc_nodal_demand_mass_flow(i_node, nodal_heat_demand, heat_capacity, delta_T_consumer):
#     #demand_mass_flow = []
#     #for i_node, node in nodes.items():  # iterate over all nodes
#     demand_mass_flow = nodal_heat_demand / (heat_capacity * delta_T_consumer)
#     #demand_mass_flow.append(nodal_heat_demand / (heat_capacity * delta_T_consumer))
#     return demand_mass_flow
