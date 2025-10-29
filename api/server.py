from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import redis
import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional
import os
import logging

# Import risk models
from models.weather.wind_ramp import WindRampRiskModel
from models.weather.solar_surprise import SolarSurpriseRiskModel
from models.performance.mape_prophet import MAPEProphetRiskModel
from models.geo.geo_hazard import GeoHazardRiskModel
from models.market.dsm_penalty import DSMPenaltyRiskModel

# Import data ingestion
from ingestion.weather_tasks import process_weather_features
from ingestion.grid_tasks import ingest_posoco_data
from ingestion.geo_tasks import calculate_asset_proximity_risk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="India Renewable Energy Risk Analytics API",
    description="Live risk tracking for Indian solar and wind assets",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis connection
redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
redis_client = redis.from_url(redis_url, decode_responses=True)

# Risk models
risk_models = {
    'wind_ramp': WindRampRiskModel(),
    'solar_surprise': SolarSurpriseRiskModel(),
    'performance_mape': MAPEProphetRiskModel(),
    'geo_hazard': GeoHazardRiskModel(),
    'dsm_penalty': DSMPenaltyRiskModel()
}

# Sample renewable energy assets in India
sample_assets = [
    {
        'id': 'GUJ_SOLAR_001',
        'name': 'Gujarat Solar Park 1',
        'type': 'solar',
        'capacity_mw': 100,
        'lat': 23.8583,
        'lon': 71.1970,
        'state': 'Gujarat',
        'commissioning_date': '2020-01-01'
    },
    {
        'id': 'RAJ_SOLAR_001',
        'name': 'Rajasthan Solar Park',
        'type': 'solar',
        'capacity_mw': 200,
        'lat': 27.0238,
        'lon': 74.2179,
        'state': 'Rajasthan',
        'commissioning_date': '2019-06-01'
    },
    {
        'id': 'TN_WIND_001',
        'name': 'Tamil Nadu Wind Farm',
        'type': 'wind',
        'capacity_mw': 150,
        'lat': 10.8505,
        'lon': 76.2711,
        'state': 'Tamil Nadu',
        'commissioning_date': '2018-03-01'
    },
    {
        'id': 'KAR_WIND_001',
        'name': 'Karnataka Wind Farm',
        'type': 'wind',
        'capacity_mw': 120,
        'lat': 14.5204,
        'lon': 75.7221,
        'state': 'Karnataka',
        'commissioning_date': '2019-09-01'
    }
]

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "India Renewable Energy Risk Analytics API",
        "version": "1.0.0",
        "endpoints": {
            "live_risk": "/now",
            "asset_risk": "/risk/{asset_id}",
            "all_risks": "/risks",
            "stream": "/stream",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Redis connection
        redis_client.ping()
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "redis_connected": True
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

@app.get("/now")
async def get_live_risk(
    asset_id: Optional[str] = Query(None, description="Specific asset ID"),
    risk_type: Optional[str] = Query(None, description="Specific risk type")
):
    """Get live risk scores for assets"""
    
    try:
        if asset_id:
            # Get risk for specific asset
            risk_data = await calculate_asset_risk(asset_id, risk_type)
            return {
                "asset_id": asset_id,
                "timestamp": datetime.now().isoformat(),
                "risk_scores": risk_data
            }
        else:
            # Get risks for all assets
            all_risks = {}
            for asset in sample_assets:
                all_risks[asset['id']] = await calculate_asset_risk(asset['id'], risk_type)
            
            return {
                "timestamp": datetime.now().isoformat(),
                "total_assets": len(sample_assets),
                "risk_scores": all_risks
            }
    
    except Exception as e:
        logger.error(f"Error calculating risk: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/risk/{asset_id}")
async def get_asset_risk(
    asset_id: str,
    risk_type: Optional[str] = Query(None, description="Specific risk type")
):
    """Get risk scores for a specific asset"""
    
    try:
        risk_data = await calculate_asset_risk(asset_id, risk_type)
        
        return {
            "asset_id": asset_id,
            "timestamp": datetime.now().isoformat(),
            "risk_scores": risk_data
        }
    
    except Exception as e:
        logger.error(f"Error calculating asset risk: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/risks")
async def get_all_risks():
    """Get risk scores for all assets"""
    
    try:
        all_risks = {}
        for asset in sample_assets:
            all_risks[asset['id']] = await calculate_asset_risk(asset['id'])
        
        # Calculate summary statistics
        max_risks = {}
        for risk_type in ['wind_ramp', 'solar_surprise', 'performance_mape', 'geo_hazard', 'dsm_penalty']:
            risks = [risks.get(risk_type, 0) for risks in all_risks.values()]
            max_risks[risk_type] = max(risks) if risks else 0
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_assets": len(sample_assets),
            "risk_scores": all_risks,
            "summary": {
                "max_risks": max_risks,
                "high_risk_assets": sum(1 for risks in all_risks.values() if max(risks.values()) > 0.7)
            }
        }
    
    except Exception as e:
        logger.error(f"Error calculating all risks: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stream")
