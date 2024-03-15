#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 15.03.24, 17:08
#     Last change by Sina
#    *****************************************************************************
from .node import *

class Storage:
    """
    Class to formulate thermal storage.
    """
    def __init__(self, storage_index, inlet: Node, outlet: Node, ambient_temp=282, specific_heat_capacity=4184, density=995, volume_storage=100):

        self.index = storage_index
        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.ambient_temp = ambient_temp
        self.specific_heat_capacity = specific_heat_capacity
        self.density = density
        self.volume_storage = volume_storage
        self.delta_t = None
        self.time_step = 0

    def get_mode(self):
        start_charging = 21
        stop_charging = 6
        start_decharging = 11
        stop_decharging = 20

        time_start_charging = start_charging * 3600 / self.delta_t
        time_stop_charging = stop_charging * 3600 / self.delta_t
        time_start_decharging = start_decharging * 3600 / self.delta_t
        time_stop_decharging = stop_decharging * 3600 / self.delta_t

        time_step_day = self.time_step % (24*3600/self.delta_t)

        mode = 'neutral'
        if time_step_day >= time_start_charging or time_step_day <= time_stop_charging:
            mode = 'charge' # at night
        elif time_step_day >= time_start_decharging and time_step_day <= time_stop_decharging:
            mode = 'decharge' # during day
            print(f"zeit: {time_step_day}")
            print(f"time start decharging: {time_start_decharging}")
            exit()

        self.mode = mode
        return mode

    def calc_thermal_power_max(self):
        delta_T_storage = 30
        charging_time = 9 * 3600 # 9 h, equal to decharging time
        energy = self.volume_storage * self.density * self.specific_heat_capacity * delta_T_storage # kJ
        thermal_power_max = energy / charging_time
        return thermal_power_max

    def calc_thermal_power(self):
        thermal_load = 50000 # x W for charging over night and decharging over day
        mode = self.get_mode()
        if mode == 'neutral':
            thermal_power = 0
        elif mode == 'decharge':
            thermal_power = thermal_load
        elif mode == 'charge':
            thermal_power = - thermal_load
        self.thermal_power = thermal_power
        return thermal_power

    # def calc_heat_losses(self):
    #     Q_flow_loss = self.specific_heat_capacity * self.mass_storage / self.delta_t * (self.T_inside - self.ambient_temp)
    #     return Q_flow_loss
    #
    # def calc_storage_temperature(self):
    #     T1 = 280
    #     Q_flow_loss = self.calc_heat_losses
    #
    #     # thermal charging:
    #     T_inside = T1 + (self.Q_flow_in - Q_flow_loss) / (self.mass_storage * self.specific_heat_capacity) * self.delta_t
    #     self.T_inside = T_inside
    #     return T_inside

