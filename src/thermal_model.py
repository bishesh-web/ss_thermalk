"""
Thermal model for heat flow through the fixture.

Implements forward model: parameters → predicted temperatures
"""

import numpy as np
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class ThermalModel:
    """Forward thermal model for steady-state heat conduction."""
    
    def __init__(self, config: Dict):
        """
        Initialize thermal model.
        
        Parameters
        ----------
        config : dict
            Configuration dictionary with material and geometry info
        """
        self.config = config
        self.materials = config['materials']
        self.geometry = config['geometry']
        
        # Spreader properties
        self.k_spreader = self.materials['spreader']['thermal_conductivity']
        self.L_spreader = self.geometry['spreader']['thickness']
        self.A_spreader = self.geometry['spreader']['area']
        
        # Coupon geometry
        self.L_coupon = self.materials['coupon']['thickness']
        self.A_coupon = self.materials['coupon']['area']
        
        logger.info("Thermal model initialized")
        logger.info(f"  Spreader: k={self.k_spreader} W/m-K, "
                   f"L={self.L_spreader*1000:.1f} mm, "
                   f"A={self.A_spreader*1e4:.1f} cm²")
        logger.info(f"  Coupon: L={self.L_coupon*1000:.1f} mm, "
                   f"A={self.A_coupon*1e4:.1f} cm²")
    
    def calculate_heat_through_spreader(self, T_top: float, T_bot: float) -> float:
        """
        Calculate heat flow through spreader using Fourier's law.
        
        Q = k * A * (T_hot - T_cold) / L
        
        Parameters
        ----------
        T_top : float
            Top plane temperature (°C)
        T_bot : float
            Bottom plane temperature (°C)
            
        Returns
        -------
        float
            Heat flow through spreader (W)
        """
        Q = self.k_spreader * self.A_spreader * (T_top - T_bot) / self.L_spreader
        return Q
    
    def calculate_coupon_temperature(self, T_bot: float, Q_coupon: float, 
                                    k_coupon: float) -> float:
        """
        Calculate coupon mid-plane temperature.
        
        From Fourier's law:
        Q = k * A * (T_bot - T_coupon) / L
        => T_coupon = T_bot - Q * L / (k * A)
        
        Parameters
        ----------
        T_bot : float
            Bottom plane temperature (°C)
        Q_coupon : float
            Heat flow through coupon (W)
        k_coupon : float
            Coupon thermal conductivity (W/m-K)
            
        Returns
        -------
        float
            Coupon temperature (°C)
        """
        delta_T = Q_coupon * self.L_coupon / (k_coupon * self.A_coupon)
        T_coupon = T_bot - delta_T
        return T_coupon
    
    def forward_model(self, Q_coupon: float, k_coupon: float,
                     T_top: float, T_bot: float) -> Dict[str, float]:
        """
        Complete forward model: predict all temperatures.
        
        Parameters
        ----------
        Q_coupon : float
            Heat flow through coupon (W)
        k_coupon : float
            Coupon thermal conductivity (W/m-K)
        T_top : float
            Top plane measured temperature (°C)
        T_bot : float
            Bottom plane measured temperature (°C)
            
        Returns
        -------
        dict
            Predicted temperatures and heat flows
        """
        # Calculate heat through spreader (cross-check)
        Q_spreader = self.calculate_heat_through_spreader(T_top, T_bot)
        
        # Calculate predicted coupon temperature
        T_coupon_pred = self.calculate_coupon_temperature(T_bot, Q_coupon, k_coupon)
        
        return {
            'Q_spreader': Q_spreader,
            'Q_coupon': Q_coupon,
            'T_top': T_top,
            'T_bot': T_bot,
            'T_coupon_pred': T_coupon_pred
        }
    
    def energy_balance_check(self, Q_heater: float, Q_spreader: float, 
                            Q_coupon: float) -> Dict[str, float]:
        """
        Check energy balance in the system.
        
        Q_heater = Q_loss + Q_coupon
        Q_spreader ≈ Q_coupon (should be close)
        
        Parameters
        ----------
        Q_heater : float
            Heater power (W)
        Q_spreader : float
            Heat through spreader (W)
        Q_coupon : float
            Heat through coupon (W)
            
        Returns
        -------
        dict
            Energy balance metrics
        """
        Q_loss = Q_heater - Q_coupon
        loss_fraction = Q_loss / Q_heater if Q_heater > 0 else 0
        
        spreader_coupon_diff = abs(Q_spreader - Q_coupon)
        relative_diff = spreader_coupon_diff / Q_coupon if Q_coupon > 0 else 0
        
        return {
            'Q_heater': Q_heater,
            'Q_spreader': Q_spreader,
            'Q_coupon': Q_coupon,
            'Q_loss': Q_loss,
            'loss_fraction': loss_fraction,
            'spreader_coupon_diff': spreader_coupon_diff,
            'relative_diff': relative_diff
        }