#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Main thesis experiment runner for TES capacity impact study.
Undergraduate thesis: "TES Capacity Impact on District Heating Peak Load"
"""

import sys
import logging
from pathlib import Path
import pandas as pd
import shutil

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from data_manager_simple import SimpleDataManager
from tes_simulator import TESSimulator
from results_analyzer import ResultsAnalyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('thesis_experiment.log')
    ]
)

class ThesisExperiment:
    """
    Main thesis experiment coordinator.
    Tests multiple TES capacities and analyzes peak load reduction.
    """
    
    def __init__(self):
        """Initialize the thesis experiment."""
        self.data_manager = None
        self.results_analyzer = ResultsAnalyzer()
        self.experiment_results = []
        
        # Ensure customer data is available
        self._setup_customer_data()
    
    def _setup_customer_data(self):
        """Copy customer data file if needed."""
        customer_data_dir = Path(__file__).parent / "customer_data"
        customer_data_dir.mkdir(exist_ok=True)
        
        target_file = customer_data_dir / "695328.pkl"
        
        if not target_file.exists():
            # Try to find the source file in the parent project
            potential_sources = [
                Path(__file__).parent.parent / "examples" / "prediction_driven_simulation" / "demand_data" / "695328.pkl",
                Path(__file__).parent / ".." / "examples" / "prediction_driven_simulation" / "demand_data" / "695328.pkl"
            ]
            
            source_file = None
            for source in potential_sources:
                if source.exists():
                    source_file = source
                    break
            
            if source_file:
                shutil.copy2(source_file, target_file)
                logging.info(f"Customer data copied from {source_file}")
            else:
                logging.warning("Customer data file not found. Please copy 695328.pkl to customer_data/")
                print(f"Please copy 695328.pkl to: {target_file}")
                print("Source should be from: examples/prediction_driven_simulation/demand_data/695328.pkl")
    
    def run_thesis_experiment(self):
        """
        Run the complete thesis experiment.
        Tests multiple TES capacities and generates results.
        """
        print("="*60)
        print("UNDERGRADUATE THESIS EXPERIMENT")
        print("TES Capacity Impact on District Heating Peak Load")
        print("="*60)
        
        try:
            # Step 1: Load and analyze customer data
            print("\n1. Loading customer data...")
            self.data_manager = SimpleDataManager()
            
            # Get experiment data (use first year for thesis simplicity)
            start_date = pd.Timestamp('2019-10-01')
            end_date = pd.Timestamp('2020-09-30')
            experiment_data = self.data_manager.get_experiment_data(start_date, end_date)
            
            print(f"   ✓ Loaded {len(experiment_data):,} hours of data")
            print(f"   ✓ Date range: {experiment_data.index.min().date()} to {experiment_data.index.max().date()}")
            
            # Step 2: Get baseline analysis
            stats = self.data_manager.get_summary_stats()
            peak_analysis = self.data_manager.get_peak_analysis()
            
            print(f"\n2. Customer Profile Analysis:")
            print(f"   ✓ Average demand: {stats['mean_demand']:.1f} kWh")
            print(f"   ✓ Peak demand: {stats['max_demand']:.1f} kWh")
            print(f"   ✓ Peak threshold (80%): {peak_analysis['peak_threshold_kwh']:.1f} kWh")
            print(f"   ✓ Peak hours: {peak_analysis['peak_hours']} ({peak_analysis['peak_percentage']:.1f}%)")
            
            # Step 3: Get TES capacity suggestions
            tes_capacities = self.data_manager.suggest_tes_capacities()
            print(f"\n3. TES Capacities to Test:")
            print(f"   ✓ {len(tes_capacities)} capacities: {tes_capacities}")
            
            # Step 4: Run TES simulations
            print(f"\n4. Running TES Simulations...")
            
            demand_series = experiment_data['heat_demand_kwh']
            peak_threshold = peak_analysis['peak_threshold_kwh']
            
            for i, capacity in enumerate(tes_capacities):
                print(f"   Testing TES capacity: {capacity:.0f} kWh ({i+1}/{len(tes_capacities)})")
                
                # Create and run TES simulator
                tes = TESSimulator(capacity_kwh=capacity, efficiency=0.95)
                simulation_results = tes.simulate_operation(demand_series, peak_threshold)
                
                # Store results
                experiment_result = {
                    'tes_capacity': capacity,
                    'performance': simulation_results['performance'],
                    'original_demand': simulation_results['original_demand'],
                    'modified_demand': simulation_results['modified_demand'],
                    'tes_soc': simulation_results['tes_soc'],
                    'tes_energy': simulation_results['tes_energy']
                }
                
                self.experiment_results.append(experiment_result)
                
                # Print intermediate results
                perf = simulation_results['performance']
                print(f"      Peak reduction: {perf['peak_reduction_factor']*100:.1f}%")
                print(f"      Energy efficiency: {perf['energy_efficiency']*100:.1f}%")
                print(f"      Capacity utilization: {perf['capacity_utilization']*100:.1f}%")
            
            # Step 5: Analyze results
            print(f"\n5. Analyzing Results...")
            results_df = self.results_analyzer.analyze_experiment_results(self.experiment_results)
            
            # Step 6: Present key findings
            self._present_key_findings(results_df)
            
            print(f"\n6. Results Generated:")
            print(f"   ✓ Raw data: results/experiment_results.csv")
            print(f"   ✓ Visualizations: results/thesis_plots.png")
            print(f"   ✓ Thesis report: results/thesis_report.txt")
            print(f"   ✓ Log file: thesis_experiment.log")
            
            print(f"\n{'='*60}")
            print("THESIS EXPERIMENT COMPLETED SUCCESSFULLY!")
            print(f"{'='*60}")
            
            return results_df
            
        except Exception as e:
            logging.error(f"Experiment failed: {e}")
            print(f"\n❌ Experiment failed: {e}")
            print("Check thesis_experiment.log for details")
            raise
    
    def _present_key_findings(self, results_df):
        """Present key findings to console."""
        print(f"\n🎯 KEY FINDINGS:")
        print("-" * 20)
        
        # Find optimal TES capacity
        optimal_idx = results_df['Peak_Reduction_Factor'].idxmax()
        optimal_capacity = results_df.loc[optimal_idx, 'TES_Capacity_kWh']
        optimal_reduction = results_df.loc[optimal_idx, 'Peak_Reduction_Percent']
        
        print(f"1. OPTIMAL TES CAPACITY: {optimal_capacity:.0f} kWh")
        print(f"   - Peak load reduction: {optimal_reduction:.1f}%")
        print(f"   - Capacity utilization: {results_df.loc[optimal_idx, 'Capacity_Utilization']*100:.1f}%")
        print(f"   - Energy efficiency: {results_df.loc[optimal_idx, 'Energy_Efficiency']*100:.1f}%")
        
        print(f"\n2. PERFORMANCE RANGE:")
        print(f"   - Best reduction: {results_df['Peak_Reduction_Percent'].max():.1f}%")
        print(f"   - Worst reduction: {results_df['Peak_Reduction_Percent'].min():.1f}%")
        print(f"   - Average reduction: {results_df['Peak_Reduction_Percent'].mean():.1f}%")
        
        print(f"\n3. EFFICIENCY METRICS:")
        print(f"   - Average energy efficiency: {results_df['Energy_Efficiency'].mean()*100:.1f}%")
        print(f"   - Average capacity utilization: {results_df['Capacity_Utilization'].mean()*100:.1f}%")

def main():
    """Main function to run the thesis experiment."""
    
    # Check if running as main script
    print("Starting Undergraduate Thesis Experiment...")
    print("Student: [Your Name]")
    print("Project: TES Capacity Impact on District Heating Peak Load")
    print("University: [Your University]")
    print("Date: 2025")
    
    try:
        # Create and run experiment
        experiment = ThesisExperiment()
        results = experiment.run_thesis_experiment()
        
        # Optionally, show some quick stats
        print(f"\nQuick Summary:")
        print(f"- Tested {len(results)} TES capacities")
        print(f"- Best peak reduction: {results['Peak_Reduction_Percent'].max():.1f}%")
        print(f"- Optimal capacity: {results.loc[results['Peak_Reduction_Factor'].idxmax(), 'TES_Capacity_kWh']:.0f} kWh")
        
        return results
        
    except Exception as e:
        print(f"❌ Experiment failed: {e}")
        logging.error(f"Main experiment failed: {e}", exc_info=True)
        return None

if __name__ == "__main__":
    results = main()