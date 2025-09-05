# Quick Start Guide - Undergraduate Thesis Project

## TES Capacity Impact on District Heating Peak Load

### 🚀 Quick Start (5 minutes)

1. **Run the complete project:**
   ```bash
   python run_thesis_project.py
   ```

2. **Check results in the `results/` folder:**
   - `experiment_results.csv` - Raw data
   - `thesis_plots.png` - Visualizations for thesis
   - `thesis_report.txt` - Written analysis

### 📁 Project Structure

```
accumulator_control_simple/
├── README.md                    # Project overview
├── QUICK_START.md              # This file
├── run_thesis_project.py       # 🎯 MAIN RUNNER - Start here!
├── setup_project.py            # Project setup
├── check_requirements.py       # Package verification
├── test_project.py            # Component testing
├── thesis_experiment.py        # Main experiment
├── data_manager_simple.py      # Data preprocessing
├── tes_simulator.py           # TES simulation logic
├── results_analyzer.py        # Results analysis
├── customer_data/             # Data folder
│   └── 695328.pkl             # Customer data (auto-copied)
└── results/                   # Output folder (auto-created)
```

### 🔧 Manual Setup (if needed)

If the automatic setup fails:

1. **Install Python packages:**
   ```bash
   pip install pandas numpy matplotlib seaborn
   ```

2. **Copy customer data:**
   Copy `695328.pkl` from the parent project to `customer_data/695328.pkl`

3. **Run tests:**
   ```bash
   python test_project.py
   ```

4. **Run experiment:**
   ```bash
   python thesis_experiment.py
   ```

### 📊 Expected Results

**Research Question:** How does TES capacity size impact peak load reduction effectiveness?

**Key Outputs:**
- Optimal TES capacity recommendation (e.g., 180 kWh)
- Peak load reduction percentage (e.g., 15.3%)
- Cost-benefit analysis charts
- Demand profile comparisons (with/without TES)

**Thesis Contributions:**
- Practical TES sizing methodology
- Real customer data analysis
- Quantified peak reduction benefits
- Engineering recommendations

### 🎓 For Your Thesis

1. **Use `thesis_plots.png`** for figures in your thesis document
2. **Reference `thesis_report.txt`** for key findings and conclusions  
3. **Include `experiment_results.csv`** as appendix data
4. **Copy methodology** from the code comments for thesis methodology section

### ⚡ Troubleshooting

**Problem:** Package import errors
**Solution:** Run `python check_requirements.py`

**Problem:** No customer data found
**Solution:** Manually copy `695328.pkl` to `customer_data/` folder

**Problem:** Simulation fails
**Solution:** Check `thesis_experiment.log` for error details

**Problem:** No visualizations appear
**Solution:** Install matplotlib: `pip install matplotlib`

### 📞 Project Details

- **Runtime:** ~5-10 minutes for full experiment
- **Data:** 3 years of hourly customer heat demand data
- **TES Capacities Tested:** 8 different sizes (50-400 kWh range)
- **Metrics:** Peak Load Reduction Factor, Energy Efficiency, Capacity Utilization
- **Output Format:** Scientific thesis-ready results and visualizations

---
**Ready to start?** → `python run_thesis_project.py`