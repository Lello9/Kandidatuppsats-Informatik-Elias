#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 23.05.24, 11:22
#     Last change by Sina
#    *****************************************************************************
from .compressionChiller import CompressionChiller
from .node import *
from ..components.heatPump import HeatPump
from ..components.pump import Pump
from ..components.storage import Storage

STANDARD_TEMPERATURE = 288.15
STANDARD_PRESSURE = 101325

class EnergyBalancingUnit:
    """
    Class for energy balancing unit
    """

    def __init__(self, ebu_index, inlet: Node, outlet: Node, specific_heat_capacity=4184, ambient_temp=278.15,
                 ambient_pressure=101325):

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

        self.use_heat_pump = False

        self.heatPump = HeatPump(heat_pump_index='ebu', inlet=self.inlet, outlet=self.outlet, heat_demand_pri=None,
                                 heat_demand_consumer=None, T_sec=273.15+30, delta_T_sec=10, delta_T_pri=10,
                                 heat_pump_type='water_to_water')
        self.compressionChiller = CompressionChiller(chiller_index='ebu', inlet=self.inlet, outlet=self.outlet,
                                                     cooling_demand_pri=None, cooling_demand_consumer=None,
                                                     T_sec=279.15, delta_T_sec=10, delta_T_pri=10,
                                                     chiller_type='water_to_water')
        self.pump = Pump(pump_index=self.index, inlet=self.inlet, outlet=self.outlet, flow_rate=self.flow_rate)
        self.storage = Storage(storage_index=self.index, inlet=self.inlet, outlet=self.outlet)
        self.Q_flow_max = None
        self.Q_flow_storage = 0

    def calc_thermal_supply(self):
        thermal_supply = (self.calc_flow_rate() * self.specific_heat_capacity *
                          (self.outlet.temperature - self.inlet.temperature))
        # positive means heat supply, negative means cooling supply
        if thermal_supply > 0:
            thermal_supply += self.Q_flow_storage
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

    def calc_gas_boiler(self):
        eta_boiler = 0.9
        H_u_gas = 50 * 10**6 # heating value natural gas (50 MJ)
        flow_rate_gas = self.calc_thermal_supply() / (H_u_gas * eta_boiler)
        return flow_rate_gas

    def calc_power(self):
        power_HP = power_chiller = 0
        if self.calc_thermal_supply() > 0 and self.use_heat_pump:
            self.heatPump.heat_pump_type = 'air_to_water'
            self.heatPump.heat_demand_consumer = self.calc_thermal_supply()
            power_HP = self.heatPump.calc_power_consumption()
        elif self.calc_thermal_supply() <= 0:
            self.compressionChiller.chiller_type = 'air_to_water'
            self.compressionChiller.evaporation_heat = abs(self.calc_thermal_supply())
            power_chiller = self.compressionChiller.calc_power_consumption()
        return power_HP, power_chiller

    def calc_input_energy(self):
        input_electricity_HP, input_electricity_chiller = self.calc_power()
        input_energy = input_electricity_HP + input_electricity_chiller
        return input_energy

    def update_storage(self):
        state_of_charge_his = self.storage.state_of_charge
        storage_capacity = self.storage.storage_capacity

        self.storage.mode = 'neutral'
        Q_flow_storage = 0
        if self.thermal_supply < self.Q_flow_max and state_of_charge_his < storage_capacity:
            self.storage.mode = 'charge'
            Q_flow_storage = self.Q_flow_max - self.thermal_supply
        elif self.thermal_supply > self.Q_flow_max and state_of_charge_his > 0:
            self.storage.mode = 'decharge'
            Q_flow_storage = self.thermal_supply - self.Q_flow_max

        if self.storage.mode == 'decharge':
            Q_flow_storage = min(Q_flow_storage, self.storage.Q_flow_max)

        Q_flow_storage_act = self.storage.calc_Q_flow_actual(Q_flow=Q_flow_storage)

        self.Q_flow_storage = Q_flow_storage_act
