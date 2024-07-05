#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 03.07.24, 11:12
#     Last change by Sina
#    *****************************************************************************
from .node import *
from ..components.pump import Pump
from ..components.heatPump import HeatPump
from ..components.compressionChiller import CompressionChiller
from ..components.thermalEnergyStorage import thermalEnergyStorage as TES

STANDARD_TEMPERATURE = 288.15
STANDARD_PRESSURE = 101325

class Substation:
    """
    Class for substations
    """

    def __init__(self, substation_index, inlet: Node, outlet: Node, heat_demand_consumer, heat_demand_pri,
                 cooling_demand_consumer, cooling_demand_pri, T_sec, delta_T_sec, delta_T_pri, heat_exchange,
                 cooling_exchange, specific_heat_capacity=4184, ambient_temp=282.15, ambient_pressure=101325):

        """
        original: ambient_temp = 288.15

        :param inlet: Substation inlet node
        :param outlet: Substation outlet node
        :param ambient_temp: Substation surrounding temperature [K]
        :param ambient_pressure: Substation surrounding temperature [Pa]
        """

        self.index = substation_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.ambient_pressure = ambient_pressure

        self.delta_T_sec = delta_T_sec
        self.delta_T_pri = delta_T_pri
        self.specific_heat_capacity = specific_heat_capacity

        self.heat_exchange = heat_exchange
        self.cooling_exchange = cooling_exchange

        self.heat_demand_consumer = heat_demand_consumer
        self.heat_demand_pri = heat_demand_pri
        self.cooling_demand_consumer = cooling_demand_consumer
        self.cooling_demand_pri = cooling_demand_pri
        self.T_sec = T_sec

        self.flow_rate = None

        self.heatPump = HeatPump(heat_pump_index=self.index, inlet=self.inlet, outlet=self.outlet,
                                 heat_demand_pri=self.heat_demand_pri, heat_demand_consumer=self.heat_demand_consumer,
                                 T_sec=T_sec, delta_T_sec=delta_T_sec, delta_T_pri=delta_T_pri)
        self.compressionChiller = CompressionChiller(chiller_index=self.index, inlet=self.inlet, outlet=self.outlet,
                                                     cooling_demand_pri=cooling_demand_pri,
                                                     cooling_demand_consumer=cooling_demand_consumer, T_sec=T_sec,
                                                     delta_T_sec=delta_T_sec, delta_T_pri=delta_T_pri)
        self.pump = Pump(pump_index=self.index, inlet=self.inlet, outlet=self.outlet, flow_rate=self.flow_rate)
        self.TES = TES(TES_index=self.index, inlet=self.inlet, outlet=self.outlet)

        self.P_el_PV = None
        self.P_el_discharge = None

    def update_demands(self, heat_demand, cooling_demand):
        if self.heat_exchange == 'heat_pump':
            self.heat_demand_consumer = heat_demand
            self.heatPump.heat_demand_consumer = heat_demand
            if heat_demand == 0:
                self.heat_demand_pri = heat_demand
            # self.heatPump.condensing_heat = heat_demand
        elif self.heat_exchange == 'heat_exchanger':
            self.heat_demand_pri = heat_demand
            self.heatPump.heat_demand_pri = heat_demand

        if self.cooling_exchange == 'chiller':
            self.cooling_demand_consumer = cooling_demand
            if cooling_demand == 0:
                self.cooling_demand_pri = cooling_demand
            self.compressionChiller.evaporation_heat = cooling_demand
        elif self.cooling_exchange == 'heat_exchanger':
            self.cooling_demand_pri = cooling_demand
            self.compressionChiller.cooling_demand_pri = cooling_demand

        self.heat_pump_on = self.heatPump.set_heat_pump_on()
        self.chiller_on = self.compressionChiller.set_chiller_on()
        self.flow_rate = self.calc_flow_rate()

    # def update_ambient_temp(self, ambient_temp):
    #     self.ambient_temp = ambient_temp
    #     self.heatPump.ambient_temp = ambient_temp

    def calc_flow_rate(self):
        """
        Calculate the mass flow rate through the substation
        :return: Mass flow rate [kg/s]
        """
        if self.heatPump.heat_pump_on == False:
            if self.heat_demand_pri is not None:
                self.flow_rate_heat = self.heat_demand_pri / (self.specific_heat_capacity * self.delta_T_pri)
            else:
                self.flow_rate_heat = 0.001
                # print(f"Heating flow rate could not be calculated!")
        elif self.heatPump.heat_pump_on == True:
            evaporation_heat = self.heatPump.calc_evaporation_heat()
            self.flow_rate_heat = evaporation_heat / (self.specific_heat_capacity * self.delta_T_pri)

        if self.compressionChiller.chiller_on == False:
            if self.cooling_demand_pri is not None:
                self.flow_rate_cooling = self.cooling_demand_pri / (self.specific_heat_capacity * self.delta_T_pri)
            else:
                self.flow_rate_cooling = 0.001
                print(f"Cooling flow rate could not be calculated!")
        elif self.compressionChiller.chiller_on == True:
            condensation_heat = self.compressionChiller.calc_condensation_heat()
            self.flow_rate_cooling = condensation_heat / (self.specific_heat_capacity * self.delta_T_pri)

        flow_rate = self.flow_rate_heat - self.flow_rate_cooling
        self.flow_rate = flow_rate
        self.pump.flow_rate = flow_rate

        return flow_rate

    def calc_pipe_outlet_temp(self):
        """
        Calculate substation outlet temperature
        :return: Substation outlet temperature
        """
        # heating mode if flow rate > 0
        if self.flow_rate > 0:
            if self.heatPump.heat_pump_on == False:
                T_out = self.inlet.temperature - self.delta_T_pri
            elif self.heatPump.heat_pump_on == True:
                T_out = self.heatPump.calc_outlet_temp()

        # cooling mode if flow rate < 0
        if self.flow_rate < 0 :
            if self.compressionChiller.chiller_on == False:
                T_out = self.outlet.temperature + self.delta_T_pri
            elif self.compressionChiller.chiller_on == True:
                T_out = self.compressionChiller.calc_outlet_temp()

        return T_out

    def get_mode_TES(self):
        mode = 'neutral'
        if self.heatPump.Q_flow_TES > 0:
            mode = 'charge'
        elif self.heatPump.Q_flow_TES < 0:
            mode = 'discharge'
        return mode

    def controller_PV_TES(self):
        state_of_charge_his = self.TES.state_of_charge
        TES_capacity = self.TES.TES_capacity

        # calculate theoretical charging and discharging power
        Q_flow_theo_TES_in = self.heatPump.COP * self.P_el_PV

        if self.heatPump.P_el > self.P_el_discharge:
            Q_flow_theo_TES_out = self.heatPump.COP * (self.heatPump.P_el - self.P_el_discharge)
        else:
            Q_flow_theo_TES_out = 0

        # calculate state of charge
        state_of_charge = max(min(state_of_charge_his + (Q_flow_theo_TES_in - Q_flow_theo_TES_out) *
                                  self.TES.delta_t, TES_capacity), 0)
        self.TES.state_of_charge = state_of_charge

        # calculate actual heat flow into/from TES
        Q_flow_TES = (state_of_charge - state_of_charge_his) / self.TES.delta_t
        self.heatPump.Q_flow_TES = Q_flow_TES

        self.TES.mode = self.get_mode_TES()

        ###############################################################################################################

        # if self.index == 1:
        #     print(f"Q_flow_theo_TES_in: {Q_flow_theo_TES_in * 1e-3} kW")
        #     print(f"Q_flow_theo_TES_out: {Q_flow_theo_TES_out * 1e-3} kW")
        #     print(f"Q_flow_TES: {Q_flow_TES * 1e-3} kW")
        #     print(self.TES.mode)
        #     print(f"state of charge his: {state_of_charge_his * 1e-6} MJ")
        #     print(f"state of charge: {state_of_charge * 1e-6} MJ")
        #
        #     print(f"P_el HP: {self.heatPump.P_el * 1e-3} kW")
        #     print(f"P_el discharge: {self.P_el_discharge * 1e-3} kW")


