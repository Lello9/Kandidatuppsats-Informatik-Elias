#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#     Copyright (c) 2024.
#     Developed by Sina Dibos
#     Last change on 27.02.24, 15:43
#     Last change by Sina
#    *****************************************************************************
from .node import Node
class Storage(Node):
    def __init__(self, node_index):
        super().__init__(node_index)
