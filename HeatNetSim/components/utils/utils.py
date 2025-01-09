#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2025.
#     Developed by Sina Dibos
#     Last change on 09.01.25, 14:52
#     Last change by Sina
#    *****************************************************************************
import math
from pyparsing import col
from collections import OrderedDict
from scipy import sparse
import numpy as np
import copy

import HeatNetSim.components.energyBalancingUnit

from ..pipeline import Pipeline
from ..substation import Substation
from ..energyBalancingUnit import EnergyBalancingUnit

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


def calculate_nodal_inflow_states_old(nodes, connections, connections_energybalancingunit, mapping_connections, flow_matrix,
                                  time_step, delta_t, time_step_reset, reference_node):
    # real time
    time_real = (time_step + 1) * delta_t
    # real time updated in case of temperature step
    time = (time_step - time_step_reset + 1) * delta_t

    nodal_total_inflow = np.sum(np.where(flow_matrix > 0, flow_matrix, 0), axis=1)

    nodal_gas_inflow_temperature = dict()
    i_nodes_dynamic = list()

    # for i_node, node in nodes.items():  # iterate over all nodes
    i_node = reference_node + 1

    for i in range(len(nodes)):
        inflow_from_node = np.where(flow_matrix[i_node-1] > 0)[0]  # find the supplying nodes
        if len(inflow_from_node) == 0:
            pass
        else:
            inflow_from_node += 1

        total_inflow = nodal_total_inflow[i_node-1]
        total_inflow_temperature_times_flow_rate = 0

        for inlet_index in inflow_from_node:
            inflow_rate = flow_matrix[i_node-1][inlet_index-1]
            list_position = len(nodes[inlet_index].inflow_time) - nodes[inlet_index].inflow_time.count(None) - 1
            if (type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.pipeline.
                    Pipeline):
                pipeline = connections[mapping_connections[i_node-1][inlet_index-1]]
                if nodes[inlet_index].inflow_time[list_position] is not None:
                    t_arrive = (nodes[inlet_index].inflow_time[list_position]
                                + pipeline.length / abs(pipeline.calc_flow_velocity()))
                    if time_real > t_arrive:
                        nodes[i_node].inflow_time[list_position] = t_arrive
                        time_history = ((time_real -
                                         (pipeline.length / abs(pipeline.calc_flow_velocity()))) // delta_t) * delta_t
                        if time_history not in nodes[inlet_index].temp_history.keys():
                            T_in = None
                        else:
                            T_in = nodes[inlet_index].temp_history[time_history if time_history > 0 else 0]
                        inflow_temperature = pipeline.calc_pipe_outlet_temp(inlet_temp=T_in)
                    else:
                        inflow_temperature = nodes[i_node].temperature
                else:
                    inflow_temperature = nodes[i_node].temperature
            elif (type(connections[mapping_connections[i_node-1][inlet_index-1]]) is HeatNetSim.components.substation.
                    Substation):
                inflow_temperature = (
                    connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp())
                if (nodes[inlet_index].inflow_time[list_position] is not None
                        and nodes[inlet_index].inflow_time[list_position] > 0):
                    nodes[i_node].inflow_time[list_position] = nodes[inlet_index].inflow_time[list_position]
            else:
                inflow_temperature = connections[mapping_connections[i_node - 1][inlet_index - 1]].calc_pipe_outlet_temp()

            # Sum up flow rate * temperature
            total_inflow_temperature_times_flow_rate += inflow_rate * inflow_temperature

        nodal_gas_inflow_temperature[i_node] = total_inflow_temperature_times_flow_rate / total_inflow

        if i_node < len(nodes):
            i_node += 1
        elif i_node == len(nodes):
            i_node = 1

    return nodal_gas_inflow_temperature

########################################################################################################################

def temperature_tracking(connection, time_step, delta_t, method="simple_mixing"):
    """
    Function to track gas composition and corresponding batch head locations inside a pipeline
    :param connection:
    :param time_step: Time series resolution [s]
    :param method: Method to track gas composition
    :return:
    """
    temperature_history = connection.temperature_history
    batch_location_history = connection.batch_location_history
    if type(connection) == Pipeline:
        length = connection.length
        velocity = connection.calc_flow_velocity()
    outflow_temperature = connection.outflow_temperature

    flow_rate = connection.flow_rate

    # Record inflow gas mixture composition
    if flow_rate is None:
        velocity = 0
    if flow_rate >= 0:
        inflow_temperature = connection.inlet.temperature
        outflow_temperature_prev = connection.outlet.temperature
    else:
        inflow_temperature = connection.outlet.temperature
        outflow_temperature_prev = connection.inlet.temperature

    if type(connection) == Pipeline:
        outflow_temperature_theo = connection.calc_pipe_outlet_temp(inlet_temp=inflow_temperature)
    else:
        outflow_temperature_theo = connection.calc_pipe_outlet_temp()

    if method == "batch_tracking":
        # Batch-tracking (only for pipeline)
        if type(connection) == Pipeline:
            batch_location_history += delta_t * velocity  # Update batch head compositions and locations
            batch_location_history = np.append(batch_location_history, 0)
            temperature_history = np.append(temperature_history, outflow_temperature_prev)

            outflow_temperature = temperature_history[0]

            # Update outflow temperature
            while abs(batch_location_history[0]) >= length:  # if the head of a batch reached the end of the pipeline
                temperature_history[0] = outflow_temperature_theo
                outflow_temperature = temperature_history[0]
                temperature_history, batch_location_history = temperature_history[1:], batch_location_history[1:]

            # update connection temperature and batch location history
            connection.temperature_history = temperature_history
            connection.batch_location_history = batch_location_history
        else:
            outflow_temperature = connection.calc_pipe_outlet_temp()
    elif method == "simple_mixing":
        outflow_temperature = outflow_temperature_theo
    else:
        print(f"Method {method} not implemented yet!")

    connection.outflow_temperature = outflow_temperature  # Update outflow temperature
    if flow_rate >= 0:
        connection.outlet.temperature = outflow_temperature
    else:
        connection.inlet.temperature = outflow_temperature

    return connection

def create_branch_flow_matrix(nodes, connections, use_cuda=False):
    n_nodes = len(nodes)
    n_edges = len(connections)

    _branch_flow_matrix = np.zeros((n_edges, n_nodes))
    for _i, _connection in connections.items():
        _branch_flow_matrix[_i][_connection.inlet_index-1] = - _connection.flow_rate
        _branch_flow_matrix[_i][_connection.outlet_index-1] = _connection.flow_rate
    return _branch_flow_matrix

def create_nodal_temperature_matrix(nodes, connections, use_cuda=False):
    _branch_flow_matrix = create_branch_flow_matrix(nodes, connections)

    _nodal_inflow_matrix = np.where(_branch_flow_matrix > 0, _branch_flow_matrix, 0)

    _branch_outflow_temperature = np.array([c.outflow_temperature for c in connections.values()])
    _nodal_inflow_temperature = np.dot(_nodal_inflow_matrix.T, _branch_outflow_temperature)

    _nodal_inflow_vector = np.sum(np.where(_branch_flow_matrix > 0, _branch_flow_matrix, 0), axis=0)

    with np.errstate(divide='ignore', invalid='ignore'):
        _nodal_temperature_vector = _nodal_inflow_temperature.T / _nodal_inflow_vector
    # _nodal_composition_matrix = _nodal_inflow_composition.T / _nodal_inflow_vector

    return _nodal_temperature_vector

def update_temporary_nodal_temperature(nodes, nodal_temperature_vector):
    """

    :param nodes:
    :param nodal_composition_matrix:
    :return:
    """
    for _i in range(len(nodal_temperature_vector)):  # iterate over nodes
        if np.any(np.isnan(nodal_temperature_vector[_i])):  # No inflow
            pass
        else:
            nodes[_i + 1].temperature = nodal_temperature_vector[_i]
    return nodes

# @njit(boolean(float64[:, :], float64[:, :], float64, float64))
def allclose_with_nan(a, b, rtol=1e-03, atol=1e-04):
    # Check if arrays are close, considering NaNs
    nan_equal = np.isnan(a) & np.isnan(b)
    close_equal = np.isclose(a, b, rtol=rtol, atol=atol, equal_nan=False)
    return np.all(nan_equal | close_equal)

def calculate_nodal_inflow_states(nodes, connections, mapping_connections, tracking_method="simple_mixing",
                                  use_cuda=False, time_step=0, delta_t=900):
    _prev_nodal_temperature_vector = np.zeros(len(nodes))

    for connection in connections.values():
        connection = temperature_tracking(connection, time_step=time_step, delta_t=delta_t,
                                              method=tracking_method)

    _nodal_temperature_vector = create_nodal_temperature_matrix(nodes, connections)
    nodes = update_temporary_nodal_temperature(nodes, _nodal_temperature_vector)
    if allclose_with_nan(_nodal_temperature_vector, _prev_nodal_temperature_vector):
        pass
    else:
        _prev_nodal_temperature_vector = _nodal_temperature_vector

    return _nodal_temperature_vector


