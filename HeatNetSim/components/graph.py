#  #!/usr/bin/env python
#  -*- coding: utf-8 -*-
#  ******************************************************************************
#    Copyright (c) 2023.
#    Developed by Sina Dibos
#    Last change on 12/13/23, 3:34 PM
#    Last change by Sina
#   *****************************************************************************

# libraries
import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt


# I build a data set: 10 individuals and 5 variables for each
ind1 = [5, 10, 3, 4, 8, 10, 12, 1, 9, 4]
ind5 = [1, 1, 13, 4, 18, 5, 2, 11, 3, 8]
df = pd.DataFrame(
    {'A': ind1, 'B': ind1, 'C': ind1,
     'D': ind1, 'E': ind1, 'F': ind5,
     'G': ind5, 'H': ind5,
     'I': ind5, 'J': ind5})

print(f"{df}")

# Calculate the correlation between individuals. We have to transpose first, because the corr function calculate the pairwise correlations between columns.
corr = df.corr()

print(f"{corr}")

# Transform it in a links data frame (3 columns only):
links = corr.stack().reset_index()
links.columns = ['var1', 'var2', 'value']

# Keep only correlation over a threshold and remove self correlation (cor(A,A)=1)
links_filtered = links.loc[(links['value'] > 0.8) & (links['var1'] != links['var2'])]

# Build your graph
G = nx.from_pandas_edgelist(links_filtered, 'var1', 'var2')

# Plot the network:
nx.draw(G, with_labels=True, node_color='orange', node_size=400, edge_color='black', linewidths=1, font_size=15)

plt.show()