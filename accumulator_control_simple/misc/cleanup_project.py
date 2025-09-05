#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cleanup script for thesis project organization.
Removes temporary files, test data, and irrelevant components.
"""

import os
import shutil
from pathlib import Path

def cleanup_thesis_project():
    """Clean up and organize the thesis project folder."""
    
    print("🧹 CLEANING UP THESIS PROJECT")
    print("=" * 50)
    
    project_dir = Path(__file__).parent
    
    # Files and folders to remove
    cleanup_items = [
        # Test files
        "simple_test.py",
        "test_project.py", 
        "debug_tes.py",
        "check_requirements.py",
        "setup_project.py",
        
        # Test data and results
        "customer_data/test_data.pkl",
        "customer_data/test_695328.pkl", 
        "customer_data/test_integration.pkl",
        "results",
        "test_results",
        
        # Cache and temporary files
        "__pycache__",
        "*.pyc",
        ".pytest_cache",
        "*.log",
        
        # Redundant runners
        "run_thesis_project.py",
        "minimal_experiment.py",
        
        # Windows batch file
        "run_thesis.bat"
    ]
    
    print("\n📁 Removing temporary files and folders...")
    
    for item in cleanup_items:
        item_path = project_dir / item
        
        if item_path.exists():
            try:
                if item_path.is_file():
                    item_path.unlink()
                    print(f"   ✓ Removed file: {item}")
                elif item_path.is_dir():
                    shutil.rmtree(item_path)
                    print(f"   ✓ Removed folder: {item}")
            except Exception as e:
                print(f"   ❌ Could not remove {item}: {e}")
    
    # Clean up any remaining cache files
    for cache_dir in project_dir.rglob("__pycache__"):
        try:
            shutil.rmtree(cache_dir)
            print(f"   ✓ Removed cache: {cache_dir.relative_to(project_dir)}")
        except:
            pass
    
    for log_file in project_dir.glob("*.log"):
        try:
            log_file.unlink()
            print(f"   ✓ Removed log: {log_file.name}")
        except:
            pass
    
    print("\n📋 Creating clean project structure...")
    
    # Create clean directory structure
    essential_dirs = ["customer_data", "results", "experiments"]
    
    for dir_name in essential_dirs:
        dir_path = project_dir / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"   ✓ Ensured directory: {dir_name}")
    
    # Create .gitignore for future version control
    gitignore_content = """# Thesis Project - Git Ignore
# Data files
customer_data/*.pkl
customer_data/*.csv

# Results
results/
experiments/output/

# Python cache
__pycache__/
*.pyc
*.pyo

# Logs
*.log

# Temporary files
temp/
*.tmp

# IDE files
.vscode/
.idea/
*.swp

# OS files
.DS_Store
Thumbs.db
"""
    
    gitignore_path = project_dir / ".gitignore"
    with open(gitignore_path, 'w') as f:
        f.write(gitignore_content)
    print(f"   ✓ Created .gitignore")
    
    print("\n✅ CLEANUP COMPLETED!")
    
    return True

if __name__ == "__main__":
    cleanup_thesis_project()