import React, { useState, useEffect } from 'react';
import './App.css';
import RiskMap from './components/RiskMap';
import RiskChart from './components/RiskChart';
import RiskSummary from './components/RiskSummary';
import TimeSeriesChart from './components/TimeSeriesChart';
import axios from 'axios';

function App() {
  const [riskData, setRiskData] = useState(null);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchRiskData();
    
    // Set up SSE for real-time updates
    const eventSource = new EventSource('http://localhost:8000/stream');
    
    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (!data.error) {
          setRiskData(data);
        }
      } catch (e) {
        console.error('Error parsing SSE data:', e);
      }
    };

    eventSource.onerror = (error) => {
      console.error('SSE error:', error);
    };

    return () => {
      eventSource.close();
    };
  }, []);

  const fetchRiskData = async () => {
    try {
      setLoading(true);
      const response = await axios.get('http://localhost:8000/risks');
      setRiskData(response.data);
      setLoading(false);
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  const getRiskColor = (riskScore) => {
    if (riskScore >= 0.7) return '#d32f2f'; // Red
    if (riskScore >= 0.5) return '#f57c00'; // Orange
    if (riskScore >= 0.3) return '#ffc107'; // Yellow
    return '#4caf50'; // Green
  };

  const getOverallRisk = (assetRisks) => {
    if (!assetRisks) return 0;
    return Math.max(
      assetRisks.wind_ramp || 0,
      assetRisks.solar_surprise || 0,
      assetRisks.performance_mape || 0,
      assetRisks.geo_hazard || 0,
      assetRisks.dsm_penalty || 0
    );
  };

  if (loading) {
    return (
      <div className="App">
        <div className="loading">
          <h1>India Renewable Energy Risk Analytics</h1>
          <div className="spinner"></div>
          <p>Loading risk data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="App">
        <div className="error">
          <h1>Error</h1>
          <p>{error}</p>
          <button onClick={fetchRiskData}>Retry</button>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <header className="App-header">
        <h1>India Renewable Energy Risk Analytics</h1>
        <p>Live Risk Tracking for Solar & Wind Assets</p>
        <div className="timestamp">
          Last updated: {riskData?.timestamp ? new Date(riskData.timestamp).toLocaleString() : 'Loading...'}
        </div>
      </header>

      <main className="App-main">
        <div className="dashboard-grid">
          <div className="map-section">
            <h2>Risk Map</h2>
            <RiskMap
              riskData={riskData?.risk_scores || {}}
              assets={riskData?.assets || []}
              selectedAsset={selectedAsset}
              onAssetSelect={setSelectedAsset}
              getRiskColor={getRiskColor}
              getOverallRisk={getOverallRisk}
            />
          </div>

          <div className="summary-section">
            <h2>Risk Summary</h2>
            <RiskSummary
              riskData={riskData}
              getRiskColor={getRiskColor}
            />
          </div>

          <div className="chart-section">
            <h2>Risk Distribution</h2>
            <RiskChart
              riskData={riskData?.risk_scores || {}}
              getRiskColor={getRiskColor}
              getOverallRisk={getOverallRisk}
            />
          </div>

          <div className="timeseries-section">
            <h2>Time Series</h2>
            <TimeSeriesChart
              selectedAsset={selectedAsset}
              riskData={riskData}
            />
          </div>
        </div>

        {selectedAsset && (
          <div className="asset-details">
            <h3>Asset Details: {selectedAsset}</h3>
            <button onClick={() => setSelectedAsset(null)}>Close</button>
          </div>
        )}
      </main>

      <footer className="App-footer">
        <p>Data sources: IMD, POSOCO, GSI, CWC | Refresh: Every 15 minutes</p>
      </footer>
    </div>
  );
}

export default App;