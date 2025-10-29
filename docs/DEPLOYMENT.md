# Deployment Guide

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+
- Git
- Google Cloud Console account (for Sheets API)

### Local Development

1. **Clone the repository**
```bash
git clone <repository-url>
cd india-risk-analytics
```

2. **Setup environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the services**
```bash
docker-compose up -d
```

4. **Verify deployment**
```bash
curl http://localhost:8000/health
```

### Production Deployment

1. **Server preparation**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo apt install docker-compose-plugin
```

2. **Application deployment**
```bash
# Clone repository
git clone <repository-url>
cd india-risk-analytics

# Create production environment file
cp .env.example .env.production
# Edit with production values

# Deploy with production compose
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

3. **SSL configuration**
```bash
# Using Let's Encrypt
sudo apt install certbot
sudo certbot certonly --standalone -d your-domain.com

# Update nginx configuration with SSL certificates
```

## Google Sheets Setup for Tableau

### 1. Google Cloud Console Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Google Sheets API:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Sheets API"
   - Click "Enable"

### 2. Create Service Account

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "Service Account"
3. Fill in service account details:
   - Name: `risk-analytics-sheets`
   - Description: `Service account for risk analytics Google Sheets integration`
4. Click "Create and Continue"
5. Grant role: "Editor" (for spreadsheet access)
6. Click "Continue" then "Done"

### 3. Generate Credentials

1. In the service account list, click on your new service account
2. Go to "Keys" tab
3. Click "Add Key" > "Create new key"
4. Choose "JSON" format
5. Click "Create" and save the downloaded file as `credentials.json`

### 4. Create Google Sheet

