# Undergraduate Thesis Project: TES Capacity Impact on District Heating Peak Load

## Project Overview
This project investigates how different Thermal Energy Storage (TES) capacities affect peak load reduction in district heating networks using real customer data from Borås, Sweden.

## Research Question
**"How does TES capacity size impact peak load reduction effectiveness in district heating systems?"**

## Clean Project Structure
```
accumulator_control_simple/
├── README.md                    # Project documentation
├── QUICK_START.md              # Quick start guide
├── direct_experiment.py        # 🎯 MAIN EXPERIMENT RUNNER
├── data_manager_simple.py      # Data preprocessing module
├── tes_simulator.py           # TES simulation engine
├── results_analyzer.py        # Results analysis and visualization
├── customer_data/             # Data folder
│   └── (place 695328.pkl here)
├── results/                   # Output folder (auto-created)
└── experiments/               # Additional experiments (future use)
```

## Quick Start

### 🚀 Run Main Experiment
```bash
python direct_experiment.py
```

### 📊 Expected Results
- **CSV Data**: `results/direct_experiment_results.csv`
- **Written Report**: `results/direct_thesis_report.txt`
- **Key Finding**: Optimal TES capacity recommendation with quantified peak reduction

## Methodology
1. **Data Analysis**: Load and analyze customer heat demand data
2. **Peak Identification**: Identify peak demand periods and thresholds
3. **TES Testing**: Test multiple TES capacities (2-24 hours of storage)
4. **Simulation**: Simulate TES operation with charge/discharge logic
5. **Evaluation**: Calculate Peak Load Reduction Factor for each capacity
6. **Analysis**: Determine optimal TES sizing strategy

## Key Metrics
- **Peak Load Reduction Factor**: (Peak_without_TES - Peak_with_TES) / Peak_without_TES
- **Energy Efficiency**: Round-trip efficiency of TES system
- **Capacity Utilization**: How effectively TES capacity is used

## Requirements
- Python 3.7+
- pandas, numpy, matplotlib (auto-installed if missing)

## Data Requirements
Place the customer data file `695328.pkl` in the `customer_data/` folder.
If not available, the experiment will create synthetic realistic data.

## Scientific Contribution
This study provides practical insights for sizing customer-side thermal energy storage in district heating systems, contributing to peak load management and energy efficiency optimization.

## Thesis Usage
The results are formatted for direct inclusion in undergraduate thesis documents, including:
- Quantitative analysis tables
- Written methodology descriptions  
- Key findings and recommendations
- Engineering implications