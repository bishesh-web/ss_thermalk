#!/bin/bash

# This script creates all Python source files for the thermal_mcmc project

BASE_DIR="/home/claude/thermal_mcmc"

# Create src/__init__.py
cat > "$BASE_DIR/src/__init__.py" << 'EOF'
"""
Thermal MCMC Package
====================

MCMC-based thermal conductivity estimation from steady-state coupon tests.
"""

__version__ = "0.1.0"
__author__ = "Your Name"

from .data_processing import load_and_process_data
from .steady_state import estimate_steady_state_temperatures
from .thermal_model import ThermalModel
from .mcmc_sampler import MCMCSampler
from .visualization import create_html_report

__all__ = [
    "load_and_process_data",
    "estimate_steady_state_temperatures",
    "ThermalModel",
    "MCMCSampler",
    "create_html_report",
]
EOF

# Create tests/__init__.py
cat > "$BASE_DIR/tests/__init__.py" << 'EOF'
"""Unit tests for thermal_mcmc package."""
EOF

echo "Python __init__ files created successfully"
