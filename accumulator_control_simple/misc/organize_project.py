#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Final project organization and cleanup.
Creates the clean, professional thesis project structure.
"""

import os
import shutil
from pathlib import Path

def organize_thesis_project():
    """Organize the final thesis project structure."""
    
    print("🎯 FINAL PROJECT ORGANIZATION")
    print("=" * 50)
    
    project_dir = Path(__file__).parent
    
    # Step 1: Remove temporary and test files
    print("\n1️⃣ Removing temporary files...")
    
    cleanup_files = [
        "simple_test.py",
        "test_project.py", 
        "debug_tes.py",
        "check_requirements.py",
        "setup_project.py",
        "run_thesis_project.py",
        "minimal_experiment.py",
        "run_thesis.bat",
        "thesis_experiment.py",
        "cleanup_project.py",  # This script itself
        "QUICK_START.md"  # Will be replaced
    ]
    
    for file_name in cleanup_files:
        file_path = project_dir / file_name
        if file_path.exists():
            try:
                file_path.unlink()
                print(f"   ✓ Removed: {file_name}")
            except Exception as e:
                print(f"   ❌ Could not remove {file_name}: {e}")
    
    # Step 2: Clean up directories
    print("\n2️⃣ Cleaning directories...")
    
    cleanup_dirs = ["test_results", "__pycache__"]
    for dir_name in cleanup_dirs:
        dir_path = project_dir / dir_name
        if dir_path.exists():
            try:
                shutil.rmtree(dir_path)
                print(f"   ✓ Removed directory: {dir_name}")
            except Exception as e:
                print(f"   ❌ Could not remove {dir_name}: {e}")
    
    # Step 3: Clean customer_data folder
    print("\n3️⃣ Cleaning customer data...")
    
    customer_data_dir = project_dir / "customer_data"
    if customer_data_dir.exists():
        test_files = [f for f in customer_data_dir.glob("test_*.pkl")]
        for test_file in test_files:
            try:
                test_file.unlink()
                print(f"   ✓ Removed test data: {test_file.name}")
            except Exception as e:
                print(f"   ❌ Could not remove {test_file.name}: {e}")
    
    # Step 4: Clean results folder
    print("\n4️⃣ Cleaning results...")
    
    results_dir = project_dir / "results"
    if results_dir.exists():
        # Remove old results but keep the directory
        for result_file in results_dir.glob("*"):
            if result_file.is_file():
                try:
                    result_file.unlink()
                    print(f"   ✓ Removed old result: {result_file.name}")
                except Exception as e:
                    print(f"   ❌ Could not remove {result_file.name}: {e}")
    
    # Step 5: Create clean directory structure
    print("\n5️⃣ Creating clean structure...")
    
    essential_dirs = [
        "customer_data",
        "results", 
        "experiments",
        "experiments/configs",
        "experiments/output"
    ]
    
    for dir_name in essential_dirs:
        dir_path = project_dir / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"   ✓ Ensured directory: {dir_name}")
    
    # Step 6: Replace QUICK_START with clean version
    print("\n6️⃣ Updating documentation...")
    
    old_quick_start = project_dir / "QUICK_START.md"
    new_quick_start = project_dir / "QUICK_START_CLEAN.md"
    
    if old_quick_start.exists():
        old_quick_start.unlink()
    
    if new_quick_start.exists():
        new_quick_start.rename(old_quick_start)
        print("   ✓ Updated QUICK_START.md")
    
    # Step 7: Create clean README if needed
    readme_path = project_dir / "README.md"
    if not readme_path.exists():
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write("""# TES Capacity Impact on District Heating Peak Load

## Undergraduate Thesis Project

### Quick Start
```bash
python direct_experiment.py
```

### Project Structure
- `direct_experiment.py` - Main experiment runner
- `experiment_framework.py` - Advanced experiment framework
- `data_manager_simple.py` - Data preprocessing
- `tes_simulator.py` - TES simulation engine
- `results_analyzer.py` - Results analysis tools

See `QUICK_START.md` for detailed instructions.
""")
        print("   ✓ Created clean README.md")
    
    # Step 8: Create project info file
    print("\n7️⃣ Creating project documentation...")
    
    project_info = {
        "name": "TES Capacity Impact Study",
        "type": "Undergraduate Thesis Project", 
        "research_question": "How does TES capacity size impact peak load reduction effectiveness in district heating systems?",
        "main_files": [
            "direct_experiment.py - Quick experiment runner",
            "experiment_framework.py - Advanced experiment framework",
            "data_manager_simple.py - Data preprocessing module",
            "tes_simulator.py - TES simulation engine",
            "results_analyzer.py - Analysis and visualization tools"
        ],
        "data_requirements": [
            "Place 695328.pkl in customer_data/ (optional)",
            "Synthetic data will be created if real data unavailable"
        ],
        "expected_outputs": [
            "CSV data files with quantitative results",
            "Written reports with key findings",
            "Optimal TES capacity recommendations"
        ]
    }
    
    info_file = project_dir / "PROJECT_INFO.json"
    import json
    with open(info_file, 'w') as f:
        json.dump(project_info, f, indent=2)
    print("   ✓ Created PROJECT_INFO.json")
    
    # Step 9: Final cleanup
    print("\n8️⃣ Final cleanup...")
    
    # Remove any remaining log files
    for log_file in project_dir.glob("*.log"):
        try:
            log_file.unlink()
            print(f"   ✓ Removed log: {log_file.name}")
        except:
            pass
    
    # Remove any Python cache
    for cache_dir in project_dir.rglob("__pycache__"):
        try:
            shutil.rmtree(cache_dir)
            print(f"   ✓ Removed cache: {cache_dir.relative_to(project_dir)}")
        except:
            pass
    
    print("\n✅ PROJECT ORGANIZATION COMPLETED!")
    
    # Show final structure
    print("\n📁 FINAL PROJECT STRUCTURE:")
    print("-" * 40)
    
    for item in sorted(project_dir.iterdir()):
        if item.is_file() and not item.name.startswith('.'):
            print(f"📄 {item.name}")
        elif item.is_dir() and not item.name.startswith('.'):
            print(f"📁 {item.name}/")
            # Show key subdirectories
            if item.name in ['experiments', 'customer_data', 'results']:
                for subitem in sorted(item.iterdir()):
                    if subitem.is_dir():
                        print(f"   📁 {subitem.name}/")
    
    return True

if __name__ == "__main__":
    organize_thesis_project()
    
    print("\n🎯 READY FOR EXPERIMENTS!")
    print("=" * 30)
    print("Quick start: python direct_experiment.py")
    print("Advanced: python experiment_framework.py")
    print("See QUICK_START.md for details")