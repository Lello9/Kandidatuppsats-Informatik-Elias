#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Results analyzer for undergraduate thesis TES experiments.
Creates visualizations and reports for thesis documentation.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import logging

class ResultsAnalyzer:
    """
    Analyzes and visualizes TES experiment results for thesis.
    """
    
    def __init__(self, results_dir="results"):
        """Initialize results analyzer."""
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(exist_ok=True)
        
    def analyze_experiment_results(self, experiment_results):
        """
        Analyze all experiment results and create thesis outputs.
        
        Args:
            experiment_results (list): List of experiment result dictionaries
        """
        logging.info("Analyzing experiment results...")
        
        # Create results DataFrame
        results_df = self._create_results_dataframe(experiment_results)
        
        # Save raw results
        results_file = self.results_dir / "experiment_results.csv"
        results_df.to_csv(results_file, index=False)
        logging.info(f"Results saved to {results_file}")
        
        # Create visualizations
        self._create_thesis_plots(experiment_results, results_df)
        
        # Create thesis report
        self._create_thesis_report(results_df, experiment_results)
        
        return results_df
    
    def _create_results_dataframe(self, experiment_results):
        """Create summary DataFrame from experiment results."""
        data = []
        
        for result in experiment_results:
            data.append({
                'TES_Capacity_kWh': result['tes_capacity'],
                'Peak_Reduction_Factor': result['performance']['peak_reduction_factor'],
                'Peak_Reduction_Percent': result['performance']['peak_reduction_factor'] * 100,
                'Original_Peak_kWh': result['performance']['original_peak_kwh'],
                'Modified_Peak_kWh': result['performance']['modified_peak_kwh'],
                'Peak_Reduction_kWh': result['performance']['peak_reduction_kwh'],
                'Energy_Efficiency': result['performance']['energy_efficiency'],
                'Total_Charged_kWh': result['performance']['total_charged_kwh'],
                'Total_Discharged_kWh': result['performance']['total_discharged_kwh'],
                'Max_SOC_Percent': result['performance']['max_soc_percent'],
                'Avg_SOC_Percent': result['performance']['avg_soc_percent'],
                'Capacity_Utilization': result['performance']['capacity_utilization'],
                'Charge_Cycles': result['performance']['charge_cycles'],
                'Discharge_Cycles': result['performance']['discharge_cycles']
            })
        
        return pd.DataFrame(data)
    
    def _create_thesis_plots(self, experiment_results, results_df):
        """Create comprehensive plots for thesis documentation."""
        # Set up the plotting style
        plt.style.use('default')
        plt.rcParams['font.size'] = 10
        plt.rcParams['figure.dpi'] = 100
        
        # Create figure with subplots
        fig = plt.figure(figsize=(16, 12))
        
        # Plot 1: Peak Reduction Factor vs TES Capacity
        ax1 = plt.subplot(2, 3, 1)
        ax1.plot(results_df['TES_Capacity_kWh'], results_df['Peak_Reduction_Percent'], 
                'bo-', linewidth=2, markersize=6)
        ax1.set_xlabel('TES Capacity (kWh)')
        ax1.set_ylabel('Peak Reduction (%)')
        ax1.set_title('Peak Load Reduction vs TES Capacity')
        ax1.grid(True, alpha=0.3)
        
        # Find optimal capacity
        optimal_idx = results_df['Peak_Reduction_Factor'].idxmax()
        optimal_capacity = results_df.loc[optimal_idx, 'TES_Capacity_kWh']
        optimal_reduction = results_df.loc[optimal_idx, 'Peak_Reduction_Percent']
        ax1.annotate(f'Optimal: {optimal_capacity:.0f} kWh\n({optimal_reduction:.1f}%)',
                    xy=(optimal_capacity, optimal_reduction),
                    xytext=(optimal_capacity + 50, optimal_reduction + 1),
                    arrowprops=dict(arrowstyle='->', color='red'),
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))
        
        # Plot 2: Capacity Utilization vs TES Capacity
        ax2 = plt.subplot(2, 3, 2)
        ax2.plot(results_df['TES_Capacity_kWh'], results_df['Capacity_Utilization'] * 100,
                'go-', linewidth=2, markersize=6)
        ax2.set_xlabel('TES Capacity (kWh)')
        ax2.set_ylabel('Capacity Utilization (%)')
        ax2.set_title('TES Capacity Utilization')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Energy Efficiency vs TES Capacity
        ax3 = plt.subplot(2, 3, 3)
        ax3.plot(results_df['TES_Capacity_kWh'], results_df['Energy_Efficiency'] * 100,
                'ro-', linewidth=2, markersize=6)
        ax3.set_xlabel('TES Capacity (kWh)')
        ax3.set_ylabel('Energy Efficiency (%)')
        ax3.set_title('TES Energy Efficiency')
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: Sample demand profiles (with and without TES)
        ax4 = plt.subplot(2, 3, 4)
        # Use results from optimal TES capacity
        optimal_result = experiment_results[optimal_idx]
        sample_period = slice(0, 168)  # First week
        
        time_hours = range(168)
        original_demand = optimal_result['original_demand'].iloc[sample_period]
        modified_demand = optimal_result['modified_demand'].iloc[sample_period]
        
        ax4.plot(time_hours, original_demand, 'b-', label='Without TES', alpha=0.7)
        ax4.plot(time_hours, modified_demand, 'r-', label='With TES', alpha=0.7)
        ax4.set_xlabel('Time (hours)')
        ax4.set_ylabel('Heat Demand (kWh)')
        ax4.set_title('Sample Week: Demand Profiles')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        # Plot 5: TES State of Charge
        ax5 = plt.subplot(2, 3, 5)
        tes_soc = optimal_result['tes_soc'].iloc[sample_period]
        ax5.plot(time_hours, tes_soc, 'g-', linewidth=2)
        ax5.fill_between(time_hours, tes_soc, alpha=0.3, color='green')
        ax5.set_xlabel('Time (hours)')
        ax5.set_ylabel('State of Charge (%)')
        ax5.set_title(f'TES Operation ({optimal_capacity:.0f} kWh)')
        ax5.grid(True, alpha=0.3)
        
        # Plot 6: Cost-Benefit Analysis (simplified)
        ax6 = plt.subplot(2, 3, 6)
        # Simple cost-benefit: assume cost proportional to capacity
        relative_cost = results_df['TES_Capacity_kWh'] / results_df['TES_Capacity_kWh'].min()
        benefit_score = results_df['Peak_Reduction_Factor'] * results_df['Capacity_Utilization']
        
        ax6.scatter(relative_cost, benefit_score, c=results_df['TES_Capacity_kWh'], 
                   s=100, cmap='viridis', alpha=0.7)
        ax6.set_xlabel('Relative Cost')
        ax6.set_ylabel('Benefit Score')
        ax6.set_title('Cost-Benefit Analysis')
        ax6.grid(True, alpha=0.3)
        
        # Add colorbar
        cbar = plt.colorbar(ax6.scatter(relative_cost, benefit_score, c=results_df['TES_Capacity_kWh'], 
                                       s=100, cmap='viridis', alpha=0.7), ax=ax6)
        cbar.set_label('TES Capacity (kWh)')
        
        plt.tight_layout()
        
        # Save plot
        plot_file = self.results_dir / "thesis_plots.png"
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        logging.info(f"Plots saved to {plot_file}")
        
        plt.show()
        
        return fig
    
    def _create_thesis_report(self, results_df, experiment_results):
        """Create comprehensive thesis report."""
        report_file = self.results_dir / "thesis_report.txt"
        
        with open(report_file, 'w') as f:
            f.write("UNDERGRADUATE THESIS EXPERIMENT RESULTS\n")
            f.write("="*50 + "\n\n")
            
            f.write("RESEARCH QUESTION:\n")
            f.write("How does TES capacity size impact peak load reduction effectiveness in district heating systems?\n\n")
            
            f.write("EXPERIMENT OVERVIEW:\n")
            f.write(f"- Number of TES capacities tested: {len(results_df)}\n")
            f.write(f"- Capacity range: {results_df['TES_Capacity_kWh'].min():.0f} - {results_df['TES_Capacity_kWh'].max():.0f} kWh\n")
            f.write(f"- Simulation period: {len(experiment_results[0]['original_demand'])} hours\n\n")
            
            # Key findings
            f.write("KEY FINDINGS:\n")
            f.write("-" * 20 + "\n")
            
            optimal_idx = results_df['Peak_Reduction_Factor'].idxmax()
            optimal_capacity = results_df.loc[optimal_idx, 'TES_Capacity_kWh']
            optimal_reduction = results_df.loc[optimal_idx, 'Peak_Reduction_Percent']
            
            f.write(f"1. OPTIMAL TES CAPACITY: {optimal_capacity:.0f} kWh\n")
            f.write(f"   - Achieves {optimal_reduction:.1f}% peak load reduction\n")
            f.write(f"   - Capacity utilization: {results_df.loc[optimal_idx, 'Capacity_Utilization']*100:.1f}%\n")
            f.write(f"   - Energy efficiency: {results_df.loc[optimal_idx, 'Energy_Efficiency']*100:.1f}%\n\n")
            
            f.write(f"2. PEAK REDUCTION PERFORMANCE:\n")
            f.write(f"   - Maximum reduction achieved: {results_df['Peak_Reduction_Percent'].max():.1f}%\n")
            f.write(f"   - Minimum reduction achieved: {results_df['Peak_Reduction_Percent'].min():.1f}%\n")
            f.write(f"   - Average reduction across all capacities: {results_df['Peak_Reduction_Percent'].mean():.1f}%\n\n")
            
            f.write(f"3. EFFICIENCY ANALYSIS:\n")
            f.write(f"   - Average energy efficiency: {results_df['Energy_Efficiency'].mean()*100:.1f}%\n")
            f.write(f"   - Average capacity utilization: {results_df['Capacity_Utilization'].mean()*100:.1f}%\n\n")
            
            # Detailed results table
            f.write("DETAILED RESULTS TABLE:\n")
            f.write("-" * 25 + "\n")
            f.write("TES_Cap(kWh) | Peak_Red(%) | Efficiency(%) | Utilization(%)\n")
            f.write("-" * 60 + "\n")
            
            for _, row in results_df.iterrows():
                f.write(f"{row['TES_Capacity_kWh']:10.0f} | "
                       f"{row['Peak_Reduction_Percent']:9.1f} | "
                       f"{row['Energy_Efficiency']*100:11.1f} | "
                       f"{row['Capacity_Utilization']*100:12.1f}\n")
            
            f.write("\n")
            
            # Conclusions
            f.write("CONCLUSIONS:\n")
            f.write("-" * 15 + "\n")
            f.write(f"1. TES systems can effectively reduce peak loads in district heating networks\n")
            f.write(f"2. Optimal capacity for this customer is {optimal_capacity:.0f} kWh\n")
            f.write(f"3. Diminishing returns observed beyond {optimal_capacity:.0f} kWh capacity\n")
            f.write(f"4. System efficiency remains high ({results_df['Energy_Efficiency'].mean()*100:.0f}%) across all capacities\n\n")
            
            f.write("RECOMMENDATIONS:\n")
            f.write("-" * 18 + "\n")
            f.write(f"1. Install TES capacity of {optimal_capacity:.0f} kWh for this customer profile\n")
            f.write(f"2. Expected peak load reduction: {optimal_reduction:.1f}%\n")
            f.write(f"3. Monitor capacity utilization to optimize control strategy\n")
            f.write(f"4. Consider economic factors in final sizing decision\n\n")
            
            f.write("THESIS CONTRIBUTION:\n")
            f.write("-" * 21 + "\n")
            f.write("This study provides practical insights for sizing customer-side thermal energy\n")
            f.write("storage in district heating systems, demonstrating that appropriately sized TES\n")
            f.write("can achieve significant peak load reduction while maintaining high efficiency.\n")
        
        logging.info(f"Thesis report saved to {report_file}")

# Test function
if __name__ == "__main__":
    print("Testing ResultsAnalyzer...")
    
    # Create dummy results for testing
    dummy_results = []
    for capacity in [50, 100, 150, 200]:
        dummy_results.append({
            'tes_capacity': capacity,
            'performance': {
                'peak_reduction_factor': 0.1 + (capacity / 1000),
                'original_peak_kwh': 100,
                'modified_peak_kwh': 90 - (capacity / 100),
                'peak_reduction_kwh': 10 + (capacity / 100),
                'energy_efficiency': 0.95,
                'total_charged_kwh': capacity * 2,
                'total_discharged_kwh': capacity * 1.8,
                'max_soc_percent': 85,
                'avg_soc_percent': 45,
                'capacity_utilization': 0.8,
                'charge_cycles': 50,
                'discharge_cycles': 45
            },
            'original_demand': pd.Series([10, 20, 30] * 56),
            'modified_demand': pd.Series([8, 18, 25] * 56),
            'tes_soc': pd.Series([0, 50, 80] * 56)
        })
    
    analyzer = ResultsAnalyzer("test_results")
    results_df = analyzer.analyze_experiment_results(dummy_results)
    
    print(f"✓ Results analysis completed")
    print(f"✓ Results saved to test_results/")