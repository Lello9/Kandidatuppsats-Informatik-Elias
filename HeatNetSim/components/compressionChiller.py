#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 07.05.24, 09:48
#     Last change by Sina
#    *****************************************************************************
from .node import *

class CompressionChiller:
    """
    Class to formulate compression chiller.
    """
    def __init__(self, chiller_index, inlet: Node, outlet: Node, ambient_temp=282, cooling_demand_pri=None,
                 cooling_demand_consumer=None, T_sec=279.15, delta_T_sec=None, delta_T_pri=None,
                 chiller_type='water_to_water'):

        self.index = chiller_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.evaporation_heat = cooling_demand_consumer
        self.cooling_demand_pri = cooling_demand_pri

        self.T_sec = T_sec
        self.delta_T_sec = delta_T_sec
        self.delta_T_pri = delta_T_pri

        self.ambient_temp = ambient_temp

        self.chiller_type = chiller_type

        self.P_el = 0
        self.chiller_on = False

    def set_chiller_on(self):
        chiller_on = False
        if self.evaporation_heat is not None and self.evaporation_heat > 0.1:
            chiller_on = True
        self.chiller_on = chiller_on
        return chiller_on

    def calc_power_consumption(self):
        P_el = self.evaporation_heat / self.calc_EER()
        self.P_el = P_el
        return P_el

    def calc_condensation_heat(self):
        condensation_heat = self.evaporation_heat + self.calc_power_consumption()
        self.condensing_heat = condensation_heat
        return condensation_heat

    def calc_EER(self):
        if self.chiller_type == 'water_to_water':
            EER = 5
        elif self.chiller_type == 'air_to_water':
            EER = 2.7
        return EER

    def calc_outlet_temp(self):
        T_out = self.outlet.temperature + self.delta_T_pri
        if T_out < self.ambient_temp:
            T_out = self.ambient_temp
        return T_out
