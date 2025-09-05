#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Experiment Framework for TES Capacity Research
Designed for systematic experimental design and execution.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime
import logging

class ExperimentFramework:
    """
    Framework for designing and running TES capacity experiments.
    """
    
    def __init__(self, project_dir=None):
        """Initialize experiment framework."""
        self.project_dir = Path(project_dir) if project_dir else Path(__file__).parent
        self.experiments_dir = self.project_dir / "experiments"
        self.data_dir = self.project_dir / "customer_data"
        self.results_dir = self.project_dir / "results"
        
        # Create directories
        self.experiments_dir.mkdir(exist_ok=True)
        self.results_dir.mkdir(exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        
    def create_experiment_config(self, experiment_name, description=""):
        """
        Create a new experiment configuration.
        
        Args:
            experiment_name (str): Name of the experiment
            description (str): Description of the experiment
            
        Returns:
            dict: Experiment configuration template
        """
        
        config = {
            "experiment_info": {
                "name": experiment_name,
                "description": description,
                "created": datetime.now().isoformat(),
                "status": "configured"
            },
            "data_config": {
                "data_source": "695328.pkl",  # Real customer data
                "fallback_to_synthetic": True,
                "analysis_period": {
                    "start_date": "2020-01-01",
                    "end_date": "2020-12-31"
                }
            },
            "tes_config": {
                "capacities_kwh": [60, 120, 180, 240, 300, 480, 720],  # Range to test
                "efficiency": 0.95,
                "max_charge_rate_percent": 10,  # % of capacity per hour
                "max_discharge_rate_percent": 20,
                "control_strategy": "simple_threshold"
            },
            "control_parameters": {
                "charge_threshold_factor": 0.7,  # Charge below 70% of peak
                "discharge_threshold_factor": 1.0,  # Discharge above peak
                "peak_definition": "80th_percentile"
            },
            "analysis_config": {
                "metrics": [
                    "peak_reduction_factor",
                    "energy_efficiency", 
                    "capacity_utilization",
                    "total_energy_shifted"
                ],
                "generate_plots": True,
                "save_detailed_timeseries": False
            },
            "output_config": {
                "save_csv": True,
                "save_report": True,
                "save_plots": True,
                "output_prefix": experiment_name
            }
        }
        
        # Save configuration
        config_file = self.experiments_dir / f"{experiment_name}_config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        logging.info(f"Created experiment config: {config_file}")
        return config
    
    def list_experiments(self):
        """List all configured experiments."""
        
        configs = list(self.experiments_dir.glob("*_config.json"))
        
        if not configs:
            print("No experiments configured yet.")
            return []
        
        experiments = []
        print("📋 CONFIGURED EXPERIMENTS:")
        print("-" * 50)
        
        for config_file in configs:
            try:
                with open(config_file) as f:
                    config = json.load(f)
                
                name = config["experiment_info"]["name"]
                description = config["experiment_info"]["description"]
                status = config["experiment_info"]["status"]
                
                print(f"• {name} ({status})")
                if description:
                    print(f"  Description: {description}")
                
                experiments.append({
                    "name": name,
                    "config_file": config_file,
                    "status": status
                })
                
            except Exception as e:
                logging.warning(f"Could not read config {config_file}: {e}")
        
        return experiments
    
    def run_experiment(self, experiment_name):
        """
        Run a configured experiment.
        
        Args:
            experiment_name (str): Name of experiment to run
            
        Returns:
            dict: Experiment results
        """
        
        config_file = self.experiments_dir / f"{experiment_name}_config.json"
        
        if not config_file.exists():
            raise ValueError(f"Experiment config not found: {config_file}")
        
        # Load configuration
        with open(config_file) as f:
            config = json.load(f)
        
        logging.info(f"Running experiment: {experiment_name}")
        
        # Update status
        config["experiment_info"]["status"] = "running"
        config["experiment_info"]["run_started"] = datetime.now().isoformat()
        
        try:
            # Load data
            data = self._load_experiment_data(config)
            
            # Run TES simulations
            results = self._run_tes_simulations(data, config)
            
            # Analyze results
            analysis = self._analyze_results(results, config)
            
            # Save outputs
            self._save_experiment_outputs(analysis, config)
            
            # Update status
            config["experiment_info"]["status"] = "completed"
            config["experiment_info"]["run_completed"] = datetime.now().isoformat()
            
            logging.info(f"Experiment completed: {experiment_name}")
            
            return analysis
            
        except Exception as e:
            config["experiment_info"]["status"] = "failed"
            config["experiment_info"]["error"] = str(e)
            logging.error(f"Experiment failed: {e}")
            raise
        
        finally:
            # Save updated config
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
    
    def _load_experiment_data(self, config):
        """Load data for experiment."""
        
        data_config = config["data_config"]
        data_file = self.data_dir / data_config["data_source"]
        
        if data_file.exists():
            logging.info(f"Loading real customer data: {data_file}")
            df = pd.read_pickle(data_file)
            demand_series = df['kwh'] if 'kwh' in df.columns else df['mwh'] * 1000
        elif data_config["fallback_to_synthetic"]:
            logging.info("Real data not found, creating synthetic data")
            demand_series = self._create_synthetic_data(config)
        else:
            raise FileNotFoundError(f"Data file not found: {data_file}")
        
        # Filter by analysis period
        start_date = pd.Timestamp(data_config["analysis_period"]["start_date"])
        end_date = pd.Timestamp(data_config["analysis_period"]["end_date"])
        
        if demand_series.index.min() <= start_date and demand_series.index.max() >= end_date:
            mask = (demand_series.index >= start_date) & (demand_series.index <= end_date)
            demand_series = demand_series.loc[mask]
        
        return demand_series
    
    def _create_synthetic_data(self, config):
        """Create synthetic customer data for experiments."""
        
        period = config["data_config"]["analysis_period"]
        dates = pd.date_range(period["start_date"], period["end_date"], freq='h')
        
        # Generate realistic demand pattern
        demand_data = []
        base_demand = 30  # kWh base
        
        for dt in dates:
            # Daily pattern
            hour_factor = 0.7 + 0.5 * (1 + np.sin((dt.hour - 6) * np.pi / 12))
            
            # Seasonal pattern  
            if dt.month in [12, 1, 2]:  # Winter
                season_factor = 1.5
            elif dt.month in [3, 4, 11]:  # Transition
                season_factor = 1.2
            else:  # Summer
                season_factor = 0.8
            
            # Random variation
            noise = np.random.normal(1.0, 0.2)
            
            demand = base_demand * hour_factor * season_factor * noise
            demand_data.append(max(5, demand))
        
        return pd.Series(demand_data, index=dates)
    
    def _run_tes_simulations(self, demand_data, config):
        """Run TES simulations for all capacities."""
        
        tes_config = config["tes_config"]
        control_params = config["control_parameters"]
        
        # Calculate peak threshold
        if control_params["peak_definition"] == "80th_percentile":
            peak_threshold = demand_data.quantile(0.8)
        else:
            peak_threshold = demand_data.quantile(0.9)
        
        results = []
        
        for capacity in tes_config["capacities_kwh"]:
            logging.info(f"Simulating TES capacity: {capacity} kWh")
            
            # Run simulation
            sim_result = self._simulate_tes_operation(
                demand_data, capacity, peak_threshold, tes_config, control_params
            )
            
            sim_result["tes_capacity_kwh"] = capacity
            results.append(sim_result)
        
        return results
    
    def _simulate_tes_operation(self, demand, capacity, peak_threshold, tes_config, control_params):
        """Simulate TES operation for given capacity."""
        
        # Convert to numpy for performance
        original_demand = demand.values.copy()
        modified_demand = demand.values.copy()
        
        tes_energy = 0.0
        efficiency = tes_config["efficiency"]
        
        # Control thresholds
        charge_threshold = peak_threshold * control_params["charge_threshold_factor"]
        discharge_threshold = peak_threshold * control_params["discharge_threshold_factor"]
        
        # Rate limits
        max_charge_rate = capacity * (tes_config["max_charge_rate_percent"] / 100)
        max_discharge_rate = capacity * (tes_config["max_discharge_rate_percent"] / 100)
        
        # Statistics
        total_charged = 0.0
        total_discharged = 0.0
        tes_energy_series = []
        
        for i in range(len(demand)):
            current_demand = original_demand[i]
            
            # Charging logic
            if current_demand < charge_threshold:
                available_power = charge_threshold - current_demand
                charge_amount = min(available_power, max_charge_rate)
                
                if (tes_energy + charge_amount * efficiency) <= capacity:
                    actual_charge = charge_amount * efficiency
                    tes_energy += actual_charge
                    modified_demand[i] += charge_amount
                    total_charged += actual_charge
            
            # Discharging logic
            elif current_demand > discharge_threshold:
                excess_demand = current_demand - discharge_threshold
                discharge_amount = min(excess_demand, max_discharge_rate, tes_energy)
                
                if discharge_amount > 0:
                    tes_energy -= discharge_amount
                    modified_demand[i] -= discharge_amount
                    total_discharged += discharge_amount
            
            tes_energy_series.append(tes_energy)
        
        # Calculate performance metrics
        original_peak = original_demand.max()
        modified_peak = modified_demand.max()
        peak_reduction_factor = (original_peak - modified_peak) / original_peak if original_peak > 0 else 0
        energy_efficiency = total_discharged / total_charged if total_charged > 0 else 0
        max_soc = max(tes_energy_series) / capacity if capacity > 0 else 0
        
        return {
            "original_peak_kwh": original_peak,
            "modified_peak_kwh": modified_peak,
            "peak_reduction_factor": peak_reduction_factor,
            "peak_reduction_percent": peak_reduction_factor * 100,
            "energy_efficiency": energy_efficiency,
            "total_charged_kwh": total_charged,
            "total_discharged_kwh": total_discharged,
            "max_capacity_utilization": max_soc,
            "modified_demand_series": pd.Series(modified_demand, index=demand.index) if isinstance(demand, pd.Series) else None
        }
    
    def _analyze_results(self, results, config):
        """Analyze experiment results."""
        
        # Create results DataFrame
        results_df = pd.DataFrame([
            {
                "TES_Capacity_kWh": r["tes_capacity_kwh"],
                "Peak_Reduction_Factor": r["peak_reduction_factor"], 
                "Peak_Reduction_Percent": r["peak_reduction_percent"],
                "Original_Peak_kWh": r["original_peak_kwh"],
                "Modified_Peak_kWh": r["modified_peak_kwh"],
                "Energy_Efficiency": r["energy_efficiency"],
                "Total_Charged_kWh": r["total_charged_kwh"],
                "Total_Discharged_kWh": r["total_discharged_kwh"],
                "Max_Capacity_Utilization": r["max_capacity_utilization"]
            }
            for r in results
        ])
        
        # Find optimal configuration
        optimal_idx = results_df["Peak_Reduction_Factor"].idxmax()
        optimal_config = results_df.loc[optimal_idx]
        
        analysis = {
            "results_summary": results_df,
            "optimal_configuration": {
                "capacity_kwh": optimal_config["TES_Capacity_kWh"],
                "peak_reduction_percent": optimal_config["Peak_Reduction_Percent"],
                "energy_efficiency": optimal_config["Energy_Efficiency"],
                "capacity_utilization": optimal_config["Max_Capacity_Utilization"]
            },
            "key_findings": {
                "best_peak_reduction": results_df["Peak_Reduction_Percent"].max(),
                "worst_peak_reduction": results_df["Peak_Reduction_Percent"].min(),
                "average_peak_reduction": results_df["Peak_Reduction_Percent"].mean(),
                "average_efficiency": results_df["Energy_Efficiency"].mean()
            }
        }
        
        return analysis
    
    def _save_experiment_outputs(self, analysis, config):
        """Save experiment outputs."""
        
        experiment_name = config["experiment_info"]["name"]
        output_config = config["output_config"]
        
        if output_config["save_csv"]:
            csv_file = self.results_dir / f"{experiment_name}_results.csv"
            analysis["results_summary"].to_csv(csv_file, index=False)
            logging.info(f"Saved CSV results: {csv_file}")
        
        if output_config["save_report"]:
            report_file = self.results_dir / f"{experiment_name}_report.txt"
            self._generate_experiment_report(analysis, config, report_file)
            logging.info(f"Saved report: {report_file}")

    def _generate_experiment_report(self, analysis, config, report_file):
        """Generate experiment report."""
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("THESIS EXPERIMENT RESULTS\n")
            f.write("=" * 50 + "\n\n")
            
            # Experiment info
            exp_info = config["experiment_info"]
            f.write(f"Experiment: {exp_info['name']}\n")
            f.write(f"Description: {exp_info['description']}\n")
            f.write(f"Run Date: {exp_info.get('run_started', 'N/A')}\n\n")
            
            # Configuration summary
            f.write("Configuration Summary:\n")
            f.write(f"- TES capacities tested: {len(config['tes_config']['capacities_kwh'])}\n")
            f.write(f"- TES efficiency: {config['tes_config']['efficiency']}\n")
            f.write(f"- Control strategy: {config['tes_config']['control_strategy']}\n\n")
            
            # Key findings
            optimal = analysis["optimal_configuration"]
            findings = analysis["key_findings"]
            
            f.write("Key Findings:\n")
            f.write(f"- Optimal TES capacity: {optimal['capacity_kwh']:.0f} kWh\n")
            f.write(f"- Peak reduction achieved: {optimal['peak_reduction_percent']:.1f}%\n")
            f.write(f"- Energy efficiency: {optimal['energy_efficiency']*100:.1f}%\n")
            f.write(f"- Capacity utilization: {optimal['capacity_utilization']*100:.1f}%\n\n")
            
            f.write("Performance Range:\n")
            f.write(f"- Best peak reduction: {findings['best_peak_reduction']:.1f}%\n")
            f.write(f"- Worst peak reduction: {findings['worst_peak_reduction']:.1f}%\n")
            f.write(f"- Average peak reduction: {findings['average_peak_reduction']:.1f}%\n")
            f.write(f"- Average efficiency: {findings['average_efficiency']*100:.1f}%\n\n")
            
            # Detailed results table
            f.write("Detailed Results:\n")
            f.write("-" * 80 + "\n")
            f.write("Capacity(kWh) | Peak_Reduction(%) | Efficiency(%) | Utilization(%)\n")
            f.write("-" * 80 + "\n")
            
            for _, row in analysis["results_summary"].iterrows():
                f.write(f"{row['TES_Capacity_kWh']:11.0f} | "
                       f"{row['Peak_Reduction_Percent']:15.1f} | "
                       f"{row['Energy_Efficiency']*100:11.1f} | "
                       f"{row['Max_Capacity_Utilization']*100:12.1f}\n")

# Test and example usage
if __name__ == "__main__":
    
    print("🧪 EXPERIMENT FRAMEWORK TEST")
    print("=" * 50)
    
    # Create framework
    framework = ExperimentFramework()
    
    # Create example experiment
    config = framework.create_experiment_config(
        "baseline_tes_analysis",
        "Baseline analysis of TES capacity impact on peak load reduction"
    )
    
    print("✓ Created example experiment configuration")
    
    # List experiments
    experiments = framework.list_experiments()
    
    print(f"✓ Framework ready with {len(experiments)} configured experiments")