# India-Focused Live Risk Analytics & Public Web Dashboard for Solar & Wind Assets

## Overview
An end-to-end, free-to-run, open-source risk stack that ingests near-live Indian weather, grid, asset-performance and geo-hazard feeds every 5–15 min to score every operational/planned solar & wind farm in India on weather, performance, geo-political and market risk.

## Architecture
- **Data Ingestion**: Python (FastAPI scheduler + Celery beat)
- **Feature Store**: DuckDB + dbt models
- **Risk Modelling**: Python 3.11, scikit-learn, xarray, pySTEPS, Prophet, PyGeoHydro
- **Live Risk Tracker**: FastAPI service with Redis
- **Public Dashboard**: React + Leaflet + Chart.js
- **Tableau Public**: Google Sheets bridge

## Quick Start
```bash
# Clone and setup
git clone <repository-url>
cd india-risk-analytics
docker-compose up

# Or local development
pip install -r requirements.txt
python -m ingestion.main
python -m models.train_all
python -m api.server
```

## Live Demo
- **Web Dashboard**: [Live URL]
- **Tableau Public**: [Tableau URL]
- **API Endpoint**: `/now` for real-time risk scores

## Model Registry
See `registry/models.json` for complete model catalog with hyperparameters, data sources, and validation metrics.

## Data Sources
- IMD 3-hourly INSAT, 1-km NOAA GSMaP, MOSDAC wind
- POSOCO real-time generation data
- NRSC Land-use, GSI landslide, CWC flood alerts
- Static: REPD, WRI India-repowering, GlobalSolarAtlas

## License
MIT License - All code open source