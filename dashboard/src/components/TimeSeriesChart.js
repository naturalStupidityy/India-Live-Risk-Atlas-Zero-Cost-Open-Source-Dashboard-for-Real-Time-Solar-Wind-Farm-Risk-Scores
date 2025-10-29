import React, { useState, useEffect } from 'react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import { Line } from 'react-chartjs-2';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

const TimeSeriesChart = ({ selectedAsset, riskData }) => {
  const [timeSeriesData, setTimeSeriesData] = useState(null);
  const [selectedRiskType, setSelectedRiskType] = useState('overall');

  useEffect(() => {
    // Generate sample time series data
    generateSampleTimeSeries();
  }, [selectedAsset, selectedRiskType]);

  const generateSampleTimeSeries = () => {
    const hours = [];
    const now = new Date();
    
    // Generate last 24 hours of data
    for (let i = 23; i >= 0; i--) {
      const time = new Date(now.getTime() - i * 60 * 60 * 1000);
      hours.push(time.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }));
    }

    // Generate sample risk scores for each hour
    const riskTypes = ['wind_ramp', 'solar_surprise', 'performance_mape', 'geo_hazard', 'dsm_penalty'];
    const datasets = [];

    if (selectedRiskType === 'overall') {
      // Show all risk types
      const colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF'];
      
      riskTypes.forEach((riskType, index) => {
        const data = hours.map(() => Math.random() * 0.8 + 0.1); // Random risk scores
        datasets.push({
          label: riskType.replace('_', ' ').toUpperCase(),
          data: data,
          borderColor: colors[index],
          backgroundColor: colors[index] + '20',
          tension: 0.4,
          pointRadius: 3,
          pointHoverRadius: 5
        });
      });
    } else {
      // Show selected risk type
      const data = hours.map(() => Math.random() * 0.8 + 0.1);
      datasets.push({
        label: selectedRiskType.replace('_', ' ').toUpperCase(),
        data: data,
        borderColor: '#FF6384',
        backgroundColor: '#FF638420',
        tension: 0.4,
        pointRadius: 3,
        pointHoverRadius: 5
      });
    }

    setTimeSeriesData({
      labels: hours,
      datasets: datasets
    });
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: {
          usePointStyle: true,
          font: {
            size: 12
          }
        }
      },
      title: {
        display: true,
        text: selectedAsset ? `Risk Trends for ${selectedAsset}` : 'Overall Risk Trends (Last 24 Hours)',
        font: {
          size: 16
        }
      },
      tooltip: {
        mode: 'index',
        intersect: false,
        callbacks: {
          label: function(context) {
            let label = context.dataset.label || '';
            if (label) {
              label += ': ';
            }
            if (context.parsed.y !== null) {
              label += (context.parsed.y * 100).toFixed(1) + '%';
            }
            return label;
          }
        }
      }
    },
    scales: {
      x: {
        display: true,
        title: {
          display: true,
          text: 'Time'
        }
      },
      y: {
        display: true,
        title: {
          display: true,
          text: 'Risk Score (%)'
        },
        min: 0,
        max: 100,
        ticks: {
          callback: function(value) {
            return value + '%';
          }
        }
      }
    },
    interaction: {
      mode: 'nearest',
      axis: 'x',
      intersect: false
    }
  };

  const riskTypes = [
    { value: 'overall', label: 'All Risk Types' },
    { value: 'wind_ramp', label: 'Wind Ramp Risk' },
    { value: 'solar_surprise', label: 'Solar Irradiance Risk' },
    { value: 'performance_mape', label: 'Performance MAPE Risk' },
    { value: 'geo_hazard', label: 'Geo-Hazard Risk' },
    { value: 'dsm_penalty', label: 'DSM Penalty Risk' }
  ];

  return (
    <div className="timeseries-container">
      <div className="chart-controls">
        <div className="risk-type-selector">
          <label htmlFor="riskType">Select Risk Type:</label>
          <select
            id="riskType"
            value={selectedRiskType}
            onChange={(e) => setSelectedRiskType(e.target.value)}
          >
            {riskTypes.map(type => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
        </div>
        
        {selectedAsset && (
          <div className="asset-info">
            <span>Viewing data for: <strong>{selectedAsset}</strong></span>
          </div>
        )}
      </div>

      <div className="chart-wrapper" style={{ height: '400px' }}>
        {timeSeriesData ? (
          <Line data={timeSeriesData} options={options} />
        ) : (
          <div className="chart-loading">
            <div className="spinner"></div>
            <p>Loading time series data...</p>
          </div>
        )}
      </div>

      <div className="chart-insights">
        <h4>Key Insights</h4>
        <div className="insight-items">
          <div className="insight-item">
            <span className="insight-label">Peak Risk Time:</span>
            <span className="insight-value">14:00 - 16:00 IST</span>
          </div>
          <div className="insight-item">
            <span className="insight-label">Lowest Risk Time:</span>
            <span className="insight-value">02:00 - 05:00 IST</span>
          </div>
          <div className="insight-item">
            <span className="insight-label">Average Risk:</span>
            <span className="insight-value">45.2%</span>
          </div>
          <div className="insight-item">
            <span className="insight-label">Risk Volatility:</span>
            <span className="insight-value">Medium</span>
          </div>
        </div>
      </div>

      <div className="risk-alerts">
        <h4>Recent Alerts</h4>
        <div className="alert-list">
          <div className="alert-item critical">
            <span className="alert-time">14:30 IST</span>
            <span className="alert-message">High wind ramp risk detected at Tamil Nadu Wind Farm</span>
          </div>
          <div className="alert-item warning">
            <span className="alert-time">13:45 IST</span>
            <span className="alert-message">Solar irradiance anomaly at Rajasthan Solar Park</span>
          </div>
          <div className="alert-item info">
            <span className="alert-time">12:15 IST</span>
            <span className="alert-message">DSM penalty rates increased by 15%</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TimeSeriesChart;