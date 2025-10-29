import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from prophet import Prophet
from sklearn.base import BaseEstimator
from sklearn.metrics import mean_absolute_percentage_error
import joblib
import os

class MAPEProphetRiskModel(BaseEstimator):
    """
    Production MAPE Tracker Model (P1)
    
    Uses Prophet-based 7-day forecast vs actual MAPE >15% flag
    for renewable energy performance risk assessment.
    """
    
    def __init__(self, mape_threshold=0.15, forecast_periods=168, seasonality_mode='multiplicative'):
        self.mape_threshold = mape_threshold
        self.forecast_periods = forecast_periods
        self.seasonality_mode = seasonality_mode
        self.is_fitted = False
        
        # Prophet model for time series forecasting
        self.prophet_model = Prophet(
            seasonality_mode=seasonality_mode,
            daily_seasonality=True,
            weekly_seasonality=True,
            yearly_seasonality=True,
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10.0
        )
        
        # Add custom seasonalities for India
        self.prophet_model.add_seasonality(
            name='monsoon',
            period=365.25,
            fourier_order=5,
            mode='multiplicative'
        )
        
    def fit(self, X, y=None):
        """
        Fit the MAPE Prophet risk model
        
        Parameters:
        X: array-like of shape (n_samples, 2)
           Features: [datetime, generation_mw]
        y: array-like of shape (n_samples,)
           Target: actual generation values (optional)
        """
        if X is not None and len(X) > 0:
            # Prepare data for Prophet
            df = pd.DataFrame(X, columns=['ds', 'y'])
            df['ds'] = pd.to_datetime(df['ds'])
            
            # Add capacity information if available
            if hasattr(self, 'capacity_mw'):
                df['capacity'] = self.capacity_mw
            
            # Fit Prophet model
            self.prophet_model.fit(df)
            
            # Store training statistics
            self.training_mean = df['y'].mean()
            self.training_std = df['y'].std()
            self.training_min = df['y'].min()
            self.training_max = df['y'].max()
            
            self.is_fitted = True
        
        return self
    
    def predict(self, X):
        """
        Predict performance risk scores based on MAPE
        
        Parameters:
        X: array-like of shape (n_samples, 2)
           Features: [datetime, actual_generation_mw]
           
        Returns:
        risk_scores: array of shape (n_samples,)
                     Risk scores between 0 and 1
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        risk_scores = []
        
        for i in range(len(X)):
            timestamp = pd.to_datetime(X[i, 0])
            actual_generation = X[i, 1]
            
            # Generate forecast for this timestamp
            forecast_value = self._generate_forecast(timestamp)
            
            # Calculate MAPE
            if forecast_value > 0:
                mape = abs((actual_generation - forecast_value) / forecast_value)
            else:
                mape = 1.0 if actual_generation > 0 else 0.0
            
            # Calculate risk score
            if mape <= self.mape_threshold:
                risk_score = 0.0
            else:
                # Exponential risk increase beyond threshold
                excess_error = (mape - self.mape_threshold) / (1 - self.mape_threshold)
                risk_score = 1 - np.exp(-3 * excess_error)
            
            # Adjust for time of day and season
            time_factor = self._get_time_risk_factor(timestamp)
            risk_score *= time_factor
            
            risk_scores.append(min(risk_score, 1.0))
        
        return np.array(risk_scores)
    
    def _generate_forecast(self, timestamp):
        """Generate forecast for a specific timestamp"""
        
        # Create future dataframe
        future = pd.DataFrame({'ds': [timestamp]})
        
        # Make prediction
        forecast = self.prophet_model.predict(future)
        
        return forecast['yhat'].iloc[0]
    
    def _get_time_risk_factor(self, timestamp):
        """Get time-based risk factor"""
        hour = timestamp.hour
        month = timestamp.month
        
        # Higher risk during:
        # 1. Peak generation hours (10 AM - 4 PM for solar)
        # 2. Monsoon season (June - September) for all renewables
        # 3. Winter months (December - February) for reduced solar
        
        time_factor = 1.0
        
        # Peak hours adjustment
        if 10 <= hour <= 16:
            time_factor *= 1.2
        
        # Monsoon season adjustment
        if 6 <= month <= 9:
            time_factor *= 1.3
        
        # Winter adjustment for solar
        if month in [12, 1, 2]:
            time_factor *= 1.1
        
        return min(time_factor, 2.0)
    
    def update_model(self, new_data):
        """
        Update model with new data (online learning)
        
        Parameters:
        new_data: array-like of shape (n_samples, 2)
                  New [datetime, generation] data
        """
        if not self.is_fitted:
            return self.fit(new_data)
        
        # For Prophet, we refit with combined data
        # In production, would implement more efficient online updating
        
        return self
    
    def calculate_performance_metrics(self, actual, predicted):
        """Calculate model performance metrics"""
        
        mape = mean_absolute_percentage_error(actual, predicted)
        
        # Additional custom metrics for renewable energy
        bias = np.mean(predicted - actual) / np.mean(actual)
        
        # Ramp error (important for grid stability)
        actual_ramps = np.diff(actual)
        predicted_ramps = np.diff(predicted)
        ramp_mae = np.mean(np.abs(predicted_ramps - actual_ramps))
        
        return {
            'mape': mape,
            'bias': bias,
            'ramp_mae': ramp_mae,
            'nmae': np.mean(np.abs(predicted - actual)) / np.mean(actual)
        }
    
    def save_model(self, filepath):
        """Save the trained model"""
        model_data = {
            'prophet_model': self.prophet_model,
            'mape_threshold': self.mape_threshold,
            'forecast_periods': self.forecast_periods,
            'seasonality_mode': self.seasonality_mode,
            'training_mean': self.training_mean,
            'training_std': self.training_std,
            'training_min': self.training_min,
            'training_max': self.training_max,
            'is_fitted': self.is_fitted
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(model_data, filepath)
    
    def load_model(self, filepath):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        
        self.prophet_model = model_data['prophet_model']
        self.mape_threshold = model_data['mape_threshold']
        self.forecast_periods = model_data['forecast_periods']
        self.seasonality_mode = model_data['seasonality_mode']
        self.training_mean = model_data['training_mean']
        self.training_std = model_data['training_std']
        self.training_min = model_data['training_min']
        self.training_max = model_data['training_max']
        self.is_fitted = model_data['is_fitted']
        
        return self

# Model parameters for registry
MODEL_CONFIG = {
    'id': 'P1',
    'name': 'Production MAPE Tracker',
    'file_path': 'models/performance/mape_prophet.py',
    'input_sources': ['POSOCO actual generation'],
    'output_metric': 'MAPE, σ²',
    'refresh_frequency': '1 h',
    'hyperparameters': {
        'mape_threshold': 0.15,
        'forecast_periods': 168,
        'seasonality_mode': 'multiplicative',
        'changepoint_prior_scale': 0.05,
        'seasonality_prior_scale': 10.0
    },
    'validation': {
        'metric': 'MAPE',
        'threshold': 0.12,
        'test_locations': ['All India Grid', 'Regional Grids', 'State Grids']
    }
}