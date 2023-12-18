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
from ..components.compressionChiller import CompressionChiller
# from .utils.pipeline_function.friction_factor import *
# from .utils.pipeline_function.outlet_temperature import *
from .utils.gas_mixture.gas_mixture import *
# from thermo import Mixture


STANDARD_TEMPERATURE = 288.15
STANDARD_PRESSURE = 101325


class WasteHeatSource:
    """
    Class for gas transmission pipelines
    """

    def __init__(self, waste_heat_index, inlet: Node, outlet: Node, cooling_demand_pri, T_sec, delta_T_pri, specific_heat_capacity=4184,
                 ambient_temp=282.15, ambient_pressure=101325, efficiency_heat_exchanger=0.8):

        """
        original: ambient_temp = 288.15

        :param inlet: Waste heat source inlet node
        :param outlet: Waste heat source outlet node
        :param ambient_temp: Waste heat source surrounding temperature [K]
        :param ambient_pressure: Waste heat source surrounding temperature [Pa]
        """

        self.index = waste_heat_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.ambient_pressure = ambient_pressure

        self.delta_T_pri = delta_T_pri
        self.specific_heat_capacity = specific_heat_capacity

        self.cooling_demand_pri = cooling_demand_pri
        self.T_sec = T_sec

        self.efficiency_heat_exchanger = efficiency_heat_exchanger

        self.flow_rate = None

    def update_demands(self, heat_demand, cooling_demand, T_sec):
        self.heat_demand_pri = 0
        self.cooling_demand_pri = cooling_demand
        self.flow_rate = self.calc_flow_rate()
        self.T_sec = T_sec

    def calc_flow_rate(self):
        """
        Calculate the mass flow rate of the grid connected to the waste heat source
        :return: Mass flow rate [kg/s]
        """
        self.cooling_demand_pri = self.cooling_demand_pri * self.efficiency_heat_exchanger

        if self.cooling_demand_pri is not None:
            flow_rate_cooling_theo = self.cooling_demand_pri / (self.specific_heat_capacity * self.delta_T_pri)
        else:
            flow_rate_cooling_theo = 3

        # check if temperature of waste heat is higher then grid temperature
        if self.T_sec > self.ebu_cold + 4:
            self.flow_rate_cooling = flow_rate_cooling_theo
        else:
            self.flow_rate_cooling = 0

        self.flow_rate_heat = 0
        flow_rate = self.flow_rate_heat - self.flow_rate_cooling
        self.flow_rate = flow_rate

        return flow_rate

    def calc_pipe_outlet_temp(self):
        """
        Calculate waste heat source outlet temperature
        :return: Waste heat source outlet temperature
        """
        T_out = self.outlet.temperature + self.delta_T_pri

        return T_out