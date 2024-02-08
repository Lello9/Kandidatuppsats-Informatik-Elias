#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#    *****************************************************************************
import logging
import math

from .node import *
from ..components.pump import Pump
from ..components.heatPump import HeatPump
from .utils.gas_mixture.gas_mixture import *

STANDARD_TEMPERATURE = 288.15
STANDARD_PRESSURE = 101325


class EnergyBalancingUnit:
    """
    Class for energy balancing unit
    """

    def __init__(self, ebu_index, inlet: Node, outlet: Node, specific_heat_capacity=4184, ambient_temp=278.15, ambient_pressure=101325):

        """
        :param inlet: Energy balancing unit inlet node
        :param outlet: Energy balancing unit outlet node
        :param ambient_temp: surrounding temperature [K]
        :param ambient_pressure: surrounding pressure [Pa]
        """

        self.index = ebu_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.ambient_pressure = ambient_pressure

        self.specific_heat_capacity = specific_heat_capacity

        self.flow_rate = None
        self.flow_rate = self.calc_flow_rate()

    def calc_thermal_supply(self):
        thermal_supply = self.calc_flow_rate() * self.specific_heat_capacity * (self.outlet.temperature - self.inlet.temperature) # positive means heat supply, negative means cooling supply
        self.thermal_supply = thermal_supply
        return thermal_supply

    def calc_flow_rate(self):
        flow_rate = self.inlet.flow
        self.flow_rate = flow_rate
        return flow_rate

    def calc_pipe_outlet_temp(self):
        if self.flow_rate is not None and self.flow_rate > 0:
            T2 = self.outlet.temperature
        elif self.flow_rate is not None and self.flow_rate < 0:
            T2 = self.inlet.temperature
        return T2

    def calc_flow_rate_boiler(self):
        eta_boiler = 0.9
        H_u_gas = 50 * 10**6 # heating value natural gas (50 MJ)
        flow_rate_gas = self.calc_thermal_supply() / (H_u_gas * eta_boiler)
        return flow_rate_gas


