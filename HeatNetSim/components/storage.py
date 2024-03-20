#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 20.03.24, 10:39
#     Last change by Sina
#    *****************************************************************************
from .node import *

class Storage:
    """
    Class to formulate thermal storage.
    """
    def __init__(self, storage_index, inlet: Node, outlet: Node, ambient_temp=282, specific_heat_capacity=4184,
                 density=995, volume_storage=50):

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
        self.state_of_charge = 0
        self.mode = 'neutral'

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

        self.mode = mode
        return mode

    def calc_thermal_energy(self):
        delta_T_storage = 5
        thermal_energy = self.volume_storage * self.density * self.specific_heat_capacity * delta_T_storage # kJ
        if self.time_step == 0:
            self.state_of_charge = thermal_energy
        return thermal_energy

    def calc_thermal_power(self):
        charging_time = 9 * 3600 # 9 h, equal to decharging time
        safety_factor = 5000
        thermal_power = (self.calc_thermal_energy() - safety_factor) / charging_time
        # thermal_power = 0
        self.thermal_power = thermal_power
        return thermal_power

    def calc_Q_flow(self):
        thermal_power = self.calc_thermal_power()
        mode = self.get_mode()
        if mode == 'neutral':
            Q_flow = 0
        elif mode == 'decharge':
            Q_flow = thermal_power
        elif mode == 'charge':
            Q_flow = - thermal_power
        Q_flow = 0
        self.Q_flow = Q_flow
        return Q_flow

    def calc_state_of_charge(self):
        # get value of state of charge of prior time step
        state_of_charge_his = self.state_of_charge
        if self.mode == 'charge':
            state_of_charge = state_of_charge_his + abs(self.Q_flow) * self.delta_t
        elif self.mode == 'decharge':
            state_of_charge = state_of_charge_his - abs(self.Q_flow) * self.delta_t
        elif self.mode == 'neutral':
            state_of_charge = state_of_charge_his

        if state_of_charge < 0:
            print('State of charge is negativ!')
            exit()

        # update value of state of charge
        self.state_of_charge = state_of_charge
        return state_of_charge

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