async def stream_risk_updates():
    """Stream real-time risk updates using Server-Sent Events"""
    
    async def event_generator():
        while True:
            try:
                # Calculate current risks
                all_risks = {}
                for asset in sample_assets:
                    all_risks[asset['id']] = await calculate_asset_risk(asset['id'])
                
                # Create SSE event
                event_data = {
                    "timestamp": datetime.now().isoformat(),
                    "risk_scores": all_risks
                }
                
                yield f"data: {json.dumps(event_data)}\n\n"
                
                # Wait 15 seconds before next update
                await asyncio.sleep(15)
            
            except Exception as e:
                logger.error(f"Error in stream: {e}")
                yield f"data: {{\"error\": \"{str(e)}\"}}\n\n"
                await asyncio.sleep(15)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )

@app.get("/assets")
async def get_assets():
    """Get all renewable energy assets"""
    
    return {
        "assets": sample_assets,
        "total_count": len(sample_assets),
        "by_type": {
            "solar": len([a for a in sample_assets if a['type'] == 'solar']),
            "wind": len([a for a in sample_assets if a['type'] == 'wind'])
        }
    }

async def calculate_asset_risk(asset_id: str, risk_type: Optional[str] = None):
    """Calculate risk scores for a specific asset"""
    
    # Find asset
    asset = next((a for a in sample_assets if a['id'] == asset_id), None)
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset {asset_id} not found")
    
    # Get current conditions
    current_conditions = get_current_conditions(asset)
    
    risk_scores = {}
    
    # Calculate specific risk type or all risks
    if risk_type:
        if risk_type in risk_models:
            risk_scores[risk_type] = calculate_specific_risk(asset, risk_type, current_conditions)
    else:
        # Calculate all risk types
        for risk_name, model in risk_models.items():
            try:
                risk_scores[risk_name] = calculate_specific_risk(asset, risk_name, current_conditions)
            except Exception as e:
                logger.warning(f"Error calculating {risk_name} risk for {asset_id}: {e}")
                risk_scores[risk_name] = 0.0
    
    return risk_scores

def get_current_conditions(asset):
    """Get current conditions for risk calculation"""
    
    # Generate sample current conditions
    # In production, this would fetch real data from APIs
    
    return {
        'timestamp': datetime.now(),
        'wind_speed': np.random.normal(8.5, 2.0),  # m/s
        'wind_direction': np.random.normal(270, 30),  # degrees
        'ghi_forecast': np.random.normal(600, 200),  # W/m²
        'cloud_cover': np.random.uniform(0, 1),  # fraction
        'temperature': np.random.normal(30, 5),  # °C
        'humidity': np.random.uniform(0.3, 0.9),  # fraction
        'pressure': np.random.normal(1013, 20),  # hPa
        'grid_frequency': np.random.normal(50.0, 0.1),  # Hz
        'demand_supply_gap': np.random.normal(0, 1000),  # MW
        'renewable_penetration': np.random.uniform(0.1, 0.4),  # fraction
        'hour': datetime.now().hour,
        'day_of_year': datetime.now().timetuple().tm_yday
    }

def calculate_specific_risk(asset, risk_type, conditions):
    """Calculate a specific risk type for an asset"""
    
    model = risk_models[risk_type]
    
    if risk_type == 'wind_ramp':
        # Wind ramp risk (only for wind assets)
        if asset['type'] != 'wind':
            return 0.0
        
        features = np.array([
            conditions['wind_speed'],
            conditions['wind_direction'],
            conditions['pressure'],
            conditions['temperature'],
            conditions['humidity']
        ]).reshape(1, -1)
        
        return float(model.predict(features)[0])
    
    elif risk_type == 'solar_surprise':
        # Solar surprise risk (only for solar assets)
        if asset['type'] != 'solar':
            return 0.0
        
        features = np.array([
            conditions['ghi_forecast'],
            conditions['cloud_cover'],
            conditions['humidity'],
            conditions['temperature'],
            conditions['pressure'],
            conditions['hour'],
            conditions['day_of_year'],
            asset['lat'],
            asset['lon']
        ]).reshape(1, -1)
        
        return float(model.predict(features)[0])
    
    elif risk_type == 'performance_mape':
        # Performance MAPE risk
        # Generate sample historical data
        sample_generation = asset['capacity_mw'] * np.random.uniform(0.3, 0.8)
        features = np.array([
            conditions['timestamp'],
            sample_generation
        ]).reshape(1, -1)
        
        return float(model.predict(features)[0])
    
    elif risk_type == 'geo_hazard':
        # Geo-hazard risk
        features = np.array([
            asset['lat'],
            asset['lon']
        ]).reshape(1, -1)
        
        return float(model.predict(features)[0])
    
    elif risk_type == 'dsm_penalty':
        # DSM penalty risk
        features = np.array([
            conditions['grid_frequency'],
            conditions['demand_supply_gap'],
            conditions['renewable_penetration'],
            conditions['hour'],
            datetime.now().weekday(),  # day_of_week
            1 if asset['state'] in ['Tamil Nadu', 'Karnataka', 'Andhra Pradesh'] else 2  # region_code
        ]).reshape(1, -1)
        
        return float(model.predict(features)[0])
    
    return 0.0

# Import numpy for the server
import numpy as np