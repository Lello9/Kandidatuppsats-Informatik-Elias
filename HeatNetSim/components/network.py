#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 17.07.24, 10:37
#     Last change by Sina
#    *****************************************************************************
import random
import sys
from .utils.utils import *
from .pipeline import *
import time
import numpy as np

np.set_printoptions(threshold=sys.maxsize)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

INITIAL_TEMPERATURE = 90 + 273.15
INITIAL_TEMPERATURE_WARM = 90 + 273.15
INITIAL_TEMPERATURE_COLD = 80 + 273.15

class Network:
    """
    Network class
    """

    def __init__(self, nodes: dict, pipelines=None, substations=None, wasteHeatSources=None, energyBalancingUnits=None):
        """

        :param nodes:
        :param pipelines:
        :param substations:
        :param wasteHeatSources:
        :param energyBalancingUnits:
        """
        self.nodes = nodes
        self.pipelines = pipelines
        self.substations = substations
        self.wasteHeatSources = wasteHeatSources
        self.energyBalancingUnits = energyBalancingUnits
        (self.connections, self.connections_pipelines, self.connections_substations, self.connections_wasteHeatSources,
         self.connections_energybalancingunit) = self.all_edge_components()
        self.reference_nodes = self.find_reference_nodes()
        self.non_junction_nodes = self.find_non_junction_nodes()
        self.junction_nodes = self.find_junction_nodes()

        self.delta_t = None
        self.time_step = None
        self.time_step_reset = 0
        self.ebu_warm_prev = nodes[int(energyBalancingUnits[1].outlet_index)].temperature
        self.ebu_cold_prev = nodes[int(energyBalancingUnits[1].inlet_index)].temperature

        self.location_TES = None
        self.use_TES = False

        self.count_time_steps = list()

        self.test_run = False

    def update_ambient_temp(self, ambient_temp):
        self.ambient_temp = ambient_temp
        for i in range(len(self.substations)):
            self.substations[i + 1].ambient_temp = ambient_temp
            self.substations[i + 1].heatPump.ambient_temp = ambient_temp
            self.substations[i + 1].compressionChiller.ambient_temp = ambient_temp
        for i in range(len(self.energyBalancingUnits)):
            self.energyBalancingUnits[i + 1].ambient_temp = ambient_temp
            self.energyBalancingUnits[i + 1].heatPump.ambient_temp = ambient_temp
            self.energyBalancingUnits[i + 1].compressionChiller.ambient_temp = ambient_temp
        if self.wasteHeatSources is not None:
            for i in range(len(self.wasteHeatSources)):
                self.wasteHeatSources[i + 1].ambient_temp = ambient_temp
                self.wasteHeatSources[i + 1].compressionChiller.ambient_temp = ambient_temp

    def all_edge_components(self):
        connections = dict()
        connections_energyBalancingUnit = dict()
        connections_pipelines = dict()
        connections_substations = dict()
        connections_wasteHeatSources = dict()
        all_edge_classes = [self.energyBalancingUnits, self.pipelines, self.substations, self.wasteHeatSources]

        i_connection = 0
        for edge_class in all_edge_classes:
            if edge_class is not None:
                for edge in edge_class.values():
                    connections[i_connection] = edge
                    if type(edge) is HeatNetSim.components.energyBalancingUnit.EnergyBalancingUnit:
                        connections_energyBalancingUnit[i_connection] = edge
                    elif type(edge) is HeatNetSim.components.pipeline.Pipeline:
                        connections_pipelines[i_connection] = edge
                    elif type(edge) is HeatNetSim.components.substation.Substation:
                        connections_substations[i_connection] = edge
                    elif type(edge) is HeatNetSim.components.wasteHeatSource.WasteHeatSource:
                        connections_wasteHeatSources[i_connection] = edge
                    i_connection += 1

        if self.wasteHeatSources is None:
            connections_wasteHeatSources = dict()

        print(f"number connections: {len(connections)}")
        print(f"number pipelines: {len(connections_pipelines)}")
        print(f"number substations: {len(connections_substations)}")
        print(f"number waste heat sources: {len(connections_wasteHeatSources)}")
        print(f"number energy balancing units: {len(connections_energyBalancingUnit)}")

        return (connections, connections_pipelines, connections_substations, connections_wasteHeatSources,
                connections_energyBalancingUnit)

    def mapping_of_connections(self):
        n_nodes = len(self.nodes.values())
        mapping = np.zeros((n_nodes, n_nodes))
        mapping_pipelines = np.zeros((n_nodes, n_nodes))
        mapping_substation = np.zeros((n_nodes, n_nodes))
        mapping_wasteHeatSources = np.zeros((n_nodes, n_nodes))

        for i_connection, connection in self.connections_pipelines.items():
            i = connection.inlet_index - 1
            j = connection.outlet_index - 1
            mapping_pipelines[i][j] = mapping_pipelines[j][i] = i_connection

        for i_connection, connection in self.connections_substations.items():
            i = connection.inlet_index - 1
            j = connection.outlet_index - 1
            mapping_substation[i][j] = mapping_substation[j][i] = i_connection

        if self.wasteHeatSources is not None:
            for i_connection, connection in self.connections_wasteHeatSources.items():
                i = connection.inlet_index - 1
                j = connection.outlet_index - 1
                mapping_wasteHeatSources[i][j] = mapping_wasteHeatSources[j][i] = i_connection

        mapping = mapping_pipelines + mapping_substation + mapping_wasteHeatSources

        return mapping

    def find_reference_nodes(self) -> list:
        """
        Find reference nodes, where pressure are pre-set
        :return: List of Node class of pressure-referenced nodes
        """
        pressure_ref_nodes = list()

        for node in self.nodes.values():
            if node.pressure is not None:
                pressure_ref_nodes.append(node.index)

        return pressure_ref_nodes

    def create_connection_matrix(self, sparse_matrix=False):
        n_nodes = len(self.nodes.values())
        pipelines = self.pipelines
        substations = self.substations
        energyBalancingUnits = self.energyBalancingUnits
        wasteHeatSources = self.wasteHeatSources
        if sparse_matrix:
            row_ind = list()
            col_ind = list()
            data = list()

        # Build a matrix to show the connection between nodes
        connection = np.zeros((n_nodes, n_nodes))
        for pipe in pipelines.values():
            i = pipe.inlet_index - 1
            j = pipe.outlet_index - 1
            if sparse_matrix:
                row_ind.append(i)
                col_ind.append(j)
                data.append(1)
            else:
                connection[i][j] = 1
                connection[j][i] = 1

        for substation in substations.values():
            i = substation.inlet_index - 1
            j = substation.outlet_index - 1
            if sparse_matrix:
                row_ind.append(i)
                col_ind.append(j)
                data.append(1)
            else:
                connection[i][j] = 2
                connection[j][i] = 2

        for energyBalancingUnit in energyBalancingUnits.values():
            i = energyBalancingUnit.inlet_index - 1
            j = energyBalancingUnit.outlet_index - 1
            if sparse_matrix:
                row_ind.append(i)
                col_ind.append(j)
                data.append(1)
            else:
                connection[i][j] = 3
                connection[j][i] = 3

        if wasteHeatSources is not None:
            for wasteHeatSource in wasteHeatSources.values():
                i = wasteHeatSource.inlet_index - 1
                j = wasteHeatSource.outlet_index - 1
                if sparse_matrix:
                    row_ind.append(i)
                    col_ind.append(j)
                    data.append(1)
                else:
                    connection[i][j] = 4
                    connection[j][i] = 4

        return connection

    def ebu_temperature_step(self):
        if self.time_step > 0:
            if self.ebu_warm != self.ebu_warm_prev and self.ebu_cold != self.ebu_cold_prev:
                ebu_temperature_step = True
            else:
                ebu_temperature_step = False
        else:
            ebu_temperature_step = True
        return ebu_temperature_step

    def pressure_initialization(self):
        nodes = self.nodes
        pressure_init = [node.pressure for node in nodes.values()]
        for i in range(len(pressure_init)):
            if pressure_init[i] is not None:
                pressure_init[i] = np.float64(pressure_init[i])
        for i in range(len(pressure_init)):
            if pressure_init[i] == None:
                if abs(self.nodes[self.energyBalancingUnits[1].inlet_index].pressure -
                       self.nodes[self.energyBalancingUnits[1].outlet_index].pressure) < 1000:
                    pressure_init[i] = random.uniform(self.nodes[self.energyBalancingUnits[1].inlet_index].pressure,
                                                      self.nodes[self.energyBalancingUnits[1].outlet_index].pressure +
                                                      100000)
                else:
                    pressure_init[i] = random.uniform(self.nodes[self.energyBalancingUnits[1].inlet_index].pressure,
                                                      self.nodes[self.energyBalancingUnits[1].outlet_index].pressure)

        return pressure_init

    def newton_raphson_initialization(self):
        """
        Initialization for NR-solver, where the nodal pressures are initialized as 0.98 of inlet pressure and nodal
        temperatures are the same as pipe surrounding temperatures
        :return: Network initial conditions for NR-solver
        """

        nodes = self.nodes
        pipelines = self.pipelines
        substations = self.substations
        energyBalancingUnits = self.energyBalancingUnits
        connection_matrix = self.create_connection_matrix()

        n_nodes = len(nodes)
        n_substations = len(substations)

        # flow initialization
        mass_flow_total = 0
        for i in range(n_substations):
            mass_flow_total += substations[i + 1].calc_flow_rate()
        if self.wasteHeatSources is not None:
            for i in range(len(self.wasteHeatSources)):
                mass_flow_total += self.wasteHeatSources[i + 1].calc_flow_rate()

        nodes[int(energyBalancingUnits[1].inlet_index)].flow = mass_flow_total  # cold side
        nodes[int(energyBalancingUnits[1].outlet_index)].flow = - mass_flow_total  # warm side

        nodal_flow_init = [x.flow if x.flow is not None else 0 for x in nodes.values()]

        for connection in self.substations.values():
            nodal_flow_init[connection.inlet_index - 1] = connection.flow_rate
            nodal_flow_init[connection.outlet_index - 1] = - connection.flow_rate

        if self.wasteHeatSources is not None:
            for connection in self.wasteHeatSources.values():
                nodal_flow_init[connection.inlet_index - 1] = connection.flow_rate
                nodal_flow_init[connection.outlet_index - 1] = - connection.flow_rate

        # inflow time initialization
        if self.ebu_temperature_step() == True:
            self.time_step_reset = self.time_step
            for i in range(len(self.nodes)):
                self.nodes[i + 1].inflow_time = None
                if nodal_flow_init[self.energyBalancingUnits[1].inlet_index - 1] > 0:  # heating mode
                    self.nodes[self.energyBalancingUnits[1].outlet_index].inflow_time = 0
                    self.nodes[(np.where(connection_matrix[self.energyBalancingUnits[1].outlet_index - 1] == 1)[0] + 1)
                    .item()].inflow_time = 0
                elif nodal_flow_init[self.energyBalancingUnits[1].outlet_index - 1] > 0:  # cooling mode
                    self.nodes[self.energyBalancingUnits[1].inlet_index].inflow_time = 0
                    self.nodes[(np.where(connection_matrix[self.energyBalancingUnits[1].inlet_index - 1] == 1)[0] + 1).
                    item()].inflow_time = 0

        for i in range(len(self.substations)):
            if nodal_flow_init[self.energyBalancingUnits[1].inlet_index - 1] > 0:  # heating mode
                self.nodes[self.substations[i + 1].outlet_index].inflow_time = 0
                (self.nodes[(np.where(connection_matrix[self.substations[i + 1].outlet_index - 1] == 1)[0] + 1).item()].
                 inflow_time) = 0
            elif nodal_flow_init[self.energyBalancingUnits[1].outlet_index - 1] > 0:  # cooling mode
                self.nodes[self.substations[i + 1].inlet_index].inflow_time = 0
                (self.nodes[(np.where(connection_matrix[self.substations[i + 1].inlet_index - 1] == 1)[0] + 1).item()].
                 inflow_time) = 0

        # pressure initialization
        pressure_init = [x.pressure for x in nodes.values()]
        if None in pressure_init:
            pressure_init = self.pressure_initialization()

        # temperature initialization
        temperature_init = [x.temperature if x.temperature is not None
                            else None for x in self.nodes.values()]

        for i in range(len(self.nodes)):
            if self.nodes[i + 1].temperature is None:
                if self.nodes[i + 1].node_mode == 'warm':
                    temperature_init[i] = INITIAL_TEMPERATURE_WARM
                elif self.nodes[i + 1].node_mode == 'cold':
                    temperature_init[i] = INITIAL_TEMPERATURE_COLD

        if nodal_flow_init[self.energyBalancingUnits[1].inlet_index - 1] > 0: # heating mode
            self.reference_node_ebu = self.energyBalancingUnits[1].outlet_index
            temperature_init[self.reference_node_ebu - 1] = self.ebu_warm
            if self.time_step == 0:
                temperature_init[self.energyBalancingUnits[1].inlet_index - 1] = self.ebu_cold
        elif nodal_flow_init[self.energyBalancingUnits[1].outlet_index - 1] > 0:  # cooling mode
            self.reference_node_ebu = self.energyBalancingUnits[1].inlet_index
            temperature_init[self.reference_node_ebu - 1] = self.ebu_cold
            if self.time_step == 0:
                temperature_init[self.energyBalancingUnits[1].outlet_index - 1] = self.ebu_warm

        return nodal_flow_init, pressure_init, temperature_init

    def jacobian_matrix(self):
        pipelines = self.pipelines
        connections_pipelines = self.connections_pipelines
        connections = self.connections
        nodes = self.nodes

        non_junction_nodes = [x-1 for x in self.non_junction_nodes]
        n_nodes = len(nodes)

        jacobian_mat = np.zeros((n_nodes, n_nodes), dtype=float)
        flow_mat_pipelines = np.zeros((n_nodes, n_nodes), dtype=float)
        flow_mat = np.zeros((n_nodes, n_nodes), dtype=float)

        for connection in pipelines.values():
            i = connection.inlet_index - 1
            j = connection.outlet_index - 1

            flow_mat_pipelines[i][j] -= connection.calc_flow_rate()
            flow_mat_pipelines[j][i] += connection.calc_flow_rate()

            if i not in non_junction_nodes and j not in non_junction_nodes:
                jacobian_mat[i][j] += connection.calc_derivative()
                jacobian_mat[j][i] += connection.calc_derivative()
            if i not in non_junction_nodes:
                jacobian_mat[i][i] += - connection.calc_derivative()
            if j not in non_junction_nodes:
                jacobian_mat[j][j] += - connection.calc_derivative()

        jacobian_mat = delete_matrix_rows_and_columns(jacobian_mat, non_junction_nodes)

        for connection in connections.values():
            i = connection.inlet_index - 1
            j = connection.outlet_index - 1

            flow_mat[i][j] += - connection.calc_flow_rate()
            flow_mat[j][i] += connection.calc_flow_rate()

        return jacobian_mat, flow_mat_pipelines, flow_mat

    def find_non_junction_nodes(self):
        non_junction_nodes = list()

        for node in self.nodes.values():
            if node.node_type == 'reference':
                non_junction_nodes.append(node.index)

        return sorted(non_junction_nodes)

    def find_junction_nodes(self):
        return [node.index for node in self.nodes.values() if node.index not in self.non_junction_nodes]

    def calc_demand(self):
        # write positive and negative flow values for plotting results
        heating_flow = 0
        cooling_flow = 0
        ebu_thermal_consumption = 0  # refers to EBU
        p_el_HP = 0
        p_el_chiller = 0
        p_el_pump = 0

        ebu_elec_consumption_HP = 0
        ebu_elec_consumption_chiller = 0

        for i in range(len(self.substations)):
            if self.substations[i + 1].flow_rate_heat is not None:
                heating_flow += self.substations[i + 1].flow_rate_heat
            if self.substations[i + 1].flow_rate_cooling is not None:
                cooling_flow += self.substations[i + 1].flow_rate_cooling
            if self.substations[i + 1].heatPump.set_heat_pump_on() == True:
                p_el_HP += self.substations[i + 1].heatPump.calc_power_consumption()
            if self.substations[i + 1].compressionChiller.set_chiller_on() == True:
                p_el_chiller += self.substations[i + 1].compressionChiller.calc_power_consumption()

        if self.wasteHeatSources is not None:
            for i in range(len(self.wasteHeatSources)):
                if self.wasteHeatSources[i + 1].flow_rate_heat is not None:
                    heating_flow += self.wasteHeatSources[i + 1].flow_rate_heat
                if self.wasteHeatSources[i + 1].flow_rate_cooling is not None:
                    cooling_flow += self.wasteHeatSources[i + 1].flow_rate_cooling
                if self.wasteHeatSources[i + 1].compressionChiller.chiller_on == True:
                    p_el_chiller += self.wasteHeatSources[i + 1].compressionChiller.calc_power_consumption()

        if self.energyBalancingUnits[1].calc_thermal_supply() is not None:
            ebu_thermal_consumption += self.energyBalancingUnits[1].calc_thermal_supply()
            ebu_elec_consumption_HP, ebu_elec_consumption_chiller = self.energyBalancingUnits[1].calc_power()

        for i in range(len(self.substations)):
            p_el_pump += self.substations[i + 1].pump.power_consumption()
        if self.wasteHeatSources is not None:
            p_el_pump += self.wasteHeatSources[1].pump.power_consumption()

        self.count_time_steps.append(self.time_step)
        return (heating_flow, cooling_flow, p_el_HP, p_el_chiller, ebu_thermal_consumption, ebu_elec_consumption_HP,
                ebu_elec_consumption_chiller, p_el_pump)

    def simulation(self, max_iter=100, tol=0.001, underrelaxation_factor=2.): # tol=0.001
        logging.debug([x.flow for x in self.nodes.values()])

        time_step = self.time_step
        n_nodes = len(self.nodes.keys())
        n_non_junction_nodes = len(self.non_junction_nodes)
        connection_matrix = self.create_connection_matrix()

        init_f, init_p, init_t = self.newton_raphson_initialization()

        n_iter = 0

        f_target = np.array(init_f)
        p = np.array(init_p)
        t = np.array(init_t)
        logging.info(f'Time step {time_step} of {self.time_steps}')
        # logging.info(f'Initial pressure: {p}')
        # logging.info(f'Initial flow: {f_target}')
        # logging.info(f'Initial temperature: {t}')

        for i in range(len(init_f)):
            self.nodes[i + 1].pressure = init_p[i]
            self.nodes[i + 1].flow = init_f[i]
            self.nodes[i + 1].temperature = init_t[i]

        if self.pipelines is not None:
            for index, pipe in self.pipelines.items():
                pipe.inlet = self.nodes[pipe.inlet_index]
                pipe.outlet = self.nodes[pipe.outlet_index]

        if self.substations is not None:
            for index, substation in self.substations.items():
                substation.inlet = self.nodes[substation.inlet_index]
                substation.outlet = self.nodes[substation.outlet_index]

        delta_flow = 0
        record = list()

        err = tol + 1 # ensure that the first loop will be executed

        start_simulation = time.time()

        while err > tol:
            # print(f"n_iter: {n_iter}")
            j_mat, f_mat_pipelines, f_mat = self.jacobian_matrix()
            mapping_connections = self.mapping_of_connections()

            #################################################
            # set previous temperature value of ebu to check if temperature step in energy balancing unit occurs
            self.ebu_warm_prev = self.nodes[int(self.energyBalancingUnits[1].outlet_index)].temperature
            self.ebu_cold_prev = self.nodes[int(self.energyBalancingUnits[1].inlet_index)].temperature

            nodal_flow = np.dot(f_mat_pipelines, np.ones(n_nodes))

            for i in self.nodes:
                self.nodes[i].nodal_flow = nodal_flow[i - 1]

            delta_flow = f_target - nodal_flow

            delta_flow = [delta_flow[i] for i in range(len(delta_flow)) if i + 1 not in self.non_junction_nodes]
            delta_p = np.linalg.solve(j_mat, delta_flow) # np.linalg.solve() uses LU decomposition as default
            delta_p /= underrelaxation_factor
            logging.debug(delta_p)

            for i in self.non_junction_nodes:
                delta_p = np.insert(delta_p, i - 1, 0)
            p += delta_p  # update nodal pressure list

            for i in self.nodes.keys():
                if i not in self.reference_nodes:
                    self.nodes[i].pressure = p[i - 1]  # update nodal pressure

            for i_connection, connection in self.connections_pipelines.items():
                connection.inlet = self.nodes[connection.inlet_index]
                connection.outlet = self.nodes[connection.outlet_index]

            record.append(delta_p)

            n_iter += 1

            # delta_flow = np.array([delta_flow[i] for i in range(len(delta_flow)) if i + 1 not in self.non_junction_nodes])
            target_flow = np.array([f_target[i] for i in range(len(f_target)) if i + 1 not in self.non_junction_nodes])
            # err = max([abs(x) for x in (delta_flow/target_flow)])

            x = list()
            for i in range(len(target_flow)):
                if target_flow[i] > 0.1:
                    x.append(abs(delta_flow[i] / target_flow[i]))

            err = max(x)

            logging.debug(delta_p)

            if n_iter >= max_iter:
                logger.info(f'Simulation not converged in {max_iter} iteration(s)!')
                raise RuntimeError()

        logger.info(f'Simulation converges in {n_iter} iterations.')
        # logger.info(p)

        if self.test_run == False:
            for j in range(50):
                # print(f"temp his before: {self.nodes[190].temp_history}")

                nodal_gas_inflow_temperature = (calculate_nodal_inflow_states(self.nodes, self.connections,
                                                self.connections_energybalancingunit, mapping_connections, f_mat,
                                                time_step, self.delta_t, self.time_step_reset))

                self.ebu_warm_prev = self.nodes[int(self.energyBalancingUnits[1].outlet_index)].temperature
                self.ebu_cold_prev = self.nodes[int(self.energyBalancingUnits[1].inlet_index)].temperature

                # assign temperature values to nodes
                for i in range(1, int(n_nodes) + 1):
                    if i != self.reference_node_ebu:
                        if (nodal_gas_inflow_temperature[i] is not None
                                and not np.isnan(nodal_gas_inflow_temperature[i])):
                            self.nodes[i].temperature = nodal_gas_inflow_temperature[i]
                    self.nodes[i].temp_history[self.time_step * self.delta_t] = nodal_gas_inflow_temperature[i]

            # for i in range(1, int(n_nodes) + 1):
            #     self.nodes[i].temp_history[self.time_step * self.delta_t] = nodal_gas_inflow_temperature[i]

            print(f"temp his after: {self.nodes[79].temp_history[self.time_step * self.delta_t] - 273.15}")

        # 1:
        # np.float64(0.0): np.float64(362.02693780233824),
        # np.float64(900.0): np.float64(362.85531825680886),
        # np.float64(1800.0): np.float64(362.3448036787652),
        # np.float64(2700.0): np.float64(363.03777708281757),
        # np.float64(3600.0): np.float64(362.2795428429562)

        # 10:
        # np.float64(0.0): np.float64(362.2901927297211),
        # np.float64(900.0): np.float64(361.7640549921938),
        # np.float64(1800.0): np.float64(361.610660140223),
        # np.float64(2700.0): np.float64(361.6020004045829),
        # np.float64(3600.0): np.float64(361.50037499737084)

        (self.heating_flow, self.cooling_flow, self.p_el_HP, self.p_el_chiller, self.ebu_thermal_consumption,
         self.ebu_elec_consumption_HP, self.ebu_elec_consumption_chiller, self.p_el_pump) = self.calc_demand()

        finish_simulation = time.time()

        for i in self.nodes:
            self.nodes[i].flow = nodal_flow[i - 1]

        for i in self.energyBalancingUnits:
            self.energyBalancingUnits[i].flow = self.energyBalancingUnits[i].calc_flow_rate()

        # output connection
        for i_connection, connection in self.connections_pipelines.items():
            logger.debug(f'Pipeline index: {i_connection}')
            logger.debug(f'Pipeline flow rate: {connection.flow_rate}')

        for connection in self.connections_pipelines.values():
            connection.flow_rate = connection.calc_flow_rate()
        return self


