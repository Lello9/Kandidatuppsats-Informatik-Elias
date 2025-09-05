# Simple System Peak Shaving Simulator

This directory contains a simplified district heating network simulation with thermal energy storage (TES) for peak shaving applications. The simulation demonstrates how thermal energy storage can be used to reduce peak demand in district heating systems.

## System Configuration

The system consists of:
- 4 Substations
- 1 Thermal Energy Storage (Accumulator Tank)
- 1 Heat Source
- 1 Reference Node
- Connecting pipelines

All system components are defined in the CSV files:
- `heat_nodes.csv`: Defines all nodes in the network
- `heat_substations.csv`: Configures consumer substations
- `heat_pipelines.csv`: Defines connections between nodes
- `heat_energybalancingunits.csv`: Configures energy balancing units

## Running Simulations

### Basic Usage

To run the simulation with the default parameters:

```bash
python simple_system.py
```

This will create synthetic data and run a peak shaving simulation with default parameters.

### Using Your Own Data

#### CSV Data

You can provide your own CSV data files in the `data/input` directory. The system will automatically load:
- `heat_demands.csv`: Heat demand time series
- `cooling_demands.csv`: Cooling demand time series (if applicable)
- `ebu_temperatures.csv`: Energy balancing unit temperatures

#### Pickle (PKL) Data

For large datasets (such as multi-year building data), you can use pickle files:

```bash
python simple_system.py path/to/your/building_data.pkl --sampling seasonal --batch-size 720
```

Parameters:
- `--sampling`: Data sampling method [`seasonal`, `time_window`, `systematic`, `random`]
- `--batch-size`: Number of hours to process in each batch (default: 720 hours = 30 days)

#### Sampling Methods

- `seasonal`: Takes representative weeks from each season across all years
- `time_window`: Selects a specific time range (default: first year of data)
- `systematic`: Takes every Nth sample throughout the dataset
- `random`: Randomly samples points throughout the dataset

Example for processing only winter data from the first year:
```bash
python simple_system.py building_data.pkl --sampling time_window
```

Example for quicker processing with smaller batches:
```bash
python simple_system.py building_data.pkl --batch-size 168
```

### TES Configuration

The thermal energy storage is configured in the code with the following default parameters:
- Capacity: 5 MWh (5e6 Wh)
- Charge/Discharge Rate: 100 kW (1e5 W)
- Initial State of Charge: 50% of capacity
- Heat Loss Coefficient: 2% per hour

These parameters can be modified in the `configure_tes` function.

### Peak Shaving Algorithm

The simulation uses a simple peak threshold algorithm:
- When predicted demand is below the threshold, the TES charges
- When predicted demand exceeds the threshold, the TES discharges to keep actual demand below the threshold
- Peak threshold is set at the 80th percentile of predicted demand by default

## Output and Analysis

The simulation produces several outputs:

1. Console output with:
   - Peak reduction statistics
   - Energy shifting metrics
   - Cost savings estimates
   - TES utilization metrics

2. Results saved in the `results` directory:
   - `simulation_results.csv`: Time series of all simulation variables
   - `simulation_analysis.json`: Detailed analysis metrics
   - `simulation_visualization.png`: Visualizations of simulation results

## Interpreting Simulation Results

The simulation produces several key outputs that provide insights into the effectiveness of thermal energy storage (TES) for peak shaving. Here's how to interpret each component:

### Simulation Results CSV

The `simulation_results.csv` file contains the time-series data with the following columns:

1. **tes_state_of_charge**: Shows the energy stored in the TES at each time step (in Wh)
   - Higher values indicate more stored thermal energy
   - The maximum value is constrained by TES capacity (default: 5 MWh)
   - Daily and weekly patterns indicate charge/discharge cycles

2. **tes_heat_flow**: Represents the power flowing into or out of the TES (in W)
   - Negative values indicate charging (storing heat energy)
   - Positive values indicate discharging (using stored heat energy)
   - Values close to charge_rate (100 kW) or discharge_rate (100 kW) indicate maximum charging/discharging

3. **baseline_heat_demand**: The original heat demand without TES intervention (in W)
   - This represents what the demand would be without peak shaving
   - Useful as the reference to evaluate peak reduction effectiveness

4. **actual_heat_demand**: The modified heat demand after TES intervention (in W)
   - Should show "flattened" peaks compared to baseline_heat_demand
   - During peak periods, this should be lower than baseline_heat_demand
   - During off-peak periods, this will be higher than baseline_heat_demand (due to TES charging)

### Visualization Outputs

The generated visualizations provide different perspectives on the TES performance:

#### 1. TES State of Charge Graph
- Shows energy level in the TES over time
- **Interpretation**:
  - Regular cycles indicate consistent charge/discharge patterns
  - If it stays near capacity for long periods, the TES may be oversized
  - If it frequently reaches zero, the TES may be undersized for the demand peaks
  - Ideal pattern shows regular charging during off-peak and discharging during peaks

#### 2. Heat Demand Comparison Graph
- Compares baseline demand (red) with TES-modified demand (blue)
- **Interpretation**:
  - Flattened blue line indicates successful peak shaving
  - The area between red and blue lines during peaks represents energy shifted
  - Green dashed line shows the peak threshold used for the control algorithm
  - Measure of success: fewer/smaller peaks in the blue line above the threshold

