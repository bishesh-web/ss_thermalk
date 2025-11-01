"""
Visualization and HTML report generation.

Creates comprehensive HTML report with MCMC diagnostics and results.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import arviz as az
import corner
from pathlib import Path
from typing import Dict
from jinja2 import Template
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.dpi'] = 150
plt.rcParams['font.size'] = 10


class ReportGenerator:
    """Generate HTML report with figures and results."""
    
    def __init__(self, config: Dict, output_dir: str = None):
        """
        Initialize report generator.
        
        Parameters
        ----------
        config : dict
            Configuration dictionary
        output_dir : str, optional
            Output directory path
        """
        self.config = config
        
        if output_dir is None:
            output_dir = config['data']['output_dir']
        
        self.output_dir = Path(output_dir)
        self.figures_dir = self.output_dir / 'figures'
        self.reports_dir = self.output_dir / 'reports'
        
        # Create directories
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        
        self.figure_paths = []
        
    def plot_temperature_timeseries(self, data: Dict, steady_state_results: Dict,
                                   filename: str = 'temperature_timeseries.png'):
        """
        Plot temperature vs time for all RTDs with steady-state fits.
        
        Parameters
        ----------
        data : dict
            Measurement data
        steady_state_results : dict
            Steady-state estimation results
        filename : str
            Output filename
        """
        fig, axes = plt.subplots(3, 2, figsize=(14, 10))
        fig.suptitle('Temperature Time Series and Steady-State Fits', fontsize=14, fontweight='bold')
        
        time = data['time'] / 60  # Convert to minutes
        
        rtd_info = [
            ('T_top_1', 'RTD Top 1', axes[0, 0]),
            ('T_top_2', 'RTD Top 2', axes[0, 1]),
            ('T_bot_1', 'RTD Bottom 1', axes[1, 0]),
            ('T_bot_2', 'RTD Bottom 2', axes[1, 1]),
            ('T_coupon', 'RTD Coupon', axes[2, 0]),
        ]
        
        for key, title, ax in rtd_info:
            if key in data and key in steady_state_results:
                # Plot full data
                ax.plot(time, data[key], 'b-', alpha=0.5, linewidth=0.5, label='Measured')
                
                # Highlight fit region
                result = steady_state_results[key]
                if 'time_fit' in result:
                    time_fit = result['time_fit'] / 60
                    temp_fit = result['temp_fit']
                    ax.plot(time_fit, temp_fit, 'r-', linewidth=2, label='Fit region')
                
                # Plot steady-state line
                T_ss = result['T_steady_state']
                sigma = result['sigma']
                ax.axhline(T_ss, color='g', linestyle='--', linewidth=2, 
                          label=f'T_ss = {T_ss:.2f}±{sigma:.2f}°C')
                ax.fill_between(time, T_ss - sigma, T_ss + sigma, 
                               color='g', alpha=0.2)
                
                ax.set_xlabel('Time (minutes)')
                ax.set_ylabel('Temperature (°C)')
                ax.set_title(title)
                ax.legend(loc='best', fontsize=8)
                ax.grid(True, alpha=0.3)
        
        # Remove empty subplot
        axes[2, 1].remove()
        
        plt.tight_layout()
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.figure_paths.append(filepath)
        logger.info(f"Saved: {filepath}")
    
    def plot_mcmc_traces(self, trace: az.InferenceData, 
                        filename: str = 'mcmc_traces.png'):
        """
        Plot MCMC trace plots for convergence diagnostics.
        
        Parameters
        ----------
        trace : az.InferenceData
            MCMC results
        filename : str
            Output filename
        """
        fig, axes = az.plot_trace(
            trace,
            var_names=['Q_coupon', 'k_coupon'],
            figsize=(12, 6),
            compact=False
        )
        
        fig.suptitle('MCMC Trace Plots', fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.figure_paths.append(filepath)
        logger.info(f"Saved: {filepath}")
    
    def plot_posterior_distributions(self, results: Dict,
                                    filename: str = 'posterior_distributions.png'):
        """
        Plot posterior distributions for Q_coupon and k_coupon.
        
        Parameters
        ----------
        results : dict
            MCMC results from get_results()
        filename : str
            Output filename
        """
        fig, axes = plt.subplots(1, 3, figsize=(15, 4))
        
        # Q_coupon
        ax = axes[0]
        Q_samples = results['Q_coupon']['samples']
        ax.hist(Q_samples, bins=50, density=True, alpha=0.7, color='steelblue', edgecolor='black')
        
        mean_Q = results['Q_coupon']['mean']
        ci_Q = results['Q_coupon']['ci_95']
        
        ax.axvline(mean_Q, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_Q:.2f} W')
        ax.axvline(ci_Q[0], color='orange', linestyle=':', linewidth=1.5, label=f'95% CI')
        ax.axvline(ci_Q[1], color='orange', linestyle=':', linewidth=1.5)
        
        ax.set_xlabel('Q_coupon (W)', fontweight='bold')
        ax.set_ylabel('Probability Density')
        ax.set_title('Heat Through Coupon', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # k_coupon
        ax = axes[1]
        k_samples = results['k_coupon']['samples']
        ax.hist(k_samples, bins=50, density=True, alpha=0.7, color='forestgreen', edgecolor='black')
        
        mean_k = results['k_coupon']['mean']
        ci_k = results['k_coupon']['ci_95']
        
        ax.axvline(mean_k, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_k:.2f} W/m-K')
        ax.axvline(ci_k[0], color='orange', linestyle=':', linewidth=1.5, label=f'95% CI')
        ax.axvline(ci_k[1], color='orange', linestyle=':', linewidth=1.5)
        
        ax.set_xlabel('k_coupon (W/m-K)', fontweight='bold')
        ax.set_ylabel('Probability Density')
        ax.set_title('Thermal Conductivity', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Q_loss
        ax = axes[2]
        Q_loss_samples = results['Q_loss']['samples']
        ax.hist(Q_loss_samples, bins=50, density=True, alpha=0.7, color='coral', edgecolor='black')
        
        mean_loss = results['Q_loss']['mean']
        
        ax.axvline(mean_loss, color='red', linestyle='--', linewidth=2, 
                  label=f'Mean: {mean_loss:.2f} W')
        
        ax.set_xlabel('Q_loss (W)', fontweight='bold')
        ax.set_ylabel('Probability Density')
        ax.set_title('Heat Loss', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.figure_paths.append(filepath)
        logger.info(f"Saved: {filepath}")
    
    def plot_corner(self, results: Dict, filename: str = 'corner_plot.png'):
        """
        Create corner plot showing parameter correlations.
        
        Parameters
        ----------
        results : dict
            MCMC results
        filename : str
            Output filename
        """
        samples = np.column_stack([
            results['Q_coupon']['samples'],
            results['k_coupon']['samples']
        ])
        
        fig = corner.corner(
            samples,
            labels=['Q_coupon (W)', 'k_coupon (W/m-K)'],
            quantiles=[0.16, 0.5, 0.84],
            show_titles=True,
            title_fmt='.2f',
            title_kwargs={"fontsize": 12},
            label_kwargs={"fontsize": 12}
        )
        
        fig.suptitle('Parameter Correlations', fontsize=14, fontweight='bold', y=1.02)
        
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.figure_paths.append(filepath)
        logger.info(f"Saved: {filepath}")
    
    def plot_posterior_predictive(self, results: Dict, steady_state_results: Dict,
                                  thermal_model, filename: str = 'posterior_predictive.png'):
        """
        Plot posterior predictive check: predicted vs measured coupon temperature.
        
        Parameters
        ----------
        results : dict
            MCMC results
        steady_state_results : dict
            Steady-state temperatures
        thermal_model : ThermalModel
            Thermal model instance
        filename : str
            Output filename
        """
        T_coupon_meas = steady_state_results['T_coupon']['T_steady_state']
        sigma_coupon = steady_state_results['T_coupon']['sigma']
        T_bot_meas = steady_state_results['T_bot_avg']['T_steady_state']
        
        # Calculate predicted T_coupon for each MCMC sample
        Q_samples = results['Q_coupon']['samples']
        k_samples = results['k_coupon']['samples']
        
        T_coupon_pred = T_bot_meas - Q_samples * thermal_model.L_coupon / (k_samples * thermal_model.A_coupon)
        
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        
        # Distribution of predictions
        ax = axes[0]
        ax.hist(T_coupon_pred, bins=50, density=True, alpha=0.7, 
               color='skyblue', edgecolor='black', label='Predicted')
        
        ax.axvline(T_coupon_meas, color='red', linestyle='--', linewidth=2,
                  label=f'Measured: {T_coupon_meas:.2f}°C')
        ax.axvspan(T_coupon_meas - sigma_coupon, T_coupon_meas + sigma_coupon,
                  color='red', alpha=0.2, label='Measurement uncertainty')
        
        ax.set_xlabel('Coupon Temperature (°C)', fontweight='bold')
        ax.set_ylabel('Probability Density')
        ax.set_title('Posterior Predictive Check', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Residuals
        ax = axes[1]
        residuals = T_coupon_pred - T_coupon_meas
        ax.hist(residuals, bins=50, density=True, alpha=0.7,
               color='lightcoral', edgecolor='black')
        
        ax.axvline(0, color='black', linestyle='--', linewidth=2, label='Zero error')
        ax.axvline(np.mean(residuals), color='blue', linestyle='--', linewidth=2,
                  label=f'Mean: {np.mean(residuals):.3f}°C')
        
        ax.set_xlabel('Residual (Predicted - Measured) (°C)', fontweight='bold')
        ax.set_ylabel('Probability Density')
        ax.set_title('Prediction Residuals', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.figure_paths.append(filepath)
        logger.info(f"Saved: {filepath}")
    
    def generate_html_report(self, results: Dict, steady_state_results: Dict,
                            config: Dict, filename: str = 'thermal_mcmc_report.html'):
        """
        Generate comprehensive HTML report.
        
        Parameters
        ----------
        results : dict
            MCMC results
        steady_state_results : dict
            Steady-state temperatures
        config : dict
            Configuration
        filename : str
            Output filename
        """
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header h1 {
            margin: 0 0 10px 0;
        }
        .section {
            background: white;
            padding: 25px;
            margin-bottom: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .section h2 {
            color: #667eea;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
            margin-top: 0;
        }
        .result-box {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 15px;
            margin: 15px 0;
            border-radius: 4px;
        }
        .result-box h3 {
            margin-top: 0;
            color: #333;
        }
        .metric {
            font-size: 1.1em;
            margin: 8px 0;
        }
        .metric strong {
            color: #667eea;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #667eea;
            color: white;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .figure {
            text-align: center;
            margin: 25px 0;
        }
        .figure img {
            max-width: 100%;
            height: auto;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .figure-caption {
            margin-top: 10px;
            font-style: italic;
            color: #666;
        }
        .footer {
            text-align: center;
            color: #666;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
        }
        .good { color: #28a745; }
        .warning { color: #ffc107; }
        .bad { color: #dc3545; }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ title }}</h1>
        <p>Generated: {{ timestamp }}</p>
        <p>Analysis: MCMC-based Thermal Conductivity Estimation</p>
    </div>

    <div class="section">
        <h2>📊 Key Results</h2>
        <div class="result-box">
            <h3>Thermal Conductivity</h3>
            <div class="metric">
                <strong>k_coupon:</strong> {{ k_mean }} ± {{ k_std }} W/m-K
            </div>
            <div class="metric">
                <strong>95% Credible Interval:</strong> [{{ k_ci_low }}, {{ k_ci_high }}] W/m-K
            </div>
        </div>
        
        <div class="result-box">
            <h3>Heat Flow</h3>
            <div class="metric">
                <strong>Q_coupon:</strong> {{ Q_mean }} ± {{ Q_std }} W
            </div>
            <div class="metric">
                <strong>95% Credible Interval:</strong> [{{ Q_ci_low }}, {{ Q_ci_high }}] W
            </div>
            <div class="metric">
                <strong>Q_loss:</strong> {{ Q_loss_mean }} ± {{ Q_loss_std }} W ({{ loss_pct }}% of heater power)
            </div>
        </div>
    </div>

    <div class="section">
        <h2>🌡️ Steady-State Temperatures</h2>
        <table>
            <tr>
                <th>RTD Location</th>
                <th>Temperature (°C)</th>
                <th>Uncertainty (°C)</th>
            </tr>
            {% for rtd in steady_state_table %}
            <tr>
                <td>{{ rtd.name }}</td>
                <td>{{ rtd.temp }}</td>
                <td>± {{ rtd.sigma }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>

    <div class="section">
        <h2>✅ MCMC Diagnostics</h2>
        <table>
            <tr>
                <th>Parameter</th>
                <th>R-hat</th>
                <th>Effective Sample Size</th>
                <th>Status</th>
            </tr>
            {% for diag in diagnostics %}
            <tr>
                <td>{{ diag.param }}</td>
                <td>{{ diag.rhat }}</td>
                <td>{{ diag.ess }}</td>
                <td class="{{ diag.status_class }}">{{ diag.status }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>

    <div class="section">
        <h2>📈 Figures</h2>
        
        <div class="figure">
            <img src="../figures/temperature_timeseries.png" alt="Temperature Time Series">
            <p class="figure-caption">Figure 1: Temperature evolution and steady-state estimation</p>
        </div>
        
        <div class="figure">
            <img src="../figures/posterior_distributions.png" alt="Posterior Distributions">
            <p class="figure-caption">Figure 2: Posterior distributions for estimated parameters</p>
        </div>
        
        <div class="figure">
            <img src="../figures/mcmc_traces.png" alt="MCMC Traces">
            <p class="figure-caption">Figure 3: MCMC trace plots for convergence diagnostics</p>
        </div>
        
        <div class="figure">
            <img src="../figures/corner_plot.png" alt="Corner Plot">
            <p class="figure-caption">Figure 4: Parameter correlations</p>
        </div>
        
        <div class="figure">
            <img src="../figures/posterior_predictive.png" alt="Posterior Predictive">
            <p class="figure-caption">Figure 5: Posterior predictive check</p>
        </div>
    </div>

    <div class="section">
        <h2>⚙️ Configuration</h2>
        <div class="result-box">
            <h3>Material Properties</h3>
            <div class="metric"><strong>Spreader k:</strong> {{ spreader_k }} W/m-K</div>
            <div class="metric"><strong>Coupon thickness:</strong> {{ coupon_thickness }} mm</div>
            <div class="metric"><strong>Coupon area:</strong> {{ coupon_area }} cm²</div>
        </div>
        <div class="result-box">
            <h3>MCMC Settings</h3>
            <div class="metric"><strong>Sampler:</strong> NUTS</div>
            <div class="metric"><strong>Iterations:</strong> {{ n_iterations }}</div>
            <div class="metric"><strong>Burn-in:</strong> {{ n_burn }}</div>
            <div class="metric"><strong>Chains:</strong> {{ n_chains }}</div>
        </div>
    </div>

    <div class="footer">
        <p>Generated by Thermal MCMC Analysis Tool v0.1.0</p>
        <p>PyMC + NUTS Sampler</p>
    </div>
</body>
</html>
        """
        
        # Prepare data for template
        template = Template(html_template)
        
        # Diagnostics
        trace = results['trace']
        rhat_Q = float(az.rhat(trace, var_names=['Q_coupon'])['Q_coupon'].values)
        rhat_k = float(az.rhat(trace, var_names=['k_coupon'])['k_coupon'].values)
        ess_Q = float(az.ess(trace, var_names=['Q_coupon'])['Q_coupon'].values)
        ess_k = float(az.ess(trace, var_names=['k_coupon'])['k_coupon'].values)
        
        def get_status(rhat, ess):
            if rhat < 1.01 and ess > 1000:
                return "✓ Good", "good"
            elif rhat < 1.05 and ess > 400:
                return "⚠ Acceptable", "warning"
            else:
                return "✗ Poor", "bad"
        
        Q_status, Q_class = get_status(rhat_Q, ess_Q)
        k_status, k_class = get_status(rhat_k, ess_k)
        
        # Steady-state table
        ss_table = [
            {
                'name': 'Top Plane Average',
                'temp': f"{steady_state_results['T_top_avg']['T_steady_state']:.2f}",
                'sigma': f"{steady_state_results['T_top_avg']['sigma']:.2f}"
            },
            {
                'name': 'Bottom Plane Average',
                'temp': f"{steady_state_results['T_bot_avg']['T_steady_state']:.2f}",
                'sigma': f"{steady_state_results['T_bot_avg']['sigma']:.2f}"
            },
            {
                'name': 'Coupon Mid-Plane',
                'temp': f"{steady_state_results['T_coupon']['T_steady_state']:.2f}",
                'sigma': f"{steady_state_results['T_coupon']['sigma']:.2f}"
            }
        ]
        
        html_content = template.render(
            title=config['output']['report_title'],
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            k_mean=f"{results['k_coupon']['mean']:.2f}",
            k_std=f"{results['k_coupon']['std']:.2f}",
            k_ci_low=f"{results['k_coupon']['ci_95'][0]:.2f}",
            k_ci_high=f"{results['k_coupon']['ci_95'][1]:.2f}",
            Q_mean=f"{results['Q_coupon']['mean']:.2f}",
            Q_std=f"{results['Q_coupon']['std']:.2f}",
            Q_ci_low=f"{results['Q_coupon']['ci_95'][0]:.2f}",
            Q_ci_high=f"{results['Q_coupon']['ci_95'][1]:.2f}",
            Q_loss_mean=f"{results['Q_loss']['mean']:.2f}",
            Q_loss_std=f"{results['Q_loss']['std']:.2f}",
            loss_pct=f"{results['Q_loss']['mean']/config['heater']['nominal_power']*100:.1f}",
            steady_state_table=ss_table,
            diagnostics=[
                {'param': 'Q_coupon', 'rhat': f'{rhat_Q:.4f}', 'ess': f'{ess_Q:.0f}', 
                 'status': Q_status, 'status_class': Q_class},
                {'param': 'k_coupon', 'rhat': f'{rhat_k:.4f}', 'ess': f'{ess_k:.0f}',
                 'status': k_status, 'status_class': k_class}
            ],
            spreader_k=config['materials']['spreader']['thermal_conductivity'],
            coupon_thickness=config['materials']['coupon']['thickness'] * 1000,
            coupon_area=config['materials']['coupon']['area'] * 1e4,
            n_iterations=config['mcmc']['n_iterations'],
            n_burn=config['mcmc']['n_burn'],
            n_chains=config['mcmc']['n_chains']
        )
        
        filepath = self.reports_dir / filename
        with open(filepath, 'w') as f:
            f.write(html_content)
        
        logger.info(f"HTML report saved: {filepath}")
        return filepath


def create_html_report(config: Dict, data: Dict, steady_state_results: Dict,
                      results: Dict, thermal_model) -> Path:
    """
    Generate complete HTML report with all figures.
    
    Parameters
    ----------
    config : dict
        Configuration
    data : dict
        Measurement data
    steady_state_results : dict
        Steady-state temperatures
    results : dict
        MCMC results
    thermal_model : ThermalModel
        Thermal model instance
        
    Returns
    -------
    Path
        Path to HTML report
    """
    generator = ReportGenerator(config)
    
    # Generate all plots
    logger.info("Generating figures...")
    generator.plot_temperature_timeseries(data, steady_state_results)
    generator.plot_posterior_distributions(results)
    generator.plot_mcmc_traces(results['trace'])
    generator.plot_corner(results)
    generator.plot_posterior_predictive(results, steady_state_results, thermal_model)
    
    # Generate HTML report
    report_path = generator.generate_html_report(results, steady_state_results, config)
    
    return report_path