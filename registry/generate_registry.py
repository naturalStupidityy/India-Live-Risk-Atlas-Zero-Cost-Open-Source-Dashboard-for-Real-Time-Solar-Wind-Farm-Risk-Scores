#!/usr/bin/env python3
"""
Generate Model & Data Registry for the India Renewable Energy Risk Analytics System

This script automatically generates a comprehensive registry of all models, data sources,
hyperparameters, and validation metrics as specified in the project requirements.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import all models to extract their configurations
from models.weather.wind_ramp import MODEL_CONFIG as WIND_RAMP_CONFIG
from models.weather.solar_surprise import MODEL_CONFIG as SOLAR_SURPRISE_CONFIG
from models.performance.mape_prophet import MODEL_CONFIG as MAPE_PROPHET_CONFIG
from models.geo.geo_hazard import MODEL_CONFIG as GEO_HAZARD_CONFIG
from models.market.dsm_penalty import MODEL_CONFIG as DSM_PENALTY_CONFIG

def generate_model_registry():
    """Generate comprehensive model registry"""
    
    models = [
        WIND_RAMP_CONFIG,
        SOLAR_SURPRISE_CONFIG,
        MAPE_PROPHET_CONFIG,
        GEO_HAZARD_CONFIG,
        DSM_PENALTY_CONFIG
    ]
    
    # Add metadata to each model
    for model in models:
        model.update({
            'git_commit': get_git_commit(),
            'last_updated': datetime.now().isoformat(),
            'checksum': generate_checksum(model),
            'license': 'MIT',
            'author': 'India RE Risk Analytics Team',
            'version': '1.0.0'
        })
    
    return {
        'registry_version': '1.0.0',
        'generated_at': datetime.now().isoformat(),
        'total_models': len(models),
        'models': models
    }

def generate_data_registry():
    """Generate data sources registry"""
    
    data_sources = {
        'weather_data': {
            'imd_insat': {
                'name': 'IMD INSAT Satellite Data',
                'provider': 'India Meteorological Department',
                'url': 'https://mausam.imd.gov.in/imd_latest/contents/satellite',
                'update_frequency': '30 minutes',
                'coverage': 'All India',
                'parameters': ['satellite_imagery', 'cloud_cover', 'precipitation'],
                'format': 'JPEG/NetCDF',
                'license': 'Government Open Data',
                'cost': 'Free'
            },
            'mosdac_wind': {
                'name': 'MOSDAC Wind Data',
                'provider': 'ISRO/MOSDAC',
                'url': 'https://www.mosdac.gov.in/',
                'update_frequency': '15 minutes',
                'coverage': 'Indian Ocean Region',
                'parameters': ['wind_speed', 'wind_direction', 'temperature'],
                'format': 'NetCDF/CSV',
                'license': 'Research Use',
                'cost': 'Free'
            },
            'gsmap_precipitation': {
                'name': 'NOAA GSMaP Precipitation',
                'provider': 'NOAA/JAXA',
                'url': 'https://sharaku.eorc.jaxa.jp/GSMaP/',
                'update_frequency': '1 hour',
                'coverage': 'Global (1km resolution)',
                'parameters': ['precipitation_rate', 'precipitation_type'],
                'format': 'NetCDF',
                'license': 'Open Access',
                'cost': 'Free'
            }
        },
        'grid_data': {
            'posoco_realtime': {
                'name': 'POSOCO Real-time Grid Data',
                'provider': 'Power System Operation Corporation',
                'url': 'https://posoco.in/reports/daily-reports/',
                'update_frequency': '5 minutes',
                'coverage': 'All India Grid',
                'parameters': ['frequency', 'demand', 'generation', 'renewable_penetration'],
                'format': 'JSON/CSV',
                'license': 'Government Open Data',
                'cost': 'Free'
            },
            'dsm_penalties': {
                'name': 'Deviation Settlement Mechanism Data',
                'provider': 'POSOCO/State Load Despatch Centres',
                'url': 'https://posoco.in/market-data/',
                'update_frequency': '1 hour',
                'coverage': 'All India',
                'parameters': ['dsm_rates', 'penalty_amounts', 'deviation_volumes'],
                'format': 'JSON',
                'license': 'Market Data',
                'cost': 'Free'
            }
        },
        'geo_hazard_data': {
            'gsi_landslide': {
                'name': 'GSI Landslide Hazard Zonation',
                'provider': 'Geological Survey of India',
                'url': 'https://www.gsi.gov.in/',
                'update_frequency': 'Static (Annual updates)',
                'coverage': 'All India',
                'parameters': ['landslide_zones', 'hazard_levels', 'susceptibility_maps'],
                'format': 'Shapefile/Raster',
                'license': 'Government Open Data',
                'cost': 'Free'
            },
            'cwc_flood': {
                'name': 'CWC Flood Forecasting',
                'provider': 'Central Water Commission',
                'url': 'http://ffs.india-water.gov.in/',
                'update_frequency': '6 hours',
                'coverage': 'Major River Basins',
                'parameters': ['flood_alerts', 'water_levels', 'rainfall_data'],
                'format': 'JSON/CSV',
                'license': 'Government Open Data',
                'cost': 'Free'
            },
            'imd_cyclone': {
                'name': 'IMD Cyclone Tracking',
                'provider': 'India Meteorological Department',
                'url': 'https://mausam.imd.gov.in/',
                'update_frequency': '3 hours (during cyclone season)',
                'coverage': 'Indian Ocean',
                'parameters': ['cyclone_tracks', 'wind_speeds', 'pressure_data'],
                'format': 'JSON/KML',
                'license': 'Government Open Data',
                'cost': 'Free'
            }
        },
        'static_data': {
            'repd_database': {
                'name': 'Renewable Energy Planning Database',
                'provider': 'Ministry of New and Renewable Energy',
                'url': 'https://repd.mnre.gov.in/',
                'update_frequency': 'Monthly',
                'coverage': 'All India Renewable Projects',
                'parameters': ['project_locations', 'capacities', 'status', 'commissioning_dates'],
                'format': 'CSV/Excel',
                'license': 'Government Open Data',
                'cost': 'Free'
            },
            'globalsolaratlas': {
                'name': 'Global Solar Atlas',
                'provider': 'World Bank/ESMAP',
                'url': 'https://globalsolaratlas.info/',
                'update_frequency': 'Static',
                'coverage': 'Global (India focus)',
                'parameters': ['solar_resource', 'pv_power_potential', 'climate_data'],
                'format': 'GeoTIFF/CSV',
                'license': 'Creative Commons BY 4.0',
                'cost': 'Free'
            },
            'globalwindatlas': {
                'name': 'Global Wind Atlas',
                'provider': 'DTU Wind Energy/World Bank',
                'url': 'https://globalwindatlas.info/',
                'update_frequency': 'Static',
                'coverage': 'Global (India focus)',
                'parameters': ['wind_resource', 'wind_power_density', 'turbine_suitability'],
                'format': 'GeoTIFF/CSV',
                'license': 'Creative Commons BY 4.0',
                'cost': 'Free'
            }
        }
    }
    
    return data_sources

def get_git_commit():
    """Get current git commit hash"""
    try:
        import subprocess
        result = subprocess.run(['git', 'rev-parse', 'HEAD'], 
                              capture_output=True, text=True)
        return result.stdout.strip()[:8] if result.returncode == 0 else 'unknown'
    except:
        return 'unknown'

def generate_checksum(data):
    """Generate checksum for model/data verification"""
    import hashlib
    data_str = json.dumps(data, sort_keys=True)
    return hashlib.md5(data_str.encode()).hexdigest()[:8]

def save_registry(registry, filepath):
    """Save registry to JSON file"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(registry, f, indent=2, sort_keys=True)
    print(f"Registry saved to {filepath}")

