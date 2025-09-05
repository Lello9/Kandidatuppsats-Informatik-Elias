#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simple TES (Thermal Energy Storage) Simulator for undergraduate thesis.
Implements basic charge/discharge logic for peak load reduction analysis.
"""

import pandas as pd
import numpy as np
import logging

class TESSimulator:
    """
    Simple TES simulator for thesis experiments.
    Models a hot water thermal energy storage tank with basic control logic.
    """
    
    def __init__(self, capacity_kwh, efficiency=0.95):
        """
        Initialize TES simulator.
        
        Args:
            capacity_kwh (float): TES capacity in kWh
            efficiency (float): Round-trip efficiency (default 0.95)
        """
        self.capacity_kwh = capacity_kwh
        self.efficiency = efficiency
        self.current_energy_kwh = 0.0
        
        # Simple control parameters
        self.charge_threshold_low = 0.7   # Charge when demand < 70% of peak threshold
        self.discharge_threshold_high = 1.2  # Discharge when demand > 120% of peak threshold
        
        # Statistics tracking
        self.total_charged = 0.0
        self.total_discharged = 0.0
        self.charge_cycles = 0
        self.discharge_cycles = 0
        
    def reset(self):
        """Reset TES to empty state."""
        self.current_energy_kwh = 0.0
        self.total_charged = 0.0
        self.total_discharged = 0.0
        self.charge_cycles = 0
        self.discharge_cycles = 0
    
    def can_charge(self, charge_amount_kwh):
        """Check if TES can accept charge amount."""
        return (self.current_energy_kwh + charge_amount_kwh) <= self.capacity_kwh
    
    def can_discharge(self, discharge_amount_kwh):
        """Check if TES can provide discharge amount."""
        return self.current_energy_kwh >= discharge_amount_kwh
    
    def charge(self, charge_amount_kwh):
        """
        Charge the TES with energy.
        
        Args:
            charge_amount_kwh (float): Energy to charge in kWh
            
        Returns:
            float: Actually charged energy (considering efficiency and capacity limits)
        """
        # Apply efficiency and capacity limits
        max_charge = self.capacity_kwh - self.current_energy_kwh
        actual_charge = min(charge_amount_kwh * self.efficiency, max_charge)
        
        if actual_charge > 0:
            self.current_energy_kwh += actual_charge
            self.total_charged += actual_charge
            self.charge_cycles += 1
            
        return actual_charge
    
    def discharge(self, discharge_amount_kwh):
        """
        Discharge energy from TES.
        
        Args:
            discharge_amount_kwh (float): Energy to discharge in kWh
            
        Returns:
            float: Actually discharged energy (considering availability)
        """
        actual_discharge = min(discharge_amount_kwh, self.current_energy_kwh)
        
        if actual_discharge > 0:
            self.current_energy_kwh -= actual_discharge
            self.total_discharged += actual_discharge
            self.discharge_cycles += 1
            
        return actual_discharge
    
    def get_state_of_charge(self):
        """Get current state of charge as percentage."""
        return (self.current_energy_kwh / self.capacity_kwh) * 100 if self.capacity_kwh > 0 else 0
    
    def simulate_operation(self, demand_data, peak_threshold_kwh):
        """
        Simulate TES operation over a period.
        
        Args:
            demand_data (pd.Series): Hourly heat demand data
            peak_threshold_kwh (float): Peak demand threshold for control logic
            
        Returns:
            dict: Simulation results including modified demand and TES statistics
        """
        self.reset()
        
        # Convert to numpy arrays for easier manipulation
        original_demand = demand_data.values.copy()
        modified_demand = demand_data.values.copy().astype(float)
        
        # Results storage
        results = {
            'original_demand': demand_data.copy(),
            'modified_demand': pd.Series(modified_demand, index=demand_data.index),
            'tes_energy': [],
            'tes_soc': [],
            'charge_events': [],
            'discharge_events': []
        }
        
        logging.info(f"Simulating TES operation (Capacity: {self.capacity_kwh:.0f} kWh)")
        
        for i, (timestamp, demand) in enumerate(demand_data.items()):
            charge_amount = 0
            discharge_amount = 0
            
            # Simple control logic
            if demand < (peak_threshold_kwh * self.charge_threshold_low):
                # Low demand period - try to charge TES
                available_power = (peak_threshold_kwh * self.charge_threshold_low) - demand
                charge_amount = min(available_power, self.capacity_kwh * 0.1)  # Max 10% of capacity per hour
                
                if self.can_charge(charge_amount):
                    actual_charge = self.charge(charge_amount)
                    modified_demand[i] += actual_charge
                    results['charge_events'].append((timestamp, actual_charge))
                    
            elif demand > (peak_threshold_kwh * self.discharge_threshold_high):
                # High demand period - try to discharge TES
                excess_demand = demand - (peak_threshold_kwh * self.discharge_threshold_high)
                discharge_amount = min(excess_demand, self.capacity_kwh * 0.2)  # Max 20% of capacity per hour
                
                if self.can_discharge(discharge_amount):
                    actual_discharge = self.discharge(discharge_amount)
                    modified_demand[i] -= actual_discharge
                    results['discharge_events'].append((timestamp, actual_discharge))
            
            # Record TES state
            results['tes_energy'].append(self.current_energy_kwh)
            results['tes_soc'].append(self.get_state_of_charge())
        
        # Update modified demand series
        results['modified_demand'] = pd.Series(modified_demand, index=demand_data.index)
        
        # Convert lists to series for easier analysis
        results['tes_energy'] = pd.Series(results['tes_energy'], index=demand_data.index)
        results['tes_soc'] = pd.Series(results['tes_soc'], index=demand_data.index)
        
        # Calculate performance metrics
        results['performance'] = self._calculate_performance_metrics(results)
        
        return results
    
    def _calculate_performance_metrics(self, results):
        """Calculate TES performance metrics for thesis analysis."""
        original_demand = results['original_demand']
        modified_demand = results['modified_demand']
        
        # Peak Load Reduction Factor
        original_peak = original_demand.max()
        modified_peak = modified_demand.max()
        peak_reduction_factor = (original_peak - modified_peak) / original_peak if original_peak > 0 else 0
        
        # Energy efficiency
        energy_efficiency = (self.total_discharged / self.total_charged) if self.total_charged > 0 else 0
        
        # Capacity utilization
        if len(results['tes_soc']) > 0:
            max_soc = max(results['tes_soc'])
            avg_soc = np.mean(results['tes_soc'])
        else:
            max_soc = 0
            avg_soc = 0
        
        # Peak shaving events - count hours where demand was reduced
        peak_shaving_hours = 0
        if len(modified_demand) > 0 and len(original_demand) > 0:
            try:
                for i in range(len(modified_demand)):
                    if modified_demand.iloc[i] < original_demand.iloc[i]:
                        peak_shaving_hours += 1
            except:
                # Fallback if indexing fails
                orig_values = original_demand.values
                mod_values = modified_demand.values
                peak_shaving_hours = sum(1 for i in range(len(mod_values)) if mod_values[i] < orig_values[i])
        
        return {
            'peak_reduction_factor': peak_reduction_factor,
            'original_peak_kwh': original_peak,
            'modified_peak_kwh': modified_peak,
            'peak_reduction_kwh': original_peak - modified_peak,
            'energy_efficiency': energy_efficiency,
            'total_charged_kwh': self.total_charged,
            'total_discharged_kwh': self.total_discharged,
            'max_soc_percent': max_soc,
            'avg_soc_percent': avg_soc,
            'charge_cycles': self.charge_cycles,
            'discharge_cycles': self.discharge_cycles,
            'capacity_utilization': max_soc / 100 if max_soc > 0 else 0,
            'peak_shaving_hours': peak_shaving_hours
        }

# Test function
if __name__ == "__main__":
    print("Testing TESSimulator...")
    
    # Create test data
    test_demand = pd.Series([10, 15, 25, 35, 45, 55, 45, 35, 25, 15, 10, 8] * 7,
                           index=pd.date_range('2023-01-01', periods=84, freq='h'))
    
    # Test TES simulator
    tes = TESSimulator(capacity_kwh=100)
    results = tes.simulate_operation(test_demand, peak_threshold_kwh=30)
    
    print(f"✓ TES simulation completed")
    print(f"✓ Peak reduction factor: {results['performance']['peak_reduction_factor']:.3f}")
    print(f"✓ Original peak: {results['performance']['original_peak_kwh']:.1f} kWh")
    print(f"✓ Modified peak: {results['performance']['modified_peak_kwh']:.1f} kWh")