1. Go to [Google Sheets](https://sheets.google.com/)
2. Create a new spreadsheet
3. Name it "India RE Risk Analytics"
4. Copy the spreadsheet ID from the URL:
   - URL format: `https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`
   - Copy the `SPREADSHEET_ID` part

### 5. Share Sheet with Service Account

1. In your Google Sheet, click "Share"
2. Add the service account email (from credentials.json)
3. Grant "Editor" access
4. Click "Send"

### 6. Configure Environment

Add to your `.env` file:
```bash
GOOGLE_SHEETS_SPREADSHEET_ID=your-spreadsheet-id-here
GOOGLE_SHEETS_CREDENTIALS=credentials.json
UPDATE_INTERVAL_MINUTES=15
RUN_CONTINUOUS_UPDATES=true
```

## Tableau Public Configuration

### 1. Connect to Google Sheets

1. Go to [Tableau Public](https://public.tableau.com/)
2. Create a new workbook
3. Click "Connect" > "To a Server" > "Google Sheets"
4. Sign in with your Google account
5. Select your "India RE Risk Analytics" sheet

### 2. Data Preparation

1. **Create data source filters**:
   - Filter out empty rows
   - Set data types for each column
   - Create calculated fields for risk levels

2. **Sample calculated fields**:
```tableau
// Risk Level Color
IF [Overall_Risk] >= 0.7 THEN "Critical"
ELSEIF [Overall_Risk] >= 0.5 THEN "High"
ELSEIF [Overall_Risk] >= 0.3 THEN "Medium"
ELSE "Low"
END

// Alert Status Calculation
IF [Overall_Risk] >= 0.8 THEN "CRITICAL_ALERT"
ELSEIF [Overall_Risk] >= 0.6 THEN "HIGH_ALERT"
ELSEIF [Overall_Risk] >= 0.4 THEN "MEDIUM_ALERT"
ELSE "NORMAL"
END
```

### 3. Create Dashboard

1. **Maps**:
   - Use Latitude and Longitude
   - Color by Overall Risk
   - Size by Capacity (MW)
   - Add tooltips with risk breakdown

2. **Time Series**:
   - Use Timestamp on X-axis
   - Show risk trends over time
   - Add filters for asset type and state

3. **Summary Cards**:
   - Total assets
   - High-risk assets count
   - Average risk level
   - Recent alerts

### 4. Publish to Tableau Public

1. Click "File" > "Save to Tableau Public"
2. Sign in with your Tableau Public account
3. Add description and tags
4. Click "Save"
5. Share the public URL

## Monitoring and Maintenance

### Health Checks

1. **API Health**
```bash
# Check API status
curl http://your-domain.com/health

# Check risk data
curl http://your-domain.com/now
```

2. **Service Status**
```bash
# Check Docker containers
docker-compose ps

# Check logs
docker-compose logs -f api
docker-compose logs -f worker
```

3. **Google Sheets Status**
```bash
# Check Sheets bridge logs
docker-compose logs -f sheets-bridge
```

### Performance Monitoring

1. **API Response Times**
```bash
# Monitor API performance
curl -w "@curl-format.txt" -o /dev/null -s http://your-domain.com/now
```

2. **System Resources**
```bash
# Monitor system resources
htop
docker stats
```

### Backup and Recovery

1. **Data Backup**
```bash
# Backup DuckDB database
docker exec india-risk-analytics-api-1 cp /app/data/risk_analytics.duckdb /backup/

# Backup Google Sheets data
# Export from Google Sheets interface or use API
```

2. **Configuration Backup**
```bash
# Backup environment files
cp .env.production .env.production.backup.$(date +%Y%m%d)

# Backup Docker volumes
docker run --rm -v india-risk-analytics_data:/source:ro -v $(pwd)/backup:/backup alpine tar czf /backup/data-volume.tar.gz /source
```

## Troubleshooting

### Common Issues

1. **API not responding**
   ```bash
   # Check if containers are running
   docker-compose ps
   
   # Restart services
   docker-compose restart api
   
   # Check logs
   docker-compose logs api
   ```

2. **Google Sheets authentication error**
   ```bash
   # Regenerate credentials
   rm token.json
   python integrations/google_sheets_bridge.py
   ```

3. **Risk data not updating**
   ```bash
   # Check worker status
   docker-compose logs worker
   
   # Restart worker
   docker-compose restart worker
   ```

4. **Tableau connection issues**
   - Verify Google Sheets sharing permissions
   - Check data format in sheets
   - Refresh data source in Tableau

### Log Analysis

1. **API Logs**
```bash
# View API logs with timestamps
docker-compose logs -t api | grep ERROR

# Search for specific errors
docker-compose logs api | grep -i "risk\|error\|exception"
```

2. **Worker Logs**
```bash
# View worker logs
docker-compose logs -t worker | grep -i "error\|failed\|exception"
```

## Security Considerations

### API Security
- Use HTTPS in production
- Implement rate limiting
- Validate all inputs
- Use environment variables for secrets

### Google Sheets Security
- Use service accounts with minimal permissions
- Regular credential rotation
- Monitor API usage
- Restrict sheet sharing

### Data Security
- No sensitive data in logs
- Encrypt data at rest
- Regular security updates
- Access control for production

## Scaling Considerations

### Horizontal Scaling
```yaml
# docker-compose.scale.yml
version: '3.8'
services:
  api:
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
```

### Load Balancing
```nginx
# nginx.conf
upstream api {
    server api1:8000;
    server api2:8000;
    server api3:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://api;
    }
}
```

### Database Scaling
- Use PostgreSQL for production
- Implement read replicas
- Use connection pooling
- Regular database maintenance

## Cost Optimization

### Resource Optimization
```dockerfile
# Use smaller base images
FROM python:3.11-slim

# Multi-stage builds
FROM builder as development
FROM runtime as production
```

### Monitoring Costs
- Track API usage
- Monitor Google Sheets API quotas
- Optimize data refresh frequency
- Use caching effectively

## Support and Maintenance

### Regular Tasks
- Daily: Check system health
- Weekly: Review performance metrics
- Monthly: Update dependencies
- Quarterly: Model retraining

### Emergency Procedures
1. **Service Down**
   - Check container status
   - Review recent logs
   - Restart services
   - Notify stakeholders

2. **Data Issues**
   - Verify data sources
   - Check ingestion pipeline
   - Validate model outputs
   - Update documentation

### Contact Information
- Technical Support: [support email]
- Emergency Hotline: [emergency number]
- Documentation: [docs URL]
- Status Page: [status URL]