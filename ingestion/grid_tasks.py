import requests
import pandas as pd
import json
from datetime import datetime
from celery import shared_task
import logging

logger = logging.getLogger(__name__)

@shared_task
def ingest_grid_data():
    """Ingest real-time grid data from POSOCO and other Indian sources"""
    
    # POSOCO real-time generation data
    ingest_posoco_data()
    
    # State-wise renewable generation
    ingest_state_renewable_data()
    
    # Grid frequency and stability metrics
    ingest_grid_stability_data()
    
    return "Grid data ingestion completed"

def ingest_posoco_data():
    """Ingest POSOCO real-time generation data"""
    try:
        # POSOCO provides real-time data through their portals
        # This would typically require API access or web scraping
        
        # Sample POSOCO data structure for Indian grid regions
        regions = ['NR', 'WR', 'SR', 'ER', 'NER']
        
        grid_data = {
            'timestamp': datetime.now(),
            'all_india_demand': None,
            'all_india_generation': None,
            'frequency': None,
            'regional_data': {}
        }
        
        # Sample data for demonstration
        for region in regions:
            grid_data['regional_data'][region] = {
                'demand_mw': np.random.normal(50000, 10000),  # Sample demand
                'generation_mw': np.random.normal(48000, 9500),  # Sample generation
                'renewable_mw': np.random.normal(15000, 5000),  # Sample renewable
                'solar_mw': np.random.normal(8000, 3000),  # Sample solar
                'wind_mw': np.random.normal(7000, 2500),  # Sample wind
            }
        
        # All-India aggregates
        grid_data['all_india_demand'] = sum([r['demand_mw'] for r in grid_data['regional_data'].values()])
        grid_data['all_india_generation'] = sum([r['generation_mw'] for r in grid_data['regional_data'].values()])
        grid_data['frequency'] = np.random.normal(50.0, 0.1)  # Sample frequency
        
        # Save to parquet
        df = pd.DataFrame([grid_data])
        filepath = f"/app/data/grid/posoco_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved POSOCO grid data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting POSOCO data: {e}")

def ingest_state_renewable_data():
    """Ingest state-wise renewable energy generation data"""
    try:
        # Major renewable energy states in India
        states = {
            'Gujarat': {'lat': 23.0225, 'lon': 72.5714, 'renewable_capacity': 18000},
            'Rajasthan': {'lat': 27.0238, 'lon': 74.2179, 'renewable_capacity': 15000},
            'Tamil Nadu': {'lat': 11.1271, 'lon': 78.6569, 'renewable_capacity': 16000},
            'Karnataka': {'lat': 15.3173, 'lon': 75.7139, 'renewable_capacity': 14000},
            'Maharashtra': {'lat': 19.7515, 'lon': 75.7139, 'renewable_capacity': 12000},
            'Andhra Pradesh': {'lat': 15.9129, 'lon': 79.7400, 'renewable_capacity': 8000},
            'Madhya Pradesh': {'lat': 22.9734, 'lon': 78.6569, 'renewable_capacity': 6000},
            'Telangana': {'lat': 18.1124, 'lon': 79.0193, 'renewable_capacity': 4000}
        }
        
        state_data = []
        for state, info in states.items():
            # Generate sample renewable generation data
            state_data.append({
                'timestamp': datetime.now(),
                'state': state,
                'lat': info['lat'],
                'lon': info['lon'],
                'renewable_capacity_mw': info['renewable_capacity'],
                'solar_generation_mw': np.random.normal(info['renewable_capacity'] * 0.4, info['renewable_capacity'] * 0.1),
                'wind_generation_mw': np.random.normal(info['renewable_capacity'] * 0.35, info['renewable_capacity'] * 0.15),
                'other_renewable_mw': np.random.normal(info['renewable_capacity'] * 0.25, info['renewable_capacity'] * 0.05),
                'capacity_utilization': np.random.normal(0.65, 0.15)
            })
        
        df = pd.DataFrame(state_data)
        filepath = f"/app/data/grid/state_renewable_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved state renewable data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting state renewable data: {e}")

def ingest_grid_stability_data():
    """Ingest grid stability and DSM (Deviation Settlement Mechanism) data"""
    try:
        # Sample DSM penalty data structure
        dsm_data = {
            'timestamp': datetime.now(),
            'all_india': {
                'dsm_rate_inr_mwh': np.random.normal(250, 50),
                'total_penalty_inr_million': np.random.normal(150, 30),
                'schedule_deviation_mw': np.random.normal(500, 200),
                'up_deviation_mw': np.random.normal(250, 100),
                'down_deviation_mw': np.random.normal(250, 100)
            },
            'regional_dsm': {
                'NR': {'dsm_rate': np.random.normal(280, 60), 'penalty': np.random.normal(40, 10)},
                'WR': {'dsm_rate': np.random.normal(220, 40), 'penalty': np.random.normal(35, 8)},
                'SR': {'dsm_rate': np.random.normal(260, 55), 'penalty': np.random.normal(45, 12)},
                'ER': {'dsm_rate': np.random.normal(240, 45), 'penalty': np.random.normal(30, 7)},
                'NER': {'dsm_rate': np.random.normal(200, 35), 'penalty': np.random.normal(25, 6)}
            }
        }
        
        # Save DSM data
        df = pd.DataFrame([dsm_data])
        filepath = f"/app/data/grid/dsm_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved DSM data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting DSM data: {e}")

import numpy as np