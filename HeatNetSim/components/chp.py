#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 02/13/24, 3:34 PM
#    Last change by Sina
#    *****************************************************************************
import logging
import math
import pandas as pd
from pathlib import Path

from .node import *
from .utils.gas_mixture.gas_mixture import *

class CHP:
    """
    Class for CHPs, basic model
    """

    def __init__(self, chp_index, mass_flow_gas_in=None, ambient_temp=283.15, ambient_pressure=101325, specific_heat_capacity=4184,
                 viscosity=0.001, density=995):
        """

        :param ambient_temp: Pipe surrounding temperature [K]
        :param ambient_pressure: Pipe surrounding pressure [Pa]
        """

        self.ambient_temp = ambient_temp
        self.ambient_pressure = ambient_pressure

        self.specific_heat_capacity = specific_heat_capacity
        self.viscosity = viscosity
        self.density = density

        self.mass_flow_gas_in = mass_flow_gas_in
        self.heat_out = None
        self.electricity_out = None

    def update_demands(self, mass_flow_gas_in):
        self.mass_flow_gas_in = mass_flow_gas_in

    def calc_heat_out(self):
        efficiency_thermal = 0.43
        heating_value_gas = 40 * 10**6
        heat_out = efficiency_thermal * self.mass_flow_gas_in * heating_value_gas
        return heat_out

    def calc_electricity_out(self):
        efficiency_electric = 0.34
        heating_value_gas = 40 * 10**6
        electricity_out = efficiency_electric * self.mass_flow_gas_in * heating_value_gas
        self.electricity_out = electricity_out
        return electricity_out


