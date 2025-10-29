# India Renewable Energy Risk Analytics - Architecture Documentation

## System Overview

The India Renewable Energy Risk Analytics system is a comprehensive, open-source platform designed to provide real-time risk assessment for renewable energy assets across India. The system integrates multiple data sources, applies advanced machine learning models, and delivers insights through both a web dashboard and Tableau Public visualization.

## Architecture Components

### 1. Data Ingestion Layer

#### Weather Data Ingestion
- **IMD INSAT Satellite Data**: 30-minute updates for cloud cover and precipitation
- **MOSDAC Wind Data**: 15-minute updates for wind speed and direction
- **NOAA GSMaP**: 1-hour precipitation data with 1km resolution

#### Grid Data Ingestion
- **POSOCO Real-time Data**: 5-minute updates for grid frequency, demand, and generation
- **DSM Penalty Data**: Hourly deviation settlement mechanism rates

#### Geo-hazard Data Ingestion
- **GSI Landslide Data**: Static hazard zones with annual updates
- **CWC Flood Alerts**: 6-hour updates for major river basins
- **IMD Cyclone Tracking**: 3-hour updates during cyclone season

### 2. Feature Store

Built on DuckDB with dbt models for:
- Time-series aggregation and normalization
- Spatial interpolation to asset locations
- Feature engineering for risk models
- Data quality validation

### 3. Risk Modeling Layer

#### Model Architecture
Each model follows a standardized interface:
- `fit()`: Training method with hyperparameter optimization
- `predict()`: Real-time risk scoring
- `save_model()`: Model persistence
- `load_model()`: Model loading for inference

#### Model Types
1. **Weather Risk Models**
   - Wind Ramp Risk (W1): Monte Carlo simulation for 0-6 hour wind changes
   - Solar Irradiance Surprise (S1): GHI anomaly prediction vs forecasts

2. **Performance Risk Models**
   - Production MAPE Tracker (P1): Prophet-based 7-day forecast vs actual comparison

3. **Geo-hazard Risk Models**
   - Multi-hazard Distance (G1): Weighted distance scores for landslide, flood, cyclone risks

4. **Market Risk Models**
   - DSM Penalty Predictor (M1): Expected INR/MWh penalties based on grid conditions

### 4. Live Risk Tracker API

FastAPI-based service providing:
- `/now`: Current risk scores for all assets
- `/risk/{asset_id}`: Risk scores for specific asset
- `/stream`: Server-Sent Events for real-time updates
- `/health`: Service health check

#### Real-time Updates
- Updates every 15 minutes
- Redis caching for performance
- SSE streaming for dashboard updates

### 5. Public Web Dashboard

React-based dashboard with:
- **Leaflet Maps**: Interactive risk visualization
- **Chart.js**: Time-series and distribution charts
- **Real-time Updates**: SSE integration
- **Responsive Design**: Mobile-friendly interface

### 6. Tableau Public Integration

Google Sheets bridge providing:
- Real-time data synchronization
- Automated formatting and validation
- Public URL for Tableau connection
- Conditional formatting for risk levels

### 7. Model & Data Registry

Automated registry generation including:
- Model hyperparameters and configurations
- Data source metadata and update frequencies
- Validation metrics and thresholds
- Git commit hashes and checksums

## Data Flow

```
Data Sources → Ingestion Pipeline → Feature Store → Risk Models → API → Dashboard/Tableau
     ↓              ↓              ↓           ↓         ↓         ↓
   Validation   Processing    Aggregation  Scoring  Caching  Visualization
```

## Technology Stack

### Backend
- **FastAPI**: High-performance API framework
- **Celery**: Distributed task queue
- **Redis**: Caching and message broker
- **DuckDB**: In-memory analytical database
- **Pandas**: Data manipulation
- **Scikit-learn**: Machine learning models

### Frontend
- **React**: UI framework
- **Leaflet**: Interactive maps
- **Chart.js**: Data visualization
- **Tailwind CSS**: Utility-first CSS

### Infrastructure
- **Docker**: Containerization
- **Docker Compose**: Multi-container orchestration
- **GitHub Actions**: CI/CD pipeline

## Deployment Architecture

### Local Development
```bash
docker-compose up
```

### Production
- **API Service**: Uvicorn with Gunicorn
- **Background Workers**: Celery workers
- **Database**: DuckDB with persistence
- **Cache**: Redis cluster

## Security Considerations

### Data Security
- All data sources are publicly available
- No sensitive infrastructure data
- HTTPS for all API endpoints

### Model Security
- Open-source models with transparent algorithms
- No proprietary data dependencies
- Reproducible builds with locked dependencies

## Performance Optimization

### Caching Strategy
- Redis for API response caching
- In-memory caching for model predictions
- CDN for static assets

### Scalability
- Horizontal scaling with Docker Compose
- Load balancing for API services
- Background task distribution with Celery

## Monitoring & Observability

### Logging
- Structured logging with JSON format
- Centralized log aggregation
- Error tracking and alerting

### Metrics
- API response times
- Model prediction accuracy
- Data freshness indicators
- System resource utilization

## Cost Optimization

### Free Tier Services
- Google Sheets for Tableau bridge
- GitHub Actions for CI/CD
- Open-source libraries and tools
- Public data sources

### Resource Management
- Efficient memory usage with DuckDB
- Optimized model inference
- Minimal cloud infrastructure

## Validation Framework

### Model Validation
- Historical back-testing (2010-2023)
- India-specific ground truth datasets
- Insurance claims correlation for geo-hazards
- Cross-validation for weather models

### Data Quality
- Automated validation pipelines
- Missing data handling
- Outlier detection and correction
- Temporal consistency checks

## Future Enhancements

### Planned Features
- Additional risk models (cyber security, regulatory)
- Mobile application
- Advanced analytics and insights
- Integration with energy trading platforms

### Scalability Improvements
- Kubernetes deployment
- Multi-region support
- Advanced caching strategies
- Real-time model updates

## Maintenance

### Regular Tasks
- Model retraining and validation
- Data source monitoring
- Performance optimization
- Security updates

### Monitoring
- Daily data freshness checks
- Weekly model performance reviews
- Monthly infrastructure audits
- Quarterly validation studies

## Support & Documentation

### Documentation
- API documentation with OpenAPI
- Model documentation with Sphinx
- User guides and tutorials
- Architecture decision records

### Community
- GitHub repository with issues
- Community discussions
- Contribution guidelines
- Regular updates and releases