def generate_markdown_docs(registry, filepath):
    """Generate human-readable markdown documentation"""
    
    content = f"""# Model & Data Registry

*Generated on: {registry['generated_at']}*
*Version: {registry['registry_version']}*

## Overview

This registry documents all models, data sources, and configurations for the India Renewable Energy Risk Analytics System.

## Model Catalog

### Summary
- **Total Models**: {registry['total_models']}
- **Last Updated**: {registry['generated_at']}

### Model Details

"""
    
    for model in registry['models']:
        content += f"""#### {model['name']} ({model['id']})

- **File Path**: `{model['file_path']}`
- **Input Sources**: {', '.join(model['input_sources'])}
- **Output Metric**: {model['output_metric']}
- **Refresh Frequency**: {model['refresh_frequency']}
- **Version**: {model['version']}
- **License**: {model['license']}
- **Git Commit**: {model['git_commit']}
- **Checksum**: {model['checksum']}

**Hyperparameters:**
```json
{json.dumps(model['hyperparameters'], indent=2)}
```

**Validation:**
- **Metric**: {model['validation']['metric']}
- **Threshold**: {model['validation']['threshold']}
"""
        if 'test_locations' in model['validation']:
            content += f"- **Test Locations**: {', '.join(model['validation']['test_locations'])}\n"
        
        content += "\n---\n\n"
    
    content += """
## Data Sources

For detailed data source information, please refer to the `data_registry.json` file.

## Usage

This registry is automatically generated and updated. To regenerate:

```bash
python registry/generate_registry.py
```

## Validation

All models are validated against:
1. Historical data (2010-2023)
2. India-specific ground truth datasets
3. Insurance claims correlation (for geo-hazards)
4. Back-casting for market models

## Contact

For questions about this registry, please contact the India RE Risk Analytics Team.
"""
    
    with open(filepath, 'w') as f:
        f.write(content)
    
    print(f"Markdown documentation saved to {filepath}")

def main():
    """Main function to generate all registries"""
    
    print("Generating Model & Data Registry...")
    
    # Generate model registry
    model_registry = generate_model_registry()
    
    # Generate data registry
    data_registry = generate_data_registry()
    
    # Save registries
    registry_dir = project_root / 'registry'
    
    save_registry(model_registry, registry_dir / 'models.json')
    save_registry(data_registry, registry_dir / 'data_sources.json')
    
    # Generate markdown documentation
    generate_markdown_docs(model_registry, registry_dir / 'README.md')
    
    # Generate combined registry
    combined_registry = {
        'registry_version': '1.0.0',
        'generated_at': model_registry['generated_at'],
        'models': model_registry['models'],
        'data_sources': data_registry,
        'total_models': model_registry['total_models'],
        'total_data_sources': sum(len(category) for category in data_sources.values())
    }
    
    save_registry(combined_registry, registry_dir / 'complete_registry.json')
    
    print(f"\nRegistry generation complete!")
    print(f"- Models catalogued: {model_registry['total_models']}")
    print(f"- Data sources catalogued: {combined_registry['total_data_sources']}")
    print(f"- Files generated in: {registry_dir}")

if __name__ == "__main__":
    main()