#### 3. Daily Energy Shifted Graph
- Shows how much energy is shifted each day
- **Interpretation**:
  - Positive values indicate net discharging (peak reduction)
  - Negative values indicate net charging
  - Larger values indicate more significant energy time-shifting

#### 4. Monthly Peak Reduction Graph
- Shows peak reduction achieved each month
- **Interpretation**:
  - Higher values indicate more effective peak reduction
  - Seasonal patterns may indicate when TES is most beneficial
  - Lower values could suggest inadequate TES capacity during those months

### Analysis Metrics

The `simulation_analysis.json` file contains calculated metrics that quantify TES performance:

#### Peak Reduction Metrics
- **absolute_kw**: The amount of peak demand reduction in kW
  - Higher values indicate more effective peak shaving
  - Compare to your utility's demand charge structure to estimate savings
  
- **percentage**: The percentage of peak demand reduced
  - Values above 10-15% typically indicate successful implementation
  - Industry benchmarks suggest 15-25% is achievable with well-designed TES systems

#### Energy Metrics
- **total_energy_shifted_kwh**: Total thermal energy shifted from peak to off-peak periods
  - This represents the thermal "arbitrage" provided by the TES
  - Multiply by price differential to estimate cost savings

- **charging_hours** and **discharging_hours**: Duration of TES operation modes
  - Ideally balanced for a well-sized system
  - If charging hours greatly exceed discharging, the TES may be oversized

#### Economic Metrics
- **cost_savings**: Estimated financial benefit based on energy time-shifting
  - Based on the price differential between peak and off-peak periods
  - Does not include demand charge savings (which could be substantially higher)
  
#### TES Utilization Metrics
- **utilization_percentage**: How effectively the TES capacity is being used
  - Values below 30% suggest an oversized TES
  - Values above 80% suggest potential for additional capacity
  - Optimal range is typically 40-70% for most district heating applications

### Monthly Statistics

For long-term simulations, monthly breakdowns provide insights into seasonal variations:

- Winter months typically show higher peak reduction potential due to larger heating demand peaks
- Summer months may show lower utilization if the system is primarily for heating
- Shoulder seasons (spring/fall) often show the most variable TES patterns

### Real-World Interpretation Examples

1. **High Peak Reduction but Low Energy Shifted**:
   - Indicates short, intense peaks that are effectively managed by the TES
   - Cost-effectiveness depends on demand charge structure

2. **Low Peak Reduction but High Energy Shifted**:
   - Indicates persistent high demand that exceeds TES discharge capability
   - May benefit from increased TES discharge rate rather than capacity

3. **High TES Utilization with Moderate Peak Reduction**:
   - Indicates well-sized TES that's being fully utilized
   - May benefit from improved control algorithms rather than increased capacity

4. **Low TES Utilization with Low Peak Reduction**:
   - Indicates potential mismatch between TES design and actual demand patterns
   - Consider decreasing TES size or modifying control parameters

## Comparing Different Configurations

When running multiple simulations with different parameters, compare:

1. **Different TES Capacities**:
   - Look for diminishing returns in peak reduction as capacity increases
   - Optimal capacity typically shows high utilization with good peak reduction

2. **Different Control Algorithms**:
   - Compare how different peak thresholds affect overall performance
   - Lower percentiles (e.g., 70%) will activate TES more frequently
   - Higher percentiles (e.g., 90%) will preserve TES capacity for extreme peaks

3. **Different Building Types or Seasons**:
   - Compare residential vs. commercial building performance
   - Winter vs. summer patterns may suggest seasonal control strategies

4. **Sampling Methods Impact**:
   - Seasonal sampling provides a good overview of year-round performance
   - Time window sampling allows detailed analysis of specific periods
   - Systematic sampling gives equal weight to all time periods

## Troubleshooting Results

If results don't match expectations:

1. **Very Small Peak Reduction**:
   - Check if peak threshold is too high (lower the percentile)
   - Verify TES discharge rate is adequate for peak magnitude
   - Check if TES capacity is depleted before peak periods end

2. **Inconsistent TES Behavior**:
   - Examine prediction accuracy (large errors can cause suboptimal charging/discharging)
   - Consider using longer prediction windows for more stable behavior

3. **No Visible Impact**:
   - Verify TES parameters are properly scaled for the demand magnitude
   - Check for simulation errors in the error log

## Next Steps After Analysis

Based on simulation results, consider:

1. Optimizing TES size for your specific building demand patterns
2. Adjusting control parameters (peak threshold, charge/discharge rates)
3. Conducting economic analysis with actual utility rate structures
4. Comparing different TES technologies or configurations

## Example Results

A successful simulation will show:
- TES state of charge fluctuations as it charges during low-demand periods and discharges during peak periods
- Reduced peak demand compared to baseline
- Energy shifted from peak to off-peak periods
- Economic benefits based on peak/off-peak price differential

## Troubleshooting

If you encounter errors:
- Ensure all required CSV files are present in the correct format
- Check that PKL files contain a pandas DataFrame with the required columns (`kwh`, `m3h`, `ft`, `rt`)
- Make sure the proper network structure is defined in the CSV files
- Verify that you have all required dependencies installed