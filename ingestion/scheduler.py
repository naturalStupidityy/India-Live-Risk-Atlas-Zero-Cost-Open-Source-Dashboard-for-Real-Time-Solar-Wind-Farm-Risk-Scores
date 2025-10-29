from celery import Celery
from celery.schedules import crontab
import os

# Celery configuration
redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
app = Celery('risk_analytics', broker=redis_url, backend=redis_url)

# Import task modules
from . import weather_tasks, grid_tasks, geo_tasks

# Schedule configuration
app.conf.beat_schedule = {
    # Weather data ingestion every 15 minutes
    'ingest-weather-data': {
        'task': 'ingestion.weather_tasks.ingest_weather_data',
        'schedule': crontab(minute='*/15'),
    },
    
    # Grid data ingestion every 5 minutes
    'ingest-grid-data': {
        'task': 'ingestion.grid_tasks.ingest_grid_data',
        'schedule': crontab(minute='*/5'),
    },
    
    # Geo-hazard data ingestion every 6 hours
    'ingest-geo-data': {
        'task': 'ingestion.geo_tasks.ingest_geo_data',
        'schedule': crontab(minute=0, hour='*/6'),
    },
    
    # Risk score calculation every 15 minutes
    'calculate-risk-scores': {
        'task': 'ingestion.scheduler.calculate_all_risks',
        'schedule': crontab(minute='*/15'),
    },
}

app.conf.timezone = 'Asia/Kolkata'

@app.task
def calculate_all_risks():
    """Calculate all risk scores for renewable energy assets"""
    from models.risk_calculator import RiskCalculator
    
    calculator = RiskCalculator()
    calculator.calculate_all()
    
    return "Risk scores updated successfully"