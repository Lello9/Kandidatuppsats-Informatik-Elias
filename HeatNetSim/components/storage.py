#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 15.03.24, 10:34
#     Last change by Sina
#    *****************************************************************************
from .node import *

class Storage:
    """
    Class to formulate thermal storage.
    """
    def __init__(self, storage_index, inlet: Node, outlet: Node, flow_rate, ambient_temp=282, mass_storage=10):

        self.index = storage_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.flow_rate = flow_rate
        self.ambient_temp = ambient_temp

        self.specific_heat_capacity = 4184
        self.mass_storage = mass_storage
        self.delta_t = 900

        # time_step < 20: bis 5 Uhr morgens --> laden
        # 20 > time_step 84: 5 Uhr morgens bis 9 Uhr abends --> entladen

    def calc_time_steps(self):
        start_decharging = 5
        stop_decharging = 21
        time_step_length = 900 # seconds

        time_step_start = start_decharging * 3600 / time_step_length # zeitschritt 20
        time_step_stop = stop_decharging * 3600 / time_step_length # zeitschritt 84
        time_step_day = self.time_step % (24*3600/time_step_length)
        if time_step_day < time_step_start or time_step_day >= time_step_stop:
            self.mode = 'charge'
        elif time_step_day >= time_step_start and time_step_day < time_step_stop:
            self.mode = 'decharge'

    def calc_thermal_power(self):
        if self.mode == 'decharge':
            thermal_power = 50000 # 50 kW for decharging storage over day
        elif self.mode == 'charge':
            thermal_power = - 50000 # - 50 kW for charging storage over night
        self.thermal_power = thermal_power
        return thermal_power

    def calc_heat_losses(self):
        Q_flow_loss = self.specific_heat_capacity * self.mass_storage / self.delta_t * (self.T_inside - self.ambient_temp)
        return Q_flow_loss

    def calc_storage_temperature(self):
        T1 = 280
        Q_flow_loss = self.calc_heat_losses

        # thermal charging:
        T_inside = T1 + (self.Q_flow_in - Q_flow_loss) / (self.mass_storage * self.specific_heat_capacity) * self.delta_t
        self.T_inside = T_inside
        return T_inside

