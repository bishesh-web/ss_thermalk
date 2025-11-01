"""
Steady-state temperature estimation using exponential fit extrapolation.

Fits the approach to equilibrium and extrapolates to t→∞.
"""

import numpy as np
from scipy.optimize import curve_fit
from typing import Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class SteadyStateEstimator:
    """Estimate steady-state temperatures from transient data."""
    
    def __init__(self, config: Dict):
        """
        Initialize steady-state estimator.
        
        Parameters
        ----------
        config : dict
            Configuration dictionary with steady-state parameters
        """
        self.config = config
        self.ss_config = config['steady_state']
        self.detection_config = self.ss_config['detection']
        self.fit_config = self.ss_config['fit']
        
    @staticmethod
    def exponential_approach(t: np.ndarray, T_ss: float, A: float, tau: float) -> np.ndarray:
        """
        Exponential approach to steady-state model.
        
        T(t) = T_ss + A * exp(-t/tau)
        
        Parameters
        ----------
        t : array
            Time points
        T_ss : float
            Steady-state temperature
        A : float
            Amplitude of exponential decay
        tau : float
            Time constant
            
        Returns
        -------
        array
            Predicted temperatures
        """
        return T_ss + A * np.exp(-t / tau)
    
    def detect_quasi_steady(self, time: np.ndarray, temp: np.ndarray) -> Optional[int]:
        """
        Detect when temperature approaches steady-state.
        
        Parameters
        ----------
        time : array
            Time points (seconds)
        temp : array
            Temperature measurements
            
        Returns
        -------
        int or None
            Index where quasi-steady begins, or None if not reached
        """
        min_time = self.detection_config['min_time']
        window_sec = self.detection_config['window_minutes'] * 60
        drift_threshold = self.detection_config['drift_threshold'] / 60  # Convert to °C/sec
        std_threshold = self.detection_config['std_threshold']
        
        # Find index where minimum time is reached
        idx_min = np.searchsorted(time, min_time)
        
        if idx_min >= len(time):
            logger.warning(f"Data does not reach minimum time ({min_time}s)")
            return None
        
        # Calculate sample rate
        dt = np.median(np.diff(time))
        window_samples = int(window_sec / dt)
        
        if window_samples < 10:
            logger.warning("Window too small for reliable detection")
            window_samples = 10
        
        # Check for steady-state starting from min_time
        for i in range(idx_min, len(time) - window_samples):
            window_data = temp[i:i + window_samples]
            window_time = time[i:i + window_samples]
            
            # Check drift rate
            slope, _ = np.polyfit(window_time, window_data, 1)
            drift = abs(slope)
            
            # Check standard deviation
            std = np.std(window_data)
            
            # Check range
            temp_range = np.max(window_data) - np.min(window_data)
            
            if drift < drift_threshold and std < std_threshold:
                logger.info(f"Quasi-steady detected at t={time[i]:.1f}s")
                logger.info(f"  Drift: {drift*60:.4f} °C/min, Std: {std:.3f} °C")
                return i
        
        logger.warning("Quasi-steady state not detected in data")
        return None
    
    def fit_exponential(self, time: np.ndarray, temp: np.ndarray) -> Tuple[float, float, Dict]:
        """
        Fit exponential approach model to temperature data.
        
        Parameters
        ----------
        time : array
            Time points (seconds from detection point)
        temp : array
            Temperature measurements
            
        Returns
        -------
        T_ss : float
            Estimated steady-state temperature
        sigma_T_ss : float
            Uncertainty in T_ss
        fit_info : dict
            Additional fit information
        """
        # Initial guesses
        T_ss_guess = temp[-1]  # Last temperature as guess
        A_guess = temp[0] - temp[-1]  # Temperature change
        tau_guess = (time[-1] - time[0]) / 3  # Rough time constant
        
        initial_guess = [T_ss_guess, A_guess, tau_guess]
        
        # Bounds to ensure physical behavior
        bounds = (
            [temp.min() - 10, -np.inf, 1],  # Lower bounds
            [temp.max() + 10, np.inf, np.inf]  # Upper bounds
        )
        
        try:
            # Perform fit
            popt, pcov = curve_fit(
                self.exponential_approach,
                time,
                temp,
                p0=initial_guess,
                bounds=bounds,
                maxfev=10000
            )
            
            T_ss, A, tau = popt
            sigma_T_ss = np.sqrt(pcov[0, 0])
            
            # Calculate R-squared
            residuals = temp - self.exponential_approach(time, *popt)
            ss_res = np.sum(residuals**2)
            ss_tot = np.sum((temp - np.mean(temp))**2)
            r_squared = 1 - (ss_res / ss_tot)
            
            # Calculate RMSE
            rmse = np.sqrt(np.mean(residuals**2))
            
            fit_info = {
                'T_ss': T_ss,
                'A': A,
                'tau': tau,
                'sigma': sigma_T_ss,
                'r_squared': r_squared,
                'rmse': rmse,
                'success': True
            }
            
            logger.info(f"Exponential fit: T_ss={T_ss:.3f}±{sigma_T_ss:.3f}°C, "
                       f"tau={tau:.1f}s, R²={r_squared:.4f}")
            
            return T_ss, sigma_T_ss, fit_info
            
        except Exception as e:
            logger.error(f"Exponential fit failed: {e}")
            # Fallback to simple average
            T_ss = np.mean(temp)
            sigma_T_ss = np.std(temp) / np.sqrt(len(temp))
            
            fit_info = {
                'T_ss': T_ss,
                'sigma': sigma_T_ss,
                'success': False,
                'error': str(e)
            }
            
            logger.warning(f"Using simple average instead: {T_ss:.3f}±{sigma_T_ss:.3f}°C")
            return T_ss, sigma_T_ss, fit_info
    
    def estimate_single_rtd(self, time: np.ndarray, temp: np.ndarray, 
                           rtd_name: str) -> Dict:
        """
        Estimate steady-state temperature for a single RTD.
        
        Parameters
        ----------
        time : array
            Time points (seconds)
        temp : array
            Temperature measurements
        rtd_name : str
            Name of RTD for logging
            
        Returns
        -------
        dict
            Results including T_ss, sigma, and fit info
        """
        logger.info(f"Processing {rtd_name}...")
        
        # Detect quasi-steady region
        idx_steady = self.detect_quasi_steady(time, temp)
        
        if idx_steady is None:
            logger.warning(f"{rtd_name}: Using last portion of data")
            # Use last 20 minutes as fallback
            fit_duration = self.fit_config['fit_window_minutes'] * 60
            idx_steady = max(0, len(time) - int(fit_duration / np.median(np.diff(time))))
        
        # Extract fit window
        fit_window_sec = self.fit_config['fit_window_minutes'] * 60
        time_fit_start = time[idx_steady]
        time_fit_end = time[-1]
        
        if (time_fit_end - time_fit_start) < fit_window_sec:
            # Use all data from idx_steady to end
            idx_fit_start = idx_steady
        else:
            # Use last fit_window_sec of steady region
            idx_fit_start = np.searchsorted(time, time_fit_end - fit_window_sec)
        
        time_fit = time[idx_fit_start:]
        temp_fit = temp[idx_fit_start:]
        
        logger.info(f"  Fit window: {len(temp_fit)} points, "
                   f"{time_fit[0]:.1f}s to {time_fit[-1]:.1f}s")
        
        # Check minimum data points
        min_points = self.fit_config['min_data_points']
        if len(temp_fit) < min_points:
            logger.warning(f"  Only {len(temp_fit)} points (min: {min_points})")
        
        # Normalize time for fitting (start from 0)
        time_fit_norm = time_fit - time_fit[0]
        
        # Perform exponential fit
        T_ss, sigma_T_ss, fit_info = self.fit_exponential(time_fit_norm, temp_fit)
        
        return {
            'T_steady_state': T_ss,
            'sigma': sigma_T_ss,
            'fit_info': fit_info,
            'idx_steady': idx_steady,
            'idx_fit_start': idx_fit_start,
            'time_fit': time_fit,
            'temp_fit': temp_fit
        }
    
    def estimate_all_rtds(self, data: Dict[str, np.ndarray]) -> Dict[str, Dict]:
        """
        Estimate steady-state temperatures for all RTDs.
        
        Parameters
        ----------
        data : dict
            Measurement data with 'time' and temperature arrays
            
        Returns
        -------
        dict
            Steady-state estimates for all RTDs
        """
        time = data['time']
        
        rtd_map = {
            'T_top_1': 'RTD Top 1',
            'T_top_2': 'RTD Top 2',
            'T_bot_1': 'RTD Bottom 1',
            'T_bot_2': 'RTD Bottom 2',
            'T_coupon': 'RTD Coupon'
        }
        
        results = {}
        
        for key, name in rtd_map.items():
            if key in data:
                results[key] = self.estimate_single_rtd(time, data[key], name)
        
        # Calculate averages for top and bottom planes
        if 'T_top_1' in results and 'T_top_2' in results:
            T_top_avg = (results['T_top_1']['T_steady_state'] + 
                        results['T_top_2']['T_steady_state']) / 2
            sigma_top = np.sqrt(results['T_top_1']['sigma']**2 + 
                               results['T_top_2']['sigma']**2) / 2
            results['T_top_avg'] = {
                'T_steady_state': T_top_avg,
                'sigma': sigma_top
            }
            logger.info(f"Average Top Plane: {T_top_avg:.3f}±{sigma_top:.3f}°C")
        
        if 'T_bot_1' in results and 'T_bot_2' in results:
            T_bot_avg = (results['T_bot_1']['T_steady_state'] + 
                        results['T_bot_2']['T_steady_state']) / 2
            sigma_bot = np.sqrt(results['T_bot_1']['sigma']**2 + 
                               results['T_bot_2']['sigma']**2) / 2
            results['T_bot_avg'] = {
                'T_steady_state': T_bot_avg,
                'sigma': sigma_bot
            }
            logger.info(f"Average Bottom Plane: {T_bot_avg:.3f}±{sigma_bot:.3f}°C")
        
        return results


def estimate_steady_state_temperatures(config: Dict, data: Dict[str, np.ndarray]) -> Dict[str, Dict]:
    """
    Convenience function to estimate steady-state temperatures.
    
    Parameters
    ----------
    config : dict
        Configuration dictionary
    data : dict
        Measurement data
        
    Returns
    -------
    dict
        Steady-state temperature estimates
    """
    estimator = SteadyStateEstimator(config)
    return estimator.estimate_all_rtds(data)