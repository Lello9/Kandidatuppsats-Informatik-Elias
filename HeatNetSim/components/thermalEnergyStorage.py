#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 03.07.24, 10:06
#     Last change by Sina
#    *****************************************************************************
from .node import *

class thermalEnergyStorage:
    """
    Class to formulate TES.
    """
    def __init__(self, TES_index, inlet: Node, outlet: Node, ambient_temp=282, specific_heat_capacity=4184,
                 density=995):

        self.index = TES_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.specific_heat_capacity = specific_heat_capacity
        self.density = density
        self.volume_TES = None
        self.delta_t = None
        self.TES_capacity = 0
        self.state_of_charge = None
        self.mode = 'neutral'
        self.Q_flow_max = float('inf')

    def calc_TES_volume(self):
        delta_T_TES = 40
        volume_TES = self.TES_capacity / (self.density * self.specific_heat_capacity * delta_T_TES)
        self.volume_TES = volume_TES
        return volume_TES

    def calc_Q_flow_actual(self, Q_flow):
        state_of_charge_his = self.state_of_charge
        TES_capacity = self.TES_capacity
        Q_flow_act = Q_flow

        if self.mode == 'charge':  # Q_flow > 0
            state_of_charge = min(state_of_charge_his + abs(Q_flow) * self.delta_t, TES_capacity)
            Q_flow_act = (state_of_charge - state_of_charge_his) / self.delta_t
        elif self.mode == 'discharge':  # Q_flow < 0
            state_of_charge = max(state_of_charge_his - abs(Q_flow) * self.delta_t, 0)
            Q_flow_act = (state_of_charge - state_of_charge_his) / self.delta_t
        elif self.mode == 'neutral':
            state_of_charge = state_of_charge_his
            Q_flow_act = 0

        self.state_of_charge = state_of_charge

        if self.state_of_charge > self.TES_capacity:
            print(f"building {self.index} with overfilled TES, state of charge: {self.state_of_charge * 1e-6}, "
                  f"capacity: {self.TES_capacity * 1e-6}")
        return Q_flow_act
