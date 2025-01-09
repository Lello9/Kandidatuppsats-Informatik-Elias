#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2025.
#     Developed by Sina Dibos
#     Last change on 09.01.25, 14:28
#     Last change by Sina
#    *****************************************************************************

from .node import *
from .utils.gas_mixture.gas_mixture import *

class Pipeline:
    """
    Class for pipelines
    """

    def __init__(self, pipeline_index, inlet: Node, outlet: Node, diameter, length, roughness, pipe_mode,
                 thickness_insulation, heat_conductivity, thickness_wall=0.005, spec_heat_pipe_material=500,
                 density_pipe_material=8000, T_wall=293.15, ambient_temp=283.15, ambient_pressure=101325,
                 delta_T_consumer=10, specific_heat_capacity=4184, viscosity=0.001, density=995):
        """

        :param inlet: pipe inlet node
        :param outlet: pipe outlet node
        :param diameter: Pipe diameter [m]
        :param length: Pipe length [m]
        :param ambient_temp: Pipe surrounding temperature [K]
        :param ambient_pressure: Pipe surrounding pressure [Pa]
        """

        self.index = pipeline_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.diameter = diameter
        self.length = length
        self.roughness = roughness
        self.thickness_wall = thickness_wall
        self.spec_heat_pipe_material = spec_heat_pipe_material
        self.density_pipe_material = density_pipe_material
        self.T_wall = T_wall
        self.area_of_pipe = self.calc_area_of_pipe()

        self.ambient_temp = ambient_temp
        self.ambient_pressure = ambient_pressure

        self.delta_T_consumer = delta_T_consumer
        self.heat_conductivity = heat_conductivity
        self.thickness_insulation = thickness_insulation
        self.specific_heat_capacity = specific_heat_capacity

        self.viscosity = viscosity
        self.density = density
        self.pipe_mode = pipe_mode

        self.flow_rate = None
        self.heat_loss = None

        self.delta_t = None

        self.pressure_drop = 1

        # temperature tracking
        self.temperature_history = np.array([])
        self.batch_location_history = np.array([])
        self.outflow_temperature = None

    def calc_derivative(self):
        density = self.density  # value of dymola standard density
        diameter = self.diameter
        viscosity = self.viscosity
        roughness = self.roughness
        A = math.pi * diameter ** 2 / 4
        length = self.length

        p1 = self.inlet.pressure
        p2 = self.outlet.pressure

        c1 = A / diameter * viscosity
        c2 = diameter ** 3 * density / (length * viscosity ** 2)
        c3 = roughness / diameter

        dm_dp = 1.09008 * c1 / ((p1 - p2) * (1.77484 / np.sqrt(c2 * abs(p1 - p2)) + 0.27 * c3)) - \
                np.sqrt(2) * c1 * c2 * math.log((1.77484 / np.sqrt(c2 * abs(p1 - p2)) + 0.27 * c3), 10) / \
                (math.log(10, 10) * np.sqrt(c2 * abs(p1 - p2)))

        return dm_dp

    def calc_area_of_pipe(self):

        return math.pi * (self.diameter / 2)**2

    def calc_flow_velocity(self):
        """
        Calculate flow velocity in m/s
        :return:
        """
        flow_rate = self.flow_rate
        if flow_rate is not None:
            cross_section = self.calc_area_of_pipe()
            velocity = flow_rate / (self.density * cross_section)
            self.velocity = velocity
            return velocity
        else:
            return None

    def calculate_reynolds_number(self):
        """
        Calculate the Reynolds number
        :return: Reynolds number
        """
        if self.flow_rate is not None:
            flow_velocity = self.calc_flow_velocity()
            return reynold_number(diameter=self.diameter, velocity=flow_velocity,
                                  rho=self.density, viscosity=self.viscosity)
        else:
            # if the flow rate cannot be calculated yet, set the Reynolds number to be 1e7
            return 1e7

    def determine_flow_direction(self):
        """
        Determine the flow direction inside a pipeline
        :return: -1 or 1, respectively from inlet to outlet or contrariwise
        """
        p1 = self.inlet.pressure
        p2 = self.outlet.pressure

        if p1 - p2 > 0:
            return 1
        elif p1 - p2 < 0:
            return -1
        else:
            print(f"index: {self.index}")
            print(f"p1: {p1}")
            print(f"p2: {p2}")
            raise ValueError('Got condition case 0.')


    def calc_flow_rate(self):
        p1 = self.inlet.pressure
        p2 = self.outlet.pressure
        diameter = self.diameter
        length = self.length
        density = self.density
        viscosity = self.viscosity
        roughness = self.roughness
        Area_pipe = self.calc_area_of_pipe()

        if np.isnan(p1) or np.isnan(p2):
            print(f"pipeline index {self.index} has pressure value {p1, p2}")
            exit()

        # calculate lambda2
        lambda2 = abs(p1 - p2) * 2 * diameter**3 * density / (length * viscosity**2)

        # determine Re under the assumption of laminar flow
        Re = lambda2/64

        # check if Re is higher than critical Re number
        if Re > 4000:
            # turbulent flow in case of higher Re number
            Re = -2 * (lambda2 ** 0.5) * math.log(2.51 / lambda2 ** 0.5 + 0.27 * roughness / diameter, 10)
            mass_flow = Area_pipe / diameter * viscosity * Re
        else:
            # laminar flow in case of smaller Re number
            mass_flow = 1 / 128 * abs(p1 - p2) * math.pi * diameter ** 4 * density / (length * viscosity)

        if self.determine_flow_direction() == -1:
            mass_flow = -mass_flow

        self.flow_rate = mass_flow

        if self.flow_rate > 0:
            self.pressure_drop = p1 - p2
        elif self.flow_rate < 0:
            self.pressure_drop = p2 - p1

        self.velocity = self.calc_flow_velocity()
        return mass_flow

    def calc_pipe_outlet_temp(self, inlet_temp):
        delta_t = self.delta_t

        diameter = self.diameter
        length = self.length
        area = np.pi * (diameter/2)**2
        thickness_wall = self.thickness_wall
        spec_heat_pipe_material = self.spec_heat_pipe_material
        density_pipe_material = self.density_pipe_material
        dIns = self.thickness_insulation
        kIns = self.heat_conductivity
        cp = self.specific_heat_capacity

        mass_flow = self.calc_flow_rate()
        volume_flow = mass_flow / (self.density * area)
        dh = np.sqrt(4 * mass_flow / self.density / volume_flow / np.pi) # dh is hydraulic diameter

        heat_capacity_pipe_wall = (length * ((dh + 2 * thickness_wall) ** 2 - dh ** 2) * np.pi /
                                   4 * spec_heat_pipe_material * density_pipe_material)
        volume_wall = heat_capacity_pipe_wall / (self.density * self.specific_heat_capacity)

        if inlet_temp == None:
            if self.determine_flow_direction() == 1:
                T1 = self.inlet.temperature
            elif self.determine_flow_direction() == -1:
                T1 = self.outlet.temperature
        else:
            T1 = inlet_temp

        self.T1 = T1

        R = np.log((dh/2 + thickness_wall + dIns) / (dh/2 + thickness_wall)) / (2 * np.pi * kIns)
        # thermal resistance per unit length
        alpha = 1 / R # heat transfer coefficient of pipe wall
        c = T1 - self.ambient_temp # boundary condition in inlet node
        T2_first = c * np.exp(-(alpha * length) / (abs(mass_flow) * cp)) + self.ambient_temp
        # temperature of outlet node without influence of thermal inertia of pipe wall

        if abs(mass_flow) < 0.15:
            T2_first = T1
        if T2_first < self.ambient_temp:
            T2_first = self.ambient_temp

        # calculate T2 with heat capacity of pipe wall
        T2_second = (abs(mass_flow) / self.density * T2_first * delta_t + volume_wall * self.T_wall) / \
                    (abs(mass_flow) / self.density * delta_t + volume_wall)

        self.T_wall = T2_second
        return T2_second

    def calc_pipe_heat_loss(self):
        Q_flow_loss = self.flow_rate * self.specific_heat_capacity * (self.T1 - self.calc_pipe_outlet_temp())
        self.heat_loss = Q_flow_loss

        return Q_flow_loss

    def calc_volume_pipe(self):
        volume = self.length * self.calc_area_of_pipe()
        return volume



