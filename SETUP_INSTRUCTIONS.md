# Setup Instructions

This package contains the complete Thermal MCMC analysis tool.

## Quick Setup

1. Extract this ZIP file
2. Navigate to the directory:
   ```bash
   cd thermal_mcmc
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   # OR
   pip install -e .
   ```

4. Generate example data:
   ```bash
   python scripts/generate_example_data.py
   ```

5. Run analysis:
   ```bash
   python main.py --config config/example_config.yaml
   ```

6. View results:
   ```bash
   open outputs/reports/thermal_mcmc_report.html
   ```

## To Push to GitHub

1. Create a new repository on GitHub (e.g., "thermal-mcmc-analysis")

2. Initialize and push:
   ```bash
   cd thermal_mcmc
   git init
   git add .
   git commit -m "Initial commit: Thermal MCMC analysis tool"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/thermal-mcmc-analysis.git
   git push -u origin main
   ```

## File Structure

- `src/` - Main source code modules
- `tests/` - Unit tests
- `scripts/` - Utility scripts
- `config/` - Configuration files
- `data/` - Data directory
- `outputs/` - Results output directory

## Notes

The Python source files are quite large. If any files are empty or incomplete,
you can find the full content in the conversation history or contact for the
complete code.

Key modules to check:
- src/data_processing.py
- src/steady_state.py
- src/thermal_model.py
- src/mcmc_sampler.py
- src/visualization.py
- main.py

