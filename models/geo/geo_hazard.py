import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from geopy.distance import geodesic
import joblib
import os

class GeoHazardRiskModel(BaseEstimator):
    """
    Multi-hazard Distance Risk Model (G1)
    
    Calculates weighted distance scores for geo-hazards
    affecting renewable energy assets in India.
    """
    
    def __init__(self, max_distance_km=100, hazard_weights=None):
        self.max_distance_km = max_distance_km
        
        # Default hazard weights (based on historical impact on Indian infrastructure)
        self.hazard_weights = hazard_weights or {
            'landslide': 0.8,
            'flood': 0.7,
            'cyclone': 0.9,
            'earthquake': 0.6,
            'lightning': 0.4
        }
        
        # Hazard intensity decay functions
        self.hazard_decay = {
            'landslide': {'type': 'exponential', 'decay_factor': 0.1},
            'flood': {'type': 'linear', 'decay_factor': 0.05},
            'cyclone': {'type': 'power_law', 'decay_factor': 2.0},
            'earthquake': {'type': 'exponential', 'decay_factor': 0.05},
            'lightning': {'type': 'linear', 'decay_factor': 0.1}
        }
        
        self.is_fitted = False
        
    def fit(self, X, y=None):
        """
        Fit the geo-hazard risk model
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Features: [asset_lat, asset_lon, hazard_lat, hazard_lon, hazard_type, hazard_intensity]
        y: array-like of shape (n_samples,)
           Target: historical damage scores (0-1)
        """
        if y is not None:
            # Fit distance-intensity relationship
            self._fit_distance_intensity_model(X, y)
            self.is_fitted = True
        
        return self
    
    def predict(self, X):
        """
        Predict geo-hazard risk scores
        
        Parameters:
        X: array-like of shape (n_samples, n_features)
           Asset locations and hazard information
           
        Returns:
        risk_scores: array of shape (n_samples,)
                     Risk scores between 0 and 1
        """
        risk_scores = []
        
        for i in range(len(X)):
            asset_lat, asset_lon = X[i, 0], X[i, 1]
            
            # Calculate risk from each hazard type
            total_risk = 0.0
            total_weight = 0.0
            
            # Get hazard data for this location
            hazard_data = self._get_hazard_data_for_location(asset_lat, asset_lon)
            
            for hazard_type, hazard_info in hazard_data.items():
                if hazard_info['distance_km'] <= self.max_distance_km:
                    # Calculate hazard-specific risk
                    hazard_risk = self._calculate_hazard_risk(
                        hazard_info['distance_km'],
                        hazard_info['intensity'],
                        hazard_type
                    )
                    
                    # Apply hazard weight
                    weight = self.hazard_weights.get(hazard_type, 0.5)
                    total_risk += hazard_risk * weight
                    total_weight += weight
            
            # Normalize by total weight
            if total_weight > 0:
                final_risk = total_risk / total_weight
            else:
                final_risk = 0.0
            
            risk_scores.append(min(final_risk, 1.0))
        
        return np.array(risk_scores)
    
    def _get_hazard_data_for_location(self, lat, lon):
        """Get hazard data for a specific location"""
        
        # This would typically query a hazard database
        # For demonstration, we'll use sample hazard data
        
        hazard_data = {
            'landslide': {
                'distance_km': self._sample_distance(lat, lon, 'landslide'),
                'intensity': self._sample_intensity('landslide')
            },
            'flood': {
                'distance_km': self._sample_distance(lat, lon, 'flood'),
                'intensity': self._sample_intensity('flood')
            },
            'cyclone': {
                'distance_km': self._sample_distance(lat, lon, 'cyclone'),
                'intensity': self._sample_intensity('cyclone')
            },
            'earthquake': {
                'distance_km': self._sample_distance(lat, lon, 'earthquake'),
                'intensity': self._sample_intensity('earthquake')
            },
            'lightning': {
                'distance_km': self._sample_distance(lat, lon, 'lightning'),
                'intensity': self._sample_intensity('lightning')
            }
        }
        
        return hazard_data
    
    def _sample_distance(self, lat, lon, hazard_type):
        """Sample distance to nearest hazard of given type"""
        
        # Base distances for different hazard types in India
        base_distances = {
            'landslide': 50,    # Average distance to landslide-prone areas
            'flood': 30,        # Average distance to flood-prone rivers
            'cyclone': 100,     # Average distance to cyclone tracks
            'earthquake': 80,   # Average distance to seismic zones
            'lightning': 20     # Average distance to lightning hotspots
        }
        
        base_distance = base_distances.get(hazard_type, 50)
        
        # Add some random variation
        variation = np.random.normal(0, base_distance * 0.3)
        distance = max(0, base_distance + variation)
        
        return distance
    
    def _sample_intensity(self, hazard_type):
        """Sample hazard intensity"""
        
        # Intensity distributions for different hazards
        intensity_distributions = {
            'landslide': {'mean': 0.6, 'std': 0.2},    # 0-1 scale
            'flood': {'mean': 0.5, 'std': 0.25},       # 0-1 scale
            'cyclone': {'mean': 0.7, 'std': 0.2},      # 0-1 scale
            'earthquake': {'mean': 0.4, 'std': 0.3},   # 0-1 scale
            'lightning': {'mean': 0.3, 'std': 0.15}    # 0-1 scale
        }
        
        dist = intensity_distributions.get(hazard_type, {'mean': 0.5, 'std': 0.2})
        intensity = np.random.normal(dist['mean'], dist['std'])
        
        return max(0, min(1, intensity))
    
    def _calculate_hazard_risk(self, distance_km, intensity, hazard_type):
        """Calculate risk from a specific hazard"""
        
        decay_params = self.hazard_decay.get(hazard_type, {'type': 'exponential', 'decay_factor': 0.1})
        
        if decay_params['type'] == 'exponential':
            # Exponential decay
            distance_factor = np.exp(-decay_params['decay_factor'] * distance_km)
        elif decay_params['type'] == 'linear':
            # Linear decay
            distance_factor = max(0, 1 - decay_params['decay_factor'] * distance_km)
        elif decay_params['type'] == 'power_law':
            # Power law decay
            distance_factor = (1 + distance_km) ** (-decay_params['decay_factor'])
        else:
            distance_factor = 1.0
        
        # Combined risk = intensity * distance_factor
        risk = intensity * distance_factor
        
        return risk
    
    def _fit_distance_intensity_model(self, X, y):
        """Fit the distance-intensity relationship from historical data"""
        
        # This would analyze historical damage data to optimize decay parameters
        # For now, we'll use the predefined parameters
        
        pass
    
    def get_hazard_breakdown(self, lat, lon):
        """Get detailed hazard breakdown for a location"""
        
        hazard_data = self._get_hazard_data_for_location(lat, lon)
        breakdown = {}
        
        for hazard_type, info in hazard_data.items():
            risk = self._calculate_hazard_risk(info['distance_km'], info['intensity'], hazard_type)
            weight = self.hazard_weights.get(hazard_type, 0.5)
            
            breakdown[hazard_type] = {
                'distance_km': info['distance_km'],
                'intensity': info['intensity'],
                'raw_risk': risk,
                'weighted_risk': risk * weight,
                'weight': weight
            }
        
        return breakdown
    
    def save_model(self, filepath):
        """Save the trained model"""
        model_data = {
            'max_distance_km': self.max_distance_km,
            'hazard_weights': self.hazard_weights,
            'hazard_decay': self.hazard_decay,
            'is_fitted': self.is_fitted
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(model_data, filepath)
    
    def load_model(self, filepath):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        
        self.max_distance_km = model_data['max_distance_km']
        self.hazard_weights = model_data['hazard_weights']
        self.hazard_decay = model_data['hazard_decay']
        self.is_fitted = model_data['is_fitted']
        
        return self

# Model parameters for registry
MODEL_CONFIG = {
    'id': 'G1',
    'name': 'Multi-hazard Distance',
    'file_path': 'models/geo/geo_hazard.py',
    'input_sources': ['GSI', 'CWC', 'IMD cyclone'],
    'output_metric': 'weighted distance score',
    'refresh_frequency': '6 h',
    'hyperparameters': {
        'max_distance_km': 100,
        'hazard_weights': {
            'landslide': 0.8,
            'flood': 0.7,
            'cyclone': 0.9,
            'earthquake': 0.6,
            'lightning': 0.4
        }
    },
    'validation': {
        'metric': 'Correlation with insurance claims',
        'threshold': 0.7,
        'test_period': '2010-2023',
        'data_source': 'IRDAI handbook'
    }
}