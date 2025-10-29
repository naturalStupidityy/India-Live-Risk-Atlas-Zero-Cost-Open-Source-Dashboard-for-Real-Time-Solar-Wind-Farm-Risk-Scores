import pandas as pd
import numpy as np
from datetime import datetime
from celery import shared_task
import logging

logger = logging.getLogger(__name__)

@shared_task
def ingest_geo_data():
    """Ingest geo-hazard data from Indian sources"""
    
    # GSI landslide data
    ingest_landslide_data()
    
    # CWC flood alerts
    ingest_flood_data()
    
    # Cyclone tracking data
    ingest_cyclone_data()
    
    return "Geo-hazard data ingestion completed"

def ingest_landslide_data():
    """Ingest GSI landslide hazard data"""
    try:
        # Sample landslide-prone areas in India
        landslide_areas = [
            {'name': 'Western Ghats', 'lat': 10.5, 'lon': 76.5, 'risk_level': 'High', 'probability': 0.8},
            {'name': 'Himalayan Region', 'lat': 30.0, 'lon': 78.0, 'risk_level': 'Very High', 'probability': 0.9},
            {'name': 'Eastern Ghats', 'lat': 17.0, 'lon': 80.0, 'risk_level': 'Medium', 'probability': 0.5},
            {'name': 'Nilgiri Hills', 'lat': 11.4, 'lon': 76.7, 'risk_level': 'High', 'probability': 0.7},
            {'name': 'Khasi Hills', 'lat': 25.5, 'lon': 91.5, 'risk_level': 'Medium', 'probability': 0.6},
            {'name': 'Aravalli Range', 'lat': 25.0, 'lon': 73.5, 'risk_level': 'Low', 'probability': 0.3}
        ]
        
        df = pd.DataFrame(landslide_areas)
        df['timestamp'] = datetime.now()
        df['hazard_type'] = 'landslide'
        
        filepath = f"/app/data/geo/landslide_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved landslide data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting landslide data: {e}")

def ingest_flood_data():
    """Ingest CWC flood alert data"""
    try:
        # Sample flood-prone river basins in India
        flood_areas = [
            {'name': 'Ganga Basin', 'lat': 25.0, 'lon': 85.0, 'river': 'Ganga', 'alert_level': 'High', 'water_level': 5.2},
            {'name': 'Brahmaputra Basin', 'lat': 26.0, 'lon': 91.0, 'river': 'Brahmaputra', 'alert_level': 'Very High', 'water_level': 6.8},
            {'name': 'Godavari Basin', 'lat': 18.0, 'lon': 80.0, 'river': 'Godavari', 'alert_level': 'Medium', 'water_level': 3.5},
            {'name': 'Krishna Basin', 'lat': 16.0, 'lon': 78.0, 'river': 'Krishna', 'alert_level': 'Medium', 'water_level': 3.2},
            {'name': 'Narmada Basin', 'lat': 22.0, 'lon': 73.0, 'river': 'Narmada', 'alert_level': 'Low', 'water_level': 2.1},
            {'name': 'Cauvery Basin', 'lat': 12.0, 'lon': 77.0, 'river': 'Cauvery', 'alert_level': 'Medium', 'water_level': 2.8}
        ]
        
        df = pd.DataFrame(flood_areas)
        df['timestamp'] = datetime.now()
        df['hazard_type'] = 'flood'
        
        filepath = f"/app/data/geo/flood_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved flood data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting flood data: {e}")

def ingest_cyclone_data():
    """Ingest IMD cyclone tracking data"""
    try:
        # Sample cyclone tracking data
        cyclone_data = [
            {'name': 'Cyclone 01', 'lat': 14.0, 'lon': 88.0, 'wind_speed': 120, 'pressure': 985, 'category': 'Severe Cyclonic Storm'},
            {'name': 'Cyclone 02', 'lat': 12.5, 'lon': 85.5, 'wind_speed': 80, 'pressure': 995, 'category': 'Cyclonic Storm'},
            {'name': 'Cyclone 03', 'lat': 16.0, 'lon': 92.0, 'wind_speed': 65, 'pressure': 1000, 'category': 'Deep Depression'}
        ]
        
        df = pd.DataFrame(cyclone_data)
        df['timestamp'] = datetime.now()
        df['hazard_type'] = 'cyclone'
        
        filepath = f"/app/data/geo/cyclone_{datetime.now().strftime('%Y%m%d%H%M')}.parquet"
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_parquet(filepath)
        
        logger.info(f"Saved cyclone data to {filepath}")
        
    except Exception as e:
        logger.error(f"Error ingesting cyclone data: {e}")

def calculate_asset_proximity_risk(asset_lat, asset_lon, hazard_data):
    """Calculate proximity-based risk score for assets"""
    
    # Calculate distances to hazard zones
    distances = []
    for _, hazard in hazard_data.iterrows():
        distance = haversine_distance(asset_lat, asset_lon, hazard['lat'], hazard['lon'])
        distances.append({
            'hazard_type': hazard['hazard_type'],
            'distance_km': distance,
            'risk_level': hazard.get('risk_level', 'Unknown'),
            'probability': hazard.get('probability', 0.5)
        })
    
    return distances

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate haversine distance between two points"""
    R = 6371  # Earth's radius in kilometers
    
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    
    return R * c