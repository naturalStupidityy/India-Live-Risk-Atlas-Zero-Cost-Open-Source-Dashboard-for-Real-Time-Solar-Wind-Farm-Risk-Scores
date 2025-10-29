import React from 'react';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';

ChartJS.register(ArcElement, Tooltip, Legend);

const RiskChart = ({ riskData, getRiskColor, getOverallRisk }) => {
  const calculateRiskDistribution = () => {
    const riskLevels = {
      low: 0,
      medium: 0,
      high: 0,
      critical: 0
    };

    Object.values(riskData).forEach(assetRisks => {
      const overallRisk = getOverallRisk(assetRisks);
      
      if (overallRisk >= 0.7) riskLevels.critical++;
      else if (overallRisk >= 0.5) riskLevels.high++;
      else if (overallRisk >= 0.3) riskLevels.medium++;
      else riskLevels.low++;
    });

    return riskLevels;
  };

  const riskDistribution = calculateRiskDistribution();

  const data = {
    labels: ['Low Risk', 'Medium Risk', 'High Risk', 'Critical Risk'],
    datasets: [
      {
        data: [
          riskDistribution.low,
          riskDistribution.medium,
          riskDistribution.high,
          riskDistribution.critical
        ],
        backgroundColor: [
          '#4caf50',
          '#ffc107',
          '#f57c00',
          '#d32f2f'
        ],
        borderWidth: 2,
        borderColor: '#fff'
      }
    ]
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
        labels: {
          padding: 20,
          usePointStyle: true,
          font: {
            size: 12
          }
        }
      },
      tooltip: {
        callbacks: {
          label: function(context) {
            const label = context.label || '';
            const value = context.parsed;
            const total = context.dataset.data.reduce((a, b) => a + b, 0);
            const percentage = ((value / total) * 100).toFixed(1);
            return `${label}: ${value} assets (${percentage}%)`;
          }
        }
      }
    }
  };

  const totalAssets = Object.keys(riskData).length;
  const highRiskAssets = riskDistribution.high + riskDistribution.critical;

  return (
    <div className="risk-chart-container">
      <div className="chart-wrapper" style={{ height: '300px', marginBottom: '20px' }}>
        <Doughnut data={data} options={options} />
      </div>
      
      <div className="risk-summary-stats">
        <div className="stat-item">
          <h4>Total Assets</h4>
          <p className="stat-value">{totalAssets}</p>
        </div>
        
        <div className="stat-item">
          <h4>High Risk Assets</h4>
          <p className="stat-value" style={{ color: '#d32f2f' }}>
            {highRiskAssets}
          </p>
        </div>
        
        <div className="stat-item">
          <h4>Risk Percentage</h4>
          <p className="stat-value" style={{ color: '#d32f2f' }}>
            {totalAssets > 0 ? ((highRiskAssets / totalAssets) * 100).toFixed(1) : 0}%
          </p>
        </div>
      </div>

      <div className="risk-breakdown">
        <h4>Risk Breakdown by Type</h4>
        {Object.entries(riskDistribution).map(([level, count]) => (
          <div key={level} className="risk-level-item">
            <span className={`risk-indicator risk-${level}`}></span>
            <span className="risk-label">
              {level.charAt(0).toUpperCase() + level.slice(1)} Risk
            </span>
            <span className="risk-count">{count} assets</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RiskChart;