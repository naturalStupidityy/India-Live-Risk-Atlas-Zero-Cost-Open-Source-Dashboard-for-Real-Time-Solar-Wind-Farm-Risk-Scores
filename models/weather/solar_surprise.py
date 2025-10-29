import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.base import BaseEstimator
from sklearn.preprocessing import StandardScaler
import joblib
import os

class SolarSurpriseRiskModel(BaseEstimator):
    """
    Solar Irradiance Surprise Risk Model (S1)
    
    Predicts solar irradiance anomalies compared to forecasts
    for renewable energy assets in India.
    """
    
    def __init__(self, anomaly_threshold=0.3, forecast_horizon_hours=6):
        self.anomaly_threshold = anomaly_threshold
        self.forecast_horizon_hours = forecast_horizon_hours
        self.scaler = StandardScaler()
        self.is_fitted = False
        
        # Solar position parameters for India
        self.india_lat_range = (6.5, 37.5)
        self.india_lon_range = (68.0, 97.5)
        
    def fit(self, X, y=None):
        """
        Fit the solar surprise risk model
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Features: [ghi_forecast, cloud_cover, humidity, temperature, pressure, hour, day_of_year]
        y: array-like of shape (n_samples,)
           Target: actual GHI values
        """
        if y is not None:
            # Calculate forecast errors
            forecast_errors = y - X[:, 0]  # Actual - Forecast
            
            # Fit model on forecast errors
            self.scaler.fit(X)
            
            # Store error distribution parameters
            self.error_mean = np.mean(forecast_errors)
            self.error_std = np.std(forecast_errors)
            self.error_percentiles = np.percentile(forecast_errors, [5, 25, 50, 75, 95])
            
            self.is_fitted = True
        
        return self
    
    def predict(self, X):
        """
        Predict solar surprise risk scores
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Current conditions and forecasts
           
        Returns:
        risk_scores: array of shape (n_samples,)
                     Risk scores between 0 and 1
        """
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        risk_scores = []
        
        for i in range(len(X)):
            features = X[i]
            
            # Extract features
            ghi_forecast = features[0]
            cloud_cover = features[1]
            hour = features[5]
            day_of_year = features[6]
            
            # Calculate solar elevation angle
            solar_elevation = self._calculate_solar_elevation(features[5], features[6], features[7], features[8])
            
            # Predict GHI anomaly probability
            anomaly_prob = self._predict_anomaly_probability(features, solar_elevation)
            
            # Adjust for solar availability
            if solar_elevation < 0:  # Night time
                risk_score = 0.0
            else:
                # Higher risk during peak solar hours
                time_factor = self._get_time_factor(hour)
                risk_score = anomaly_prob * time_factor * (solar_elevation / 90.0)
            
            risk_scores.append(min(risk_score, 1.0))
        
        return np.array(risk_scores)
    
    def _calculate_solar_elevation(self, hour, day_of_year, lat, lon):
        """Calculate solar elevation angle"""
        # Simplified solar position calculation for India
        # In practice, would use more accurate solar position algorithms
        
        # Solar declination
        declination = 23.45 * np.sin(np.radians(360 * (284 + day_of_year) / 365))
        
        # Hour angle
        hour_angle = 15 * (hour - 12)
        
        # Solar elevation
        sin_elevation = (np.sin(np.radians(lat)) * np.sin(np.radians(declination)) + 
                        np.cos(np.radians(lat)) * np.cos(np.radians(declination)) * 
                        np.cos(np.radians(hour_angle)))
        
        elevation = np.degrees(np.arcsin(sin_elevation))
        return max(elevation, 0)
    
    def _predict_anomaly_probability(self, features, solar_elevation):
        """Predict probability of GHI anomaly"""
        
        # Extract key features
        ghi_forecast = features[0]
        cloud_cover = features[1]
        humidity = features[2]
        temperature = features[3]
        pressure = features[4]
        
        # Cloud cover is primary driver of GHI anomalies
        cloud_risk = self._calculate_cloud_risk(cloud_cover)
        
        # Humidity affects atmospheric attenuation
        humidity_risk = self._calculate_humidity_risk(humidity, temperature)
        
        # Pressure systems affect cloud formation
        pressure_risk = self._calculate_pressure_risk(pressure)
        
        # Combine risks
        total_risk = (cloud_risk * 0.6 + humidity_risk * 0.25 + pressure_risk * 0.15)
        
        # Adjust for forecast confidence
        if ghi_forecast > 800:  # High forecast - more risk of negative surprise
            total_risk *= 1.2
        elif ghi_forecast < 200:  # Low forecast - more risk of positive surprise
            total_risk *= 0.8
        
        return min(total_risk, 1.0)
    
    def _calculate_cloud_risk(self, cloud_cover):
        """Calculate risk from cloud cover"""
        if cloud_cover < 0.2:
            return 0.1  # Low risk with clear skies
        elif cloud_cover < 0.6:
            return 0.3  # Moderate risk with partial clouds
        elif cloud_cover < 0.8:
            return 0.6  # High risk with mostly cloudy
        else:
            return 0.9  # Very high risk with overcast skies
    
    def _calculate_humidity_risk(self, humidity, temperature):
        """Calculate risk from humidity"""
        # High humidity can indicate fog or haze
        if humidity > 0.8 and temperature < 25:
            return 0.7  # High risk of fog/haze
        elif humidity > 0.6:
            return 0.4  # Moderate risk
        else:
            return 0.1  # Low risk
    
    def _calculate_pressure_risk(self, pressure):
        """Calculate risk from atmospheric pressure"""
        # Low pressure systems often bring clouds and precipitation
        if pressure < 1000:  # Low pressure
            return 0.8
        elif pressure < 1013:  # Below average
            return 0.4
        else:  # High pressure - generally stable
            return 0.2
    
    def _get_time_factor(self, hour):
        """Get time-based risk factor"""
        # Higher risk during peak solar generation hours
        if 10 <= hour <= 14:  # Peak solar hours
            return 1.2
        elif 8 <= hour <= 16:  # Extended solar hours
            return 1.0
        else:  # Early morning/late afternoon
            return 0.7
    
    def save_model(self, filepath):
        """Save the trained model"""
        model_data = {
            'scaler': self.scaler,
            'error_mean': self.error_mean,
            'error_std': self.error_std,
            'error_percentiles': self.error_percentiles,
            'anomaly_threshold': self.anomaly_threshold,
            'forecast_horizon_hours': self.forecast_horizon_hours,
            'is_fitted': self.is_fitted
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(model_data, filepath)
    
    def load_model(self, filepath):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        
        self.scaler = model_data['scaler']
        self.error_mean = model_data['error_mean']
        self.error_std = model_data['error_std']
        self.error_percentiles = model_data['error_percentiles']
        self.anomaly_threshold = model_data['anomaly_threshold']
        self.forecast_horizon_hours = model_data['forecast_horizon_hours']
        self.is_fitted = model_data['is_fitted']
        
        return self

# Model parameters for registry
MODEL_CONFIG = {
    'id': 'S1',
    'name': 'Solar Irradiance Surprise',
    'file_path': 'models/weather/solar_surprise.py',
    'input_sources': ['IMD INSAT', 'GlobalSolarAtlas'],
    'output_metric': 'GHI anomaly vs forecast',
    'refresh_frequency': '30 min',
    'hyperparameters': {
        'anomaly_threshold': 0.3,
        'forecast_horizon_hours': 6,
        'solar_position_algorithm': 'simplified_PSA'
    },
    'validation': {
        'metric': 'Brier Score',
        'threshold': 0.15,
        'test_locations': ['Rajasthan Solar Parks', 'Gujarat Solar Parks', 'Karnataka Solar Parks']
    }
}