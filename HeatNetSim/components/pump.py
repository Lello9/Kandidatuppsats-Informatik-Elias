#  #!/usr/bin/env python
#  -*- coding: utf-8 -*-
#  ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#   *****************************************************************************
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

    def power_consumption(self):
        eta_motor = 0.7
        eta_hydraulic = 0.7

        if self.flow_rate is not None:
            flow_rate = self.flow_rate
        else:
            flow_rate = 0
            delta_p = 0
            power = 0

        if flow_rate >= 0:  # heating mode
            delta_p = self.outlet.pressure - self.inlet.pressure
        elif flow_rate < 0:  # cooling mode
            delta_p = self.inlet.pressure - self.outlet.pressure

        if delta_p < 0:
            delta_p = 0

        volume_flow = abs(flow_rate / self.density)

        if flow_rate > 5:
            power = volume_flow / (delta_p * eta_motor * eta_hydraulic)
        else:
            power = 0

        self.elec_power_pump = power

        return power

