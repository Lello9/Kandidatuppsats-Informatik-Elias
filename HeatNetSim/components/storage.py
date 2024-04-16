#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 16.04.24, 11:10
#     Last change by Sina
#    *****************************************************************************
from .node import *

class Storage:
    """
    Class to formulate thermal storage.
    """
    def __init__(self, storage_index, inlet: Node, outlet: Node, ambient_temp=282, specific_heat_capacity=4184,
                 density=995):

        self.index = storage_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.specific_heat_capacity = specific_heat_capacity
        self.density = density
        self.volume_storage = None
        self.delta_t = None
        self.storage_capacity = None
        self.state_of_charge = None
        self.mode = 'neutral'
        self.Q_flow_max = float('inf')

    def calc_storage_volume(self):
        delta_T_storage = 40
        volume_storage = self.storage_capacity / (self.density * self.specific_heat_capacity * delta_T_storage)
        self.volume_storage = volume_storage
        return volume_storage

    def calc_Q_flow_actual(self, Q_flow):
        state_of_charge_his = self.state_of_charge
        storage_capacity = self.storage_capacity
        Q_flow_act = Q_flow

        if self.mode == 'charge': # Q_flow > 0
            state_of_charge = min(state_of_charge_his + abs(Q_flow) * self.delta_t, storage_capacity)
            Q_flow_act = (state_of_charge - state_of_charge_his) / self.delta_t
        elif self.mode == 'decharge': # Q_flow < 0
            state_of_charge = max(state_of_charge_his - abs(Q_flow) * self.delta_t, 0)
            Q_flow_act = (state_of_charge - state_of_charge_his) / self.delta_t
        elif self.mode == 'neutral':
            state_of_charge = state_of_charge_his
            Q_flow_act = 0

        self.state_of_charge = state_of_charge

        if self.state_of_charge > self.storage_capacity:
            print(f"building {self.index} with overfilled storage, state of charge: {self.state_of_charge * 1e-6}, "
                  f"capacity: {self.storage_capacity * 1e-6}")
        return Q_flow_act
