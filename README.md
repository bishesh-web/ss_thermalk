# Thermal MCMC Analysis

MCMC-based thermal conductivity estimation from steady-state coupon tests using PyMC and NUTS sampler.

## Features

- 📊 Automated steady-state detection using exponential fit extrapolation
- 🔥 Bayesian estimation of thermal conductivity and heat flow
- 📈 NUTS (No-U-Turn Sampler) for efficient MCMC sampling
- 🎯 Comprehensive convergence diagnostics (R-hat, ESS)
- 📝 Professional HTML reports with interactive figures
- ⚙️ YAML-based configuration for easy experimentation

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install package
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Quick Start

```bash
# Run with example configuration
python main.py --config config/example_config.yaml

# View results
open outputs/reports/thermal_mcmc_report.html
```

## Project Structure

```
thermal_mcmc/
├── config/                  # Configuration files
│   ├── example_config.yaml  # Example configuration
│   └── material_database.yaml
├── data/
│   ├── raw/                # Input CSV files
│   └── processed/          # Processed data outputs
├── src/                    # Source code
│   ├── data_processing.py  # CSV loading and cleaning
│   ├── steady_state.py     # Exponential fit estimation
│   ├── thermal_model.py    # Forward thermal model
│   ├── mcmc_sampler.py     # PyMC MCMC implementation
│   └── visualization.py    # HTML report generation
├── outputs/                # Analysis outputs
│   ├── figures/           # PNG plots
│   ├── reports/           # HTML reports
│   └── results/           # MCMC samples
├── tests/                 # Unit tests
├── scripts/               # Utility scripts
├── main.py                # Main execution script
└── README.md
```

## Configuration

Edit `config/example_config.yaml` to customize:

- **Data files**: CSV paths and column mappings
- **Material properties**: Spreader and coupon specifications
- **Geometry**: Dimensions and areas
- **MCMC settings**: Iterations, chains, priors
- **Output options**: Reports, figures, file formats

### CSV Format

Required columns (configurable in YAML):
```csv
timestamp,heater_W,RTD_Top_1_C,RTD_Top_2_C,RTD_Bot_1_C,RTD_Bot_2_C,RTD_Coupon_C
2024-01-15 10:00:00,50.0,25.1,25.2,24.8,24.9,24.5
...
```

## Methodology

### 1. Data Processing
- Load CSV with timestamps and temperature readings
- Remove NaN values and invalid data
- Convert timestamps to seconds from start

### 2. Steady-State Estimation
- Detect quasi-steady region (drift < 0.05°C/min)
- Fit exponential approach: T(t) = T_ss + A·exp(-t/τ)
- Extrapolate to t→∞ for best T_ss estimate

### 3. Thermal Model
- Heat through spreader: Q = k·A·ΔT/L
- Coupon temperature: T_coupon = T_bot - Q·L/(k·A)

### 4. MCMC Sampling (PyMC + NUTS)
- Parameters: Q_coupon, k_coupon
- Priors: Uniform distributions with physical bounds
- Likelihood: Normal distribution matching measured T_coupon
- Sampler: NUTS with 4 chains, adaptive step size

### 5. Results
- Posterior distributions with uncertainties
- Convergence diagnostics (R-hat, ESS)
- HTML report with figures

## Output

Generated HTML report includes:
- ✅ Estimated k_coupon with 95% credible intervals
- ✅ Heat flow analysis (Q_coupon, Q_loss)
- ✅ Temperature time series with fits
- ✅ MCMC trace plots
- ✅ Posterior distributions
- ✅ Parameter correlations (corner plot)
- ✅ Posterior predictive checks
- ✅ Convergence diagnostics

## Example Results

```
k_coupon = 237.5 ± 8.3 W/m-K
95% CI: [221.2, 253.8] W/m-K

Q_coupon = 42.3 ± 1.2 W
Q_loss = 7.7 W (15.4% of heater power)
```

## Additional Tools

### Batch Processing

Process multiple coupon tests automatically:

```bash
python scripts/batch_process.py --config-dir configs/ --output-dir batch_results/
```

Generates a summary CSV with all results.

### Real-time Monitoring

Monitor a test in progress with live plots:

```bash
python scripts/realtime_monitor.py --csv data/raw/live_test.csv --interval 1000
```

### Material Lookup

Query material properties from database:

```bash
python scripts/material_lookup.py copper
python scripts/material_lookup.py aluminum
```

### Generate Example Data

Create synthetic test data:

```bash
python scripts/generate_example_data.py
```

## Running Tests

```bash
# Run all tests
make test

# Run with coverage
make test-coverage

# Run specific test file
pytest tests/test_data_processing.py -v
```

## Troubleshooting

### Poor convergence (R-hat > 1.01)
- Increase iterations: `n_iterations: 100000`
- Increase burn-in: `n_burn: 20000`
- Check data quality and steady-state

### Unrealistic k values
- Check spreader k_value (must be accurate)
- Verify geometry (thickness, area)
- Check RTD calibration
- Ensure true steady-state reached

### Long runtime
- Reduce iterations (minimum 20000)
- Use fewer chains (minimum 2)
- Check for numerical issues in model

## Development

### Code Formatting

```bash
make format  # Format with black and isort
make lint    # Check with flake8 and pylint
```

### Project Commands

```bash
make help      # Show all available commands
make install   # Install package
make clean     # Clean outputs and cache
make run       # Run with example config
```

## License

MIT License

## Citation

If you use this code in your research, please cite:
```bibtex
@software{thermal_mcmc,
  title={Thermal MCMC: Bayesian Thermal Conductivity Estimation},
  author={Your Name},
  year={2024},
  url={https://github.com/yourusername/thermal_mcmc}
}
```

## Contact

For questions or issues, please open a GitHub issue or contact: your.email@example.com
