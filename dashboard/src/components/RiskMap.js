import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const RiskMap = ({ riskData, assets, selectedAsset, onAssetSelect, getRiskColor, getOverallRisk }) => {
  const mapRef = useRef(null);
  const mapInstance = useRef(null);

  useEffect(() => {
    // Initialize map
    if (!mapInstance.current) {
      mapInstance.current = L.map(mapRef.current).setView([20.5937, 78.9629], 5);
      
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
      }).addTo(mapInstance.current);
    }

    // Clear existing markers
    mapInstance.current.eachLayer((layer) => {
      if (layer instanceof L.Marker) {
        mapInstance.current.removeLayer(layer);
      }
    });

    // Add markers for assets
    const sampleAssets = [
      {
        id: 'GUJ_SOLAR_001',
        name: 'Gujarat Solar Park 1',
        type: 'solar',
        capacity_mw: 100,
        lat: 23.8583,
        lon: 71.1970,
        state: 'Gujarat'
      },
      {
        id: 'RAJ_SOLAR_001',
        name: 'Rajasthan Solar Park',
        type: 'solar',
        capacity_mw: 200,
        lat: 27.0238,
        lon: 74.2179,
        state: 'Rajasthan'
      },
      {
        id: 'TN_WIND_001',
        name: 'Tamil Nadu Wind Farm',
        type: 'wind',
        capacity_mw: 150,
        lat: 10.8505,
        lon: 76.2711,
        state: 'Tamil Nadu'
      },
      {
        id: 'KAR_WIND_001',
        name: 'Karnataka Wind Farm',
        type: 'wind',
        capacity_mw: 120,
        lat: 14.5204,
        lon: 75.7221,
        state: 'Karnataka'
      }
    ];

    sampleAssets.forEach(asset => {
      const assetRisk = riskData[asset.id] || {};
      const overallRisk = getOverallRisk(assetRisk);
      const color = getRiskColor(overallRisk);

      // Create custom icon
      const icon = L.divIcon({
        className: 'custom-marker',
        html: `<div style="
          background-color: ${color};
          width: 20px;
          height: 20px;
          border-radius: 50%;
          border: 2px solid white;
          box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        "></div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12]
      });

      const marker = L.marker([asset.lat, asset.lon], { icon })
        .addTo(mapInstance.current)
        .bindPopup(`
          <div style="min-width: 200px;">
            <h3>${asset.name}</h3>
            <p><strong>Type:</strong> ${asset.type.toUpperCase()}</p>
            <p><strong>Capacity:</strong> ${asset.capacity_mw} MW</p>
            <p><strong>State:</strong> ${asset.state}</p>
            <p><strong>Overall Risk:</strong> ${(overallRisk * 100).toFixed(1)}%</p>
            <div style="margin-top: 10px;">
              <strong>Risk Breakdown:</strong><br>
              ${Object.entries(assetRisk).map(([type, score]) => 
                `<span style="color: ${getRiskColor(score)};">${type}: ${(score * 100).toFixed(1)}%</span><br>`
              ).join('')}
            </div>
          </div>
        `);

      marker.on('click', () => {
        onAssetSelect(asset.id);
      });

      if (selectedAsset === asset.id) {
        marker.openPopup();
      }
    });

  }, [riskData, selectedAsset, onAssetSelect, getRiskColor, getOverallRisk]);

  return (
    <div className="risk-map-container">
      <div 
        ref={mapRef} 
        style={{ 
          height: '500px', 
          width: '100%',
          borderRadius: '8px',
          overflow: 'hidden'
        }} 
      />
      <div className="map-legend">
        <h4>Risk Levels</h4>
        <div className="legend-item">
          <span className="risk-indicator risk-low"></span>
          <span>Low Risk (0-30%)</span>
        </div>
        <div className="legend-item">
          <span className="risk-indicator risk-medium"></span>
          <span>Medium Risk (30-50%)</span>
        </div>
        <div className="legend-item">
          <span className="risk-indicator risk-high"></span>
          <span>High Risk (50-70%)</span>
        </div>
        <div className="legend-item">
          <span className="risk-indicator risk-critical"></span>
          <span>Critical Risk (70%+)</span>
        </div>
      </div>
    </div>
  );
};

export default RiskMap;