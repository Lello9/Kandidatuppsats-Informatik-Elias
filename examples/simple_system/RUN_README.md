# HeatNetSim Experiment Setup Guide

This guide explains how to run experiments with the HeatNetSim framework for evaluating different control strategies for district heating networks.

## Prerequisites

- Python 3.6+
- Required packages: numpy, pandas, matplotlib, requests
- HeatNetSim framework
- Building consumption data (PKL files)

## Basic Usage

The basic command to run a simulation with a single building dataset:

```bash
python simple_system.py <path-to-pkl-file> [options]
```

For example:

```bash
python simple_system.py data/input/695328.pkl --sampling seasonal --batch-size 720
```

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--sampling` | Sampling method: 'time_window', 'seasonal', 'systematic', 'random' | 'seasonal' |
| `--batch-size` | Size of each simulation batch in hours | 720 (30 days) |
| `--benchmark` | Run and compare multiple control strategies | False (disabled) |
| `--strategy` | Control strategy to use: 'rule_based' or 'time_of_use' | 'rule_based' |
| `--use-temperature` | Incorporate outdoor temperature data from SMHI API | False (disabled) |

## Common Use Cases

### 1. Basic Simulation with Rule-Based Control

Run a simulation with the default rule-based control strategy:

```bash
python simple_system.py data/input/695328.pkl
```

### 2. Using Time-of-Use Control Strategy

Run with the time-of-use control strategy:

```bash
python simple_system.py data/input/695328.pkl --strategy time_of_use
```

### 3. Incorporating Outdoor Temperature Data

Add outdoor temperature data to improve the model:

```bash
python simple_system.py data/input/695328.pkl --use-temperature
```

### 4. Comparing Different Control Strategies

Run a benchmark comparison between rule-based and time-of-use strategies:

```bash
python simple_system.py data/input/695328.pkl --benchmark --use-temperature
```

### 5. Adjusting the Simulation Time Window

Use a smaller batch size for more detailed analysis:

```bash
python simple_system.py data/input/695328.pkl --batch-size 168
```

### 6. Running with Specific Sampling Method

Select only certain parts of the data:

```bash
python simple_system.py data/input/695328.pkl --sampling time_window
```

## Example Experiment Workflow

For a comprehensive thesis experiment, follow these steps:

1. **Initial Exploration**:
   ```bash
   python simple_system.py data/input/695328.pkl --sampling systematic --batch-size 168
   ```

2. **Test Both Strategies**:
   ```bash
   python simple_system.py data/input/695328.pkl --benchmark --use-temperature
   ```

3. **Analyze a Full Year**:
   ```bash
   python simple_system.py data/input/695328.pkl --sampling seasonal --batch-size 720 --use-temperature
   ```

4. **Focus on Cold Periods**:
   - Extract winter data using time_window sampling
   - Run with benchmark to compare strategies during peak demand periods

## Output Files

All simulation results are saved to the `./results` directory:

- `simulation_results.csv`: Raw simulation data
- `simulation_analysis.json`: Key metrics and statistics
- `simulation_visualization.png`: Visual representation of results
- `strategy_comparison.csv`: Comparison of different strategies (when using --benchmark)
- `time_series_comparison.png`: Detailed time series comparison of strategies

## Temperature Data

When using `--use-temperature`, the system will:

1. Connect to SMHI API to retrieve historical temperature data for Borås (BE)
2. Cache the data in `./temp_data` directory
3. Reuse cached data for future runs with the same time period
4. Generate a temperature visualization in `./temp_data/temperature_visualization.png`

## Troubleshooting

- **File Not Found**: Ensure the PKL file path is correct
- **Network Errors**: If temperature data fails to load, check internet connection
- **TES Warnings**: If you see "Node does not have a TES attribute", this is expected with the default network configuration

## Multiple Building Analysis

To analyze multiple buildings:

1. Create a script that loops through multiple PKL files:

```python
import os
import subprocess
from pathlib import Path

data_dir = Path("data/input")
result_dir = Path("results/multiple_buildings")
result_dir.mkdir(exist_ok=True, parents=True)

for pkl_file in data_dir.glob("*.pkl"):
    building_id = pkl_file.stem
    print(f"Processing building {building_id}...")
    
    # Run the simulation
    cmd = f"python simple_system.py {pkl_file} --benchmark --use-temperature"
    subprocess.run(cmd, shell=True)
    
    # Move and rename results
    os.rename("results/strategy_comparison.csv", 
              f"{result_dir}/{building_id}_comparison.csv")
```

2. Aggregate the results for comprehensive analysis

## Citation

When using this system in your thesis, cite as:

```
HeatNetSim Framework (2025). District Heating Network Simulation with 
Dynamic Control Strategies. [Software]. University of Borås.
```