"""
MCMC sampler using PyMC with NUTS algorithm.

Estimates Q_coupon and k_coupon from steady-state temperature measurements.
"""

import numpy as np
import pymc as pm
import arviz as az
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class MCMCSampler:
    """MCMC sampler for thermal conductivity estimation."""
    
    def __init__(self, config: Dict, thermal_model, steady_state_temps: Dict):
        """
        Initialize MCMC sampler.
        
        Parameters
        ----------
        config : dict
            Configuration dictionary
        thermal_model : ThermalModel
            Thermal model instance
        steady_state_temps : dict
            Steady-state temperature estimates
        """
        self.config = config
        self.mcmc_config = config['mcmc']
        self.thermal_model = thermal_model
        self.steady_temps = steady_state_temps
        
        # Extract measured temperatures and uncertainties
        self.T_top_meas = steady_state_temps['T_top_avg']['T_steady_state']
        self.T_bot_meas = steady_state_temps['T_bot_avg']['T_steady_state']
        self.T_coupon_meas = steady_state_temps['T_coupon']['T_steady_state']
        
        self.sigma_top = steady_state_temps['T_top_avg']['sigma']
        self.sigma_bot = steady_state_temps['T_bot_avg']['sigma']
        self.sigma_coupon = steady_state_temps['T_coupon']['sigma']
        
        # Add measurement uncertainties
        uncertainties = config['uncertainties']
        self.sigma_top = np.sqrt(self.sigma_top**2 + 
                                uncertainties['rtd_calibration']**2 + 
                                uncertainties['rtd_noise']**2)
        self.sigma_bot = np.sqrt(self.sigma_bot**2 + 
                                uncertainties['rtd_calibration']**2 + 
                                uncertainties['rtd_noise']**2)
        self.sigma_coupon = np.sqrt(self.sigma_coupon**2 + 
                                   uncertainties['rtd_calibration']**2 + 
                                   uncertainties['rtd_noise']**2)
        
        # Heater power
        self.Q_heater = config['heater']['nominal_power']
        
        logger.info("MCMC sampler initialized")
        logger.info(f"  Measured T_top: {self.T_top_meas:.3f}±{self.sigma_top:.3f}°C")
        logger.info(f"  Measured T_bot: {self.T_bot_meas:.3f}±{self.sigma_bot:.3f}°C")
        logger.info(f"  Measured T_coupon: {self.T_coupon_meas:.3f}±{self.sigma_coupon:.3f}°C")
        
    def build_model(self) -> pm.Model:
        logger.info("Building PyMC model...")
        priors = self.mcmc_config['priors']

        with pm.Model() as model:
            # Priors
            Q_max = priors['Q_coupon']['max'] or self.Q_heater
            Q_coupon = pm.Uniform('Q_coupon',
                                lower=priors['Q_coupon']['min'],
                                upper=Q_max)
            k_coupon = pm.Uniform('k_coupon',
                                lower=priors['k_coupon']['min'],
                                upper=priors['k_coupon']['max'])

            # Forward model
            T_coupon_pred = pm.Deterministic(
                'T_coupon_pred',
                self.T_bot_meas - Q_coupon * self.thermal_model.L_coupon /
                (k_coupon * self.thermal_model.A_coupon)
            )

            # ---- CHANGED: compute Q_spreader as a constant (no Deterministic) ----
            q_spreader_val = (
                self.thermal_model.k_spreader * self.thermal_model.A_spreader *
                (self.T_top_meas - self.T_bot_meas) / self.thermal_model.L_spreader
            )

            # Optional: keep it in the posterior as a constant deterministic
            Q_spreader = pm.Deterministic('Q_spreader', Q_coupon * 0 + q_spreader_val)

            Q_loss = pm.Deterministic('Q_loss', self.Q_heater - Q_coupon)
            loss_fraction = pm.Deterministic('loss_fraction', Q_loss / self.Q_heater)

            # Likelihood on coupon temperature
            pm.Normal('T_coupon_obs', mu=T_coupon_pred, sigma=self.sigma_coupon,
                    observed=self.T_coupon_meas)

            # ---- CHANGED: soft energy-balance constraint (use observed=data) ----
            pm.Normal('Q_consistency',
                    mu=Q_coupon,
                    sigma=Q_max * 0.1,           # your 10% uncertainty
                    observed=q_spreader_val)
            # Alternatively (equivalent):
            # pm.Potential('Q_consistency_potential',
            #              pm.logp(pm.Normal.dist(mu=Q_coupon, sigma=Q_max*0.1), q_spreader_val))

        logger.info("PyMC model built successfully")
        return model

    
    def sample(self, model: pm.Model = None) -> az.InferenceData:
        """
        Run MCMC sampling using NUTS.
        
        Parameters
        ----------
        model : pm.Model, optional
            PyMC model (builds new one if not provided)
            
        Returns
        -------
        az.InferenceData
            Sampling results
        """
        if model is None:
            model = self.build_model()
        
        n_iterations = self.mcmc_config['n_iterations']
        n_burn = self.mcmc_config['n_burn']
        n_chains = self.mcmc_config['n_chains']
        
        logger.info(f"Starting MCMC sampling...")
        logger.info(f"  Iterations: {n_iterations}")
        logger.info(f"  Burn-in: {n_burn}")
        logger.info(f"  Chains: {n_chains}")
        logger.info(f"  Sampler: NUTS")
        
        with model:
            # Sample using NUTS
            trace = pm.sample(
                draws=n_iterations,
                tune=n_burn,
                chains=n_chains,
                cores=n_chains,  # Parallel chains
                return_inferencedata=True,
                progressbar=True,
                target_accept=0.95,  # Higher acceptance for better exploration
                random_seed=42
            )
        
        logger.info("Sampling complete!")
        
        # Convergence diagnostics
        self.print_diagnostics(trace)
        
        return trace
    
    def print_diagnostics(self, trace: az.InferenceData):
        """
        Print convergence diagnostics.
        
        Parameters
        ----------
        trace : az.InferenceData
            MCMC results
        """
        logger.info("\n" + "="*60)
        logger.info("MCMC DIAGNOSTICS")
        logger.info("="*60)
        
        # Summary statistics
        summary = az.summary(trace, var_names=['Q_coupon', 'k_coupon'])
        logger.info("\nPosterior Summary:")
        logger.info(summary.to_string())
        
        # R-hat (should be < 1.01)
        rhat = az.rhat(trace, var_names=['Q_coupon', 'k_coupon'])
        logger.info("\nR-hat (convergence diagnostic, should be < 1.01):")
        for var, val in rhat.items():
            logger.info(f"  {var}: {val.values:.4f}")
        
        # Effective sample size
        ess = az.ess(trace, var_names=['Q_coupon', 'k_coupon'])
        logger.info("\nEffective Sample Size:")
        for var, val in ess.items():
            logger.info(f"  {var}: {val.values:.0f}")
        
        logger.info("="*60 + "\n")
    
    def get_results(self, trace: az.InferenceData) -> Dict:
        """
        Extract results from MCMC trace.
        
        Parameters
        ----------
        trace : az.InferenceData
            MCMC results
            
        Returns
        -------
        dict
            Processed results with statistics
        """
        posterior = trace.posterior
        
        # Extract samples (flatten chains)
        Q_coupon_samples = posterior['Q_coupon'].values.flatten()
        k_coupon_samples = posterior['k_coupon'].values.flatten()
        
        # Calculate statistics
        results = {
            'Q_coupon': {
                'mean': float(np.mean(Q_coupon_samples)),
                'median': float(np.median(Q_coupon_samples)),
                'std': float(np.std(Q_coupon_samples)),
                'ci_95': [float(np.percentile(Q_coupon_samples, 2.5)),
                         float(np.percentile(Q_coupon_samples, 97.5))],
                'samples': Q_coupon_samples
            },
            'k_coupon': {
                'mean': float(np.mean(k_coupon_samples)),
                'median': float(np.median(k_coupon_samples)),
                'std': float(np.std(k_coupon_samples)),
                'ci_95': [float(np.percentile(k_coupon_samples, 2.5)),
                         float(np.percentile(k_coupon_samples, 97.5))],
                'samples': k_coupon_samples
            },
            'Q_loss': {
                'mean': float(self.Q_heater - np.mean(Q_coupon_samples)),
                'std': float(np.std(Q_coupon_samples)),
                'samples': self.Q_heater - Q_coupon_samples
            },
            'trace': trace
        }
        
        # Log results
        logger.info("\nFINAL RESULTS:")
        logger.info(f"  Q_coupon = {results['Q_coupon']['mean']:.2f} ± "
                   f"{results['Q_coupon']['std']:.2f} W")
        logger.info(f"  95% CI: [{results['Q_coupon']['ci_95'][0]:.2f}, "
                   f"{results['Q_coupon']['ci_95'][1]:.2f}] W")
        logger.info(f"  k_coupon = {results['k_coupon']['mean']:.2f} ± "
                   f"{results['k_coupon']['std']:.2f} W/m-K")
        logger.info(f"  95% CI: [{results['k_coupon']['ci_95'][0]:.2f}, "
                   f"{results['k_coupon']['ci_95'][1]:.2f}] W/m-K")
        logger.info(f"  Q_loss = {results['Q_loss']['mean']:.2f} ± "
                   f"{results['Q_loss']['std']:.2f} W "
                   f"({results['Q_loss']['mean']/self.Q_heater*100:.1f}% of heater power)")
        
        return results