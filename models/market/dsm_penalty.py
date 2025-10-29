import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import joblib
import os

class DSMPenaltyRiskModel(BaseEstimator):
    """
    Deviation Settlement Mechanism (DSM) Penalty Predictor (M1)
    
    Predicts expected INR/MWh penalties for renewable energy assets
    based on grid conditions and market dynamics.
    """
    
    def __init__(self, penalty_threshold=500, n_estimators=100):
        self.penalty_threshold = penalty_threshold  # INR/MWh
        self.n_estimators = n_estimators
        
        # Random Forest model for DSM penalty prediction
        self.rf_model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        
        self.scaler = StandardScaler()
        self.is_fitted = False
        
        # Historical DSM statistics for India
        self.historical_avg_penalty = 250  # INR/MWh
        self.historical_std_penalty = 150  # INR/MWh
        
    def fit(self, X, y=None):
        """
        Fit the DSM penalty risk model
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Features: [grid_frequency, demand_supply_gap, renewable_penetration, 
                     time_of_day, day_of_week, region_code]
        y: array-like of shape (n_samples,)
           Target: DSM penalty rates (INR/MWh)
        """
        if X is not None and y is not None:
            # Prepare features
            X_scaled = self.scaler.fit_transform(X)
            
            # Fit Random Forest model
            self.rf_model.fit(X_scaled, y)
            
            # Store training statistics
            self.training_mean = np.mean(y)
            self.training_std = np.std(y)
            self.penalty_percentiles = np.percentile(y, [10, 25, 50, 75, 90])
            
            self.is_fitted = True
        
        return self
    
    def predict(self, X):
        """
        Predict DSM penalty risk scores
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Current grid and market conditions
           
        Returns:
        risk_scores: array of shape (n_samples,)
                     Risk scores between 0 and 1
        """
        if not self.is_fitted:
            # Use baseline prediction if model not fitted
            return self._baseline_predict(X)
        
        # Predict DSM penalties
        X_scaled = self.scaler.transform(X)
        predicted_penalties = self.rf_model.predict(X_scaled)
        
        # Convert penalties to risk scores
        risk_scores = []
        
        for penalty in predicted_penalties:
            # Normalize penalty to risk score
            if penalty <= self.historical_avg_penalty:
                risk_score = 0.0
            elif penalty <= self.penalty_threshold:
                # Linear increase in risk
                risk_score = (penalty - self.historical_avg_penalty) / (self.penalty_threshold - self.historical_avg_penalty) * 0.5
            else:
                # Exponential increase in risk beyond threshold
                excess_penalty = penalty - self.penalty_threshold
                risk_score = 0.5 + 0.5 * (1 - np.exp(-excess_penalty / 200))
            
            risk_scores.append(min(risk_score, 1.0))
        
        return np.array(risk_scores)
    
    def _baseline_predict(self, X):
        """Baseline prediction when model is not fitted"""
        risk_scores = []
        
        for i in range(len(X)):
            features = X[i]
            
            # Simple baseline based on key factors
            frequency_deviation = abs(features[0] - 50.0)  # From 50 Hz
            demand_gap = abs(features[1])  # Demand-supply gap
            renewable_penetration = features[2]  # Renewable penetration percentage
            
            # Calculate baseline risk
            frequency_risk = min(frequency_deviation / 0.5, 1.0)  # 0.5 Hz deviation = high risk
            demand_risk = min(demand_gap / 5000, 1.0)  # 5000 MW gap = high risk
            renewable_risk = renewable_penetration / 100.0  # Higher renewable = higher variability risk
            
            # Weighted combination
            baseline_risk = (frequency_risk * 0.4 + demand_risk * 0.3 + renewable_risk * 0.3)
            
            risk_scores.append(baseline_risk)
        
        return np.array(risk_scores)
    
    def predict_penalty_rate(self, X):
        """
        Predict actual DSM penalty rates
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Grid and market conditions
           
        Returns:
        penalty_rates: array of shape (n_samples,)
                       Predicted penalty rates in INR/MWh
        """
        if not self.is_fitted:
            # Return historical average if model not fitted
            return np.full(len(X), self.historical_avg_penalty)
        
        X_scaled = self.scaler.transform(X)
        predicted_penalties = self.rf_model.predict(X_scaled)
        
        # Ensure non-negative penalties
        return np.maximum(predicted_penalties, 0)
    
    def get_feature_importance(self):
        """Get feature importance from the trained model"""
        if not self.is_fitted:
            return None
        
        return self.rf_model.feature_importances_
    
    def calculate_economic_impact(self, generation_mw, penalty_rate_inr_mwh, duration_hours=1):
        """
        Calculate economic impact of DSM penalties
        
        Parameters:
        generation_mw: float
                      Expected generation in MW
        penalty_rate_inr_mwh: float
                            DSM penalty rate in INR/MWh
        duration_hours: float
                       Duration in hours
        
        Returns:
        economic_impact: dict
                        Economic impact breakdown
        """
        # Calculate potential penalty
        expected_penalty_inr = generation_mw * penalty_rate_inr_mwh * duration_hours
        
        # Risk-based adjustment
        risk_adjusted_penalty = expected_penalty_inr * 0.5  # Assume 50% probability of deviation
        
        # Calculate opportunity cost
        avg_market_price_inr_mwh = 4000  # Average market price in INR/MWh
        opportunity_cost = generation_mw * avg_market_price_inr_mwh * duration_hours
        
        return {
            'expected_penalty_inr': expected_penalty_inr,
            'risk_adjusted_penalty_inr': risk_adjusted_penalty,
            'opportunity_cost_inr': opportunity_cost,
            'net_risk_cost_inr': risk_adjusted_penalty + opportunity_cost * 0.1,  # 10% of opportunity cost
            'penalty_rate_inr_mwh': penalty_rate_inr_mwh,
            'generation_mw': generation_mw,
            'duration_hours': duration_hours
        }
    
    def get_regional_adjustments(self, region_code):
        """Get regional adjustments for DSM penalties"""
        
        # Regional adjustments based on grid stability and renewable penetration
        regional_factors = {
            'NR': 1.2,  # Northern Region - high renewable penetration
            'WR': 1.0,  # Western Region - baseline
            'SR': 1.3,  # Southern Region - high renewable, grid constraints
            'ER': 0.9,  # Eastern Region - stable grid, less renewable
            'NER': 0.8  # North-Eastern Region - stable grid
        }
        
        return regional_factors.get(region_code, 1.0)
    
    def save_model(self, filepath):
        """Save the trained model"""
        model_data = {
            'rf_model': self.rf_model,
            'scaler': self.scaler,
            'penalty_threshold': self.penalty_threshold,
            'n_estimators': self.n_estimators,
            'historical_avg_penalty': self.historical_avg_penalty,
            'historical_std_penalty': self.historical_std_penalty,
            'penalty_percentiles': self.penalty_percentiles,
            'training_mean': self.training_mean,
            'training_std': self.training_std,
            'is_fitted': self.is_fitted
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(model_data, filepath)
    
    def load_model(self, filepath):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        
        self.rf_model = model_data['rf_model']
        self.scaler = model_data['scaler']
        self.penalty_threshold = model_data['penalty_threshold']
        self.n_estimators = model_data['n_estimators']
        self.historical_avg_penalty = model_data['historical_avg_penalty']
        self.historical_std_penalty = model_data['historical_std_penalty']
        self.penalty_percentiles = model_data['penalty_percentiles']
        self.training_mean = model_data['training_mean']
        self.training_std = model_data['training_std']
        self.is_fitted = model_data['is_fitted']
        
        return self

# Model parameters for registry
MODEL_CONFIG = {
    'id': 'M1',
    'name': 'DSM Penalty Predictor',
    'file_path': 'models/market/dsm_penalty.py',
    'input_sources': ['POSOCO DSM JSON'],
    'output_metric': 'Expected INR/MWh',
    'refresh_frequency': '1 h',
    'hyperparameters': {
        'penalty_threshold': 500,
        'n_estimators': 100,
        'max_depth': 10,
        'historical_avg_penalty': 250
    },
    'validation': {
        'metric': 'MAPE',
        'threshold': 0.12,
        'test_period': '2022-23',
        'backcast_validation': True
    }
}