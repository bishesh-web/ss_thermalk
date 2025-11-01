"""
Main execution script for thermal MCMC analysis.

Usage:
    python main.py --config config/example_config.yaml
"""

import argparse
import yaml
import logging
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from data_processing import load_and_process_data
from steady_state import estimate_steady_state_temperatures
from thermal_model import ThermalModel
from mcmc_sampler import MCMCSampler
from visualization import create_html_report

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('thermal_mcmc.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    logger.info(f"Configuration loaded from: {config_path}")
    return config


def main(config_path: str):
    """
    Main execution function.
    
    Parameters
    ----------
    config_path : str
        Path to configuration YAML file
    """
    logger.info("="*60)
    logger.info("THERMAL MCMC ANALYSIS")
    logger.info("="*60)
    
    # Load configuration
    config = load_config(config_path)
    
    # Step 1: Load and process data
    logger.info("\n" + "="*60)
    logger.info("STEP 1: Loading and Processing Data")
    logger.info("="*60)
    data, df = load_and_process_data(config)
    
    # Optional: Save processed data
    if config['output']['save_processed_data']:
        output_csv = Path(config['data']['output_dir']) / 'processed' / 'processed_data.csv'
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_csv, index=False)
        logger.info(f"Processed data saved: {output_csv}")
    
    # Step 2: Estimate steady-state temperatures
    logger.info("\n" + "="*60)
    logger.info("STEP 2: Estimating Steady-State Temperatures")
    logger.info("="*60)
    steady_state_results = estimate_steady_state_temperatures(config, data)
    
    # Step 3: Build thermal model
    logger.info("\n" + "="*60)
    logger.info("STEP 3: Building Thermal Model")
    logger.info("="*60)
    thermal_model = ThermalModel(config)
    
    # Step 4: Run MCMC
    logger.info("\n" + "="*60)
    logger.info("STEP 4: Running MCMC Sampling")
    logger.info("="*60)
    sampler = MCMCSampler(config, thermal_model, steady_state_results)
    trace = sampler.sample()
    
    # Step 5: Extract results
    logger.info("\n" + "="*60)
    logger.info("STEP 5: Extracting Results")
    logger.info("="*60)
    results = sampler.get_results(trace)
    
    # Optional: Save MCMC samples
    if config['output']['save_mcmc_samples']:
        import pickle
        samples_file = Path(config['data']['output_dir']) / 'results' / 'mcmc_samples.pkl'
        samples_file.parent.mkdir(parents=True, exist_ok=True)
        with open(samples_file, 'wb') as f:
            pickle.dump(results, f)
        logger.info(f"MCMC samples saved: {samples_file}")
    
    # Step 6: Generate report
    if config['output']['generate_html_report']:
        logger.info("\n" + "="*60)
        logger.info("STEP 6: Generating HTML Report")
        logger.info("="*60)
        report_path = create_html_report(config, data, steady_state_results, 
                                        results, thermal_model)
        logger.info(f"\n{'='*60}")
        logger.info(f"HTML REPORT GENERATED: {report_path}")
        logger.info(f"{'='*60}\n")
    
    logger.info("\n" + "="*60)
    logger.info("ANALYSIS COMPLETE!")
    logger.info("="*60)
    logger.info(f"\nFinal Results:")
    logger.info(f"  k_coupon = {results['k_coupon']['mean']:.2f} ± {results['k_coupon']['std']:.2f} W/m-K")
    logger.info(f"  Q_coupon = {results['Q_coupon']['mean']:.2f} ± {results['Q_coupon']['std']:.2f} W")
    logger.info(f"  Q_loss = {results['Q_loss']['mean']:.2f} W ({results['Q_loss']['mean']/config['heater']['nominal_power']*100:.1f}%)")
    
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Thermal MCMC Analysis')
    parser.add_argument('--config', type=str, default='config/example_config.yaml',
                       help='Path to configuration YAML file')
    
    args = parser.parse_args()
    
    try:
        results = main(args.config)
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        sys.exit(1)