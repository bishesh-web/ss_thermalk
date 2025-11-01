"""
Data processing module for thermal test data.

Handles CSV loading, cleaning, timestamp conversion, and NaN removal.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataProcessor:
    """Process raw thermal test data from CSV files."""
    
    def __init__(self, config: Dict):
        """
        Initialize data processor.
        
        Parameters
        ----------
        config : dict
            Configuration dictionary with data file paths and column mappings
        """
        self.config = config
        self.data_config = config['data']
        self.column_map = config['data']['columns']
        
    def load_csv(self, filepath: str) -> pd.DataFrame:
        """
        Load CSV file with error handling.
        
        Parameters
        ----------
        filepath : str
            Path to CSV file
            
        Returns
        -------
        pd.DataFrame
            Loaded data
        """
        filepath = Path(filepath)
        
        if not filepath.exists():
            raise FileNotFoundError(f"CSV file not found: {filepath}")
        
        logger.info(f"Loading CSV: {filepath}")
        
        try:
            df = pd.read_csv(filepath)
            logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")
            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
            raise
    
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove NaN values and invalid data.
        
        Parameters
        ----------
        df : pd.DataFrame
            Raw data
            
        Returns
        -------
        pd.DataFrame
            Cleaned data
        """
        initial_rows = len(df)
        
        # Remove rows with any NaN in critical columns
        critical_cols = [
            self.column_map['rtd_top_1'],
            self.column_map['rtd_top_2'],
            self.column_map['rtd_bot_1'],
            self.column_map['rtd_bot_2'],
            self.column_map['rtd_coupon'],
        ]
        
        df_clean = df.dropna(subset=critical_cols)
        
        rows_removed = initial_rows - len(df_clean)
        if rows_removed > 0:
            logger.warning(f"Removed {rows_removed} rows with NaN values")
        
        # Remove non-physical temperatures (sanity check)
        temp_cols = critical_cols
        for col in temp_cols:
            invalid = (df_clean[col] < -50) | (df_clean[col] > 300)
            if invalid.any():
                logger.warning(f"Removing {invalid.sum()} rows with invalid {col}")
                df_clean = df_clean[~invalid]
        
        logger.info(f"Data cleaned: {len(df_clean)} rows remaining")
        return df_clean
    
    def convert_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert timestamps to seconds from start.
        
        Parameters
        ----------
        df : pd.DataFrame
            Data with timestamp column
            
        Returns
        -------
        pd.DataFrame
            Data with 'time_sec' column
        """
        time_col = self.column_map['time']
        
        # Try to parse timestamps
        try:
            df['timestamp_dt'] = pd.to_datetime(df[time_col])
            
            # Convert to seconds from first timestamp
            first_time = df['timestamp_dt'].iloc[0]
            df['time_sec'] = (df['timestamp_dt'] - first_time).dt.total_seconds()
            
            logger.info(f"Converted timestamps: 0 to {df['time_sec'].iloc[-1]:.1f} seconds")
            
        except Exception as e:
            logger.warning(f"Could not parse timestamps: {e}")
            logger.info("Assuming timestamps are already in seconds")
            df['time_sec'] = df[time_col]
        
        return df
    
    def extract_measurement_data(self, df: pd.DataFrame) -> Dict[str, np.ndarray]:
        """
        Extract measurement arrays from DataFrame.
        
        Parameters
        ----------
        df : pd.DataFrame
            Processed data
            
        Returns
        -------
        dict
            Dictionary of measurement arrays
        """
        data = {
            'time': df['time_sec'].values,
            'T_top_1': df[self.column_map['rtd_top_1']].values,
            'T_top_2': df[self.column_map['rtd_top_2']].values,
            'T_bot_1': df[self.column_map['rtd_bot_1']].values,
            'T_bot_2': df[self.column_map['rtd_bot_2']].values,
            'T_coupon': df[self.column_map['rtd_coupon']].values,
        }
        
        # Optional: heater power from CSV
        if 'heater_power' in self.column_map and self.config['heater']['use_csv_power']:
            data['Q_heater'] = df[self.column_map['heater_power']].values
        else:
            data['Q_heater'] = np.full(len(df), self.config['heater']['nominal_power'])
        
        # Optional: coldplate temperature from CSV
        if 'coldplate_temp' in self.column_map and self.config['coldplate']['use_csv_temp']:
            data['T_coldplate'] = df[self.column_map['coldplate_temp']].values + 273.15  # Convert to K
        else:
            data['T_coldplate'] = np.full(len(df), self.config['coldplate']['temperature'])
        
        return data
    
    def process(self, filepath: str = None) -> Tuple[Dict[str, np.ndarray], pd.DataFrame]:
        """
        Complete processing pipeline.
        
        Parameters
        ----------
        filepath : str, optional
            CSV file path (uses config if not provided)
            
        Returns
        -------
        data : dict
            Processed measurement arrays
        df : pd.DataFrame
            Processed DataFrame
        """
        if filepath is None:
            filepath = self.data_config['input_csv']
        
        # Load
        df = self.load_csv(filepath)
        
        # Clean
        df = self.clean_data(df)
        
        # Convert timestamps
        df = self.convert_timestamps(df)
        
        # Extract data
        data = self.extract_measurement_data(df)
        
        logger.info("Data processing complete")
        logger.info(f"Time range: {data['time'][0]:.1f} to {data['time'][-1]:.1f} seconds")
        logger.info(f"Temperature ranges:")
        for key in ['T_top_1', 'T_bot_1', 'T_coupon']:
            logger.info(f"  {key}: {data[key].min():.2f} to {data[key].max():.2f} °C")
        
        return data, df


def load_and_process_data(config: Dict, filepath: str = None) -> Tuple[Dict[str, np.ndarray], pd.DataFrame]:
    """
    Convenience function to load and process thermal test data.
    
    Parameters
    ----------
    config : dict
        Configuration dictionary
    filepath : str, optional
        CSV file path
        
    Returns
    -------
    data : dict
        Processed measurement arrays
    df : pd.DataFrame
        Processed DataFrame
    """
    processor = DataProcessor(config)
    return processor.process(filepath)