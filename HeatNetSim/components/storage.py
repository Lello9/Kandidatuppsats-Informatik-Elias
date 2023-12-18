#   #!/usr/bin/env python
#   -*- coding: utf-8 -*-
#   ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#    *****************************************************************************
from .node import Node


class Storage(Node):
    def __init__(self, node_index):
        super().__init__(node_index)
