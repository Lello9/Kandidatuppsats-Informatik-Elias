#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 17.07.24, 10:44
#     Last change by Sina
#    *****************************************************************************
from .utils.gas_mixture import *

class Node:
    """
    Class to formulate nodes.
    """
    def __init__(self, node_index, flow=None, nodal_flow=None, pressure_pa=None, temperature=None, altitude=0,
                 gas_composition={"Water": 1.0}, node_type='demand', delta_T_consumer=10, node_mode='neutral'):

        """
        :param node_index: Node index
        :param flow: mass flow [kg/s]
        :param pressure_pa: nodal pressure [Pa]
        :param temperature: nodal temperature [K]
        :param altitude: Elevation of the network node [m]
        """
        self.index = node_index
        self.node_mode = node_mode

        self.gas_composition = WATER
        gas_composition = WATER

        self.pressure = pressure_pa
        if pressure_pa is not None:
            self.pressure_bar = pressure_pa / 101325
        if temperature is not None:
            self.temperature = temperature
        else:
            self.temperature = None
        if altitude is not None:
            self.altitude = altitude
        else:
            self.altitude = 0
        if node_type is not None:
            self.node_type = node_type
        else:
            self.node_type = 'demand'

        self.gas_mixture = Mixture(P=1*1e5, T=300, zs={"Water": 1.0})

        self.flow = flow
        self.nodal_flow = nodal_flow

        self.inflow_time = []
        self.temp_history = dict()

if __name__ == "__main__":
    from GasNetSim.components.utils.gas_mixture.typical_mixture_composition import *
    # from ..components.gas_mixture.thermo.thermo import Mixture
    # from ..components.gas_mixture.heating_value import *
    Node(flow=None, pressure_pa=None, temperature=300)
