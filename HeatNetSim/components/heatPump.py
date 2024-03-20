#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 20.03.24, 14:25
#     Last change by Sina
#    *****************************************************************************
from .node import *
from ..components.storage import Storage

class HeatPump:
    """
    Class to formulate heat pump.
    """
    def __init__(self, heat_pump_index, inlet: Node, outlet: Node, ambient_temp=282, heat_demand_pri=None,
                 heat_demand_consumer=None, T_sec=None, delta_T_sec=None, delta_T_pri=None, integrate_storage=False):

        self.index = heat_pump_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.condensing_heat = heat_demand_consumer
        self.heat_demand_consumer = heat_demand_consumer
        self.heat_demand_pri = heat_demand_pri

        self.T_sec = T_sec
        self.delta_T_sec = delta_T_sec
        self.delta_T_pri = delta_T_pri

        self.ambient_temp = ambient_temp

        self.P_el = 0

        self.storage = Storage(storage_index=self.index, inlet=self.inlet, outlet=self.outlet)
        self.integrate_storage = integrate_storage

    def set_heat_pump_on(self):
        heat_pump_on = False
        condensing_heat = self.calc_condensing_heat()
        if condensing_heat is not None and condensing_heat > 0.1:
            heat_pump_on = True
        self.heat_pump_on = heat_pump_on
        return heat_pump_on

    def calc_power_consumption(self):
        P_el = self.condensing_heat / self.calc_COP()
        self.P_el = P_el
        return P_el

    def calc_condensing_heat(self):
        if self.integrate_storage:
            condensing_heat = self.heat_demand_consumer - self.storage.calc_Q_flow()
            condensing_heat = max(0, condensing_heat) # set lower limit of condensing heat to 0 --> if the heating
            # demand is smaller than the maximum energy from storage
        else:
            condensing_heat = self.heat_demand_consumer
        self.condensing_heat = condensing_heat
        return condensing_heat

    def calc_evaporation_heat(self):
        condensing_heat = self.calc_condensing_heat()
        power = self.calc_power_consumption()
        evaporation_heat = condensing_heat - power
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
