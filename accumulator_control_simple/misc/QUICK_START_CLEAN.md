# Quick Start Guide - Clean Thesis Project

## TES Capacity Impact on District Heating Peak Load

### 🚀 Quick Start (2 minutes)

1. **Run the main experiment:**
   ```bash
   python direct_experiment.py
   ```

2. **Check results in the `results/` folder:**
   - `direct_experiment_results.csv` - Quantitative data
   - `direct_thesis_report.txt` - Written analysis

### 📁 Clean Project Structure

```
accumulator_control_simple/
├── README.md                    # Project overview
├── QUICK_START.md              # This file
├── direct_experiment.py        # 🎯 MAIN EXPERIMENT RUNNER
├── data_manager_simple.py      # Data preprocessing
├── tes_simulator.py           # TES simulation
├── results_analyzer.py        # Analysis tools
├── customer_data/             # Data folder
├── results/                   # Output folder
└── experiments/               # Future experiments
```

### 🔧 Requirements

**Python packages** (auto-installed if missing):
- pandas, numpy, matplotlib

**Data** (optional):
- Place `695328.pkl` in `customer_data/` folder
- If missing, synthetic realistic data will be created

### 📊 Expected Results

**Research Question:** How does TES capacity size impact peak load reduction?

**Key Outputs:**
- Optimal TES capacity recommendation (e.g., 240 kWh)
- Peak load reduction percentage (e.g., 18.5%)
- Capacity vs. performance analysis
- Thesis-ready written report

### 🎓 For Your Thesis

1. **Methodology**: Use the simulation approach described in `direct_experiment.py`
2. **Results**: Reference the CSV data and text report
3. **Figures**: Create charts from the CSV data for thesis document
4. **Conclusions**: Use the key findings from the report

### ⚡ Troubleshooting

**Problem:** Import errors
**Solution:** Ensure pandas and numpy are installed: `pip install pandas numpy matplotlib`

**Problem:** No results generated
**Solution:** Check that you have write permissions in the project folder

**Problem:** Want to use real data
**Solution:** Copy `695328.pkl` from the parent project to `customer_data/695328.pkl`

### 📈 Thesis Integration

**Expected runtime:** ~2 minutes
**Data analyzed:** 1 year of hourly customer demand
**TES capacities tested:** 7 different sizes
**Key metric:** Peak Load Reduction Factor

**Thesis structure suggestion:**
1. Introduction - District heating challenges
2. Methodology - TES simulation approach  
3. Results - Capacity optimization analysis
4. Discussion - Engineering recommendations
5. Conclusion - Practical implications

---
**Ready to start?** → `python direct_experiment.py`