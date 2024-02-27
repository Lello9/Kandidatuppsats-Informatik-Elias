#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 27.02.24, 15:42
#     Last change by Sina
#    *****************************************************************************
from .node import *

class HeatPump:
    """
    Class to formulate heat pump.
    """
    def __init__(self, heat_pump_index, inlet: Node, outlet: Node, ambient_temp=282, heat_demand_pri=None, heat_demand_consumer=None, T_sec=None, delta_T_sec=None, delta_T_pri=None):

        self.index = heat_pump_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.condensing_heat = heat_demand_consumer
        self.heat_demand_pri = heat_demand_pri

        self.T_sec = T_sec
        self.delta_T_sec = delta_T_sec
        self.delta_T_pri = delta_T_pri

        self.ambient_temp = ambient_temp

        self.P_el = 0

    def set_heat_pump_on(self):
        heat_pump_on = False
        if self.condensing_heat is not None and self.condensing_heat > 0.1:
            heat_pump_on = True
        self.heat_pump_on = heat_pump_on

        return heat_pump_on

    def calc_power_consumption(self):
        P_el = self.condensing_heat / self.calc_COP()
        self.P_el = P_el
        return P_el

    def calc_evaporation_heat(self):
        evaporation_heat = self.condensing_heat - self.calc_power_consumption()
        self.evaporation_heat = evaporation_heat
        return evaporation_heat

    def calc_COP(self):
        T_sec = self.T_sec
        if self.inlet.temperature is not None:
            T_grid = self.inlet.temperature
        else:
            T_grid = self.ebu_warm

        eta = 0.5 # for water to water heat pump
        COP = eta * (T_sec / (T_sec - T_grid))

        if COP > 6:
            COP = 6
        self.COP = COP

        return COP

    def calc_outlet_temp(self):
        T_out = self.inlet.temperature - self.delta_T_pri
        if T_out < self.ambient_temp:
            T_out = self.ambient_temp

        return T_out
