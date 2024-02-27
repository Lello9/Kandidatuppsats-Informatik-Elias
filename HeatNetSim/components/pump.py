#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 27.02.24, 15:43
#     Last change by Sina
#    *****************************************************************************
from .node import *
class Pump:
    """
    Class to formulate pump.
    """
    def __init__(self, inlet: Node, outlet: Node, drive='electric', flow_rate=None, density=995):

        self.inlet = inlet
        self.outlet = outlet
        self.inlet_index = inlet.index
        self.outlet_index = outlet.index

        self.flow_rate = flow_rate
        self.density = density

    def pressure_drop(self):
        flow_rate = self.flow_rate

        if flow_rate >= 0:  # heating mode
            delta_p = self.outlet.pressure - self.inlet.pressure
        elif flow_rate < 0:  # cooling mode
            delta_p = self.inlet.pressure - self.outlet.pressure

        if delta_p < 0: # if pressure drop occurs within substation
            delta_p = 0

        return delta_p

    def power_consumption(self):
        eta_motor = 0.7
        eta_hydraulic = 0.7

        if self.flow_rate is not None:
            delta_p = self.pressure_drop()
            power = abs(self.flow_rate / self.density) * delta_p / (eta_motor * eta_hydraulic)
        else:
            power = 0

        self.elec_power_pump = power

        # print(f"power pump: {self.elec_power_pump}")

        return power

