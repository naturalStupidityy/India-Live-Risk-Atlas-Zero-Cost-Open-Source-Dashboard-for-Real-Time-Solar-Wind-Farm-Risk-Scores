import React from 'react';

const RiskSummary = ({ riskData, getRiskColor }) => {
  if (!riskData || !riskData.risk_scores) {
    return <div>No risk data available</div>;
  }

  const { risk_scores, summary } = riskData;

  const getRiskLevel = (score) => {
    if (score >= 0.7) return { level: 'Critical', color: '#d32f2f' };
    if (score >= 0.5) return { level: 'High', color: '#f57c00' };
    if (score >= 0.3) return { level: 'Medium', color: '#ffc107' };
    return { level: 'Low', color: '#4caf50' };
  };

  const getHighestRiskAssets = (count = 3) => {
    const assetsWithRisks = Object.entries(risk_scores).map(([assetId, risks]) => ({
      assetId,
      risks,
      maxRisk: Math.max(...Object.values(risks))
    }));

    return assetsWithRisks
      .sort((a, b) => b.maxRisk - a.maxRisk)
      .slice(0, count);
  };

  const getRiskTypeSummary = () => {
    const riskTypes = ['wind_ramp', 'solar_surprise', 'performance_mape', 'geo_hazard', 'dsm_penalty'];
    const summary = {};

    riskTypes.forEach(type => {
      const risks = Object.values(risk_scores)
        .map(assetRisks => assetRisks[type] || 0)
        .filter(risk => risk > 0);

      if (risks.length > 0) {
        summary[type] = {
          max: Math.max(...risks),
          avg: risks.reduce((a, b) => a + b, 0) / risks.length,
          count: risks.length
        };
      }
    });

    return summary;
  };

  const highestRiskAssets = getHighestRiskAssets();
  const riskTypeSummary = getRiskTypeSummary();

  const riskTypeNames = {
    'wind_ramp': 'Wind Ramp',
    'solar_surprise': 'Solar Irradiance',
    'performance_mape': 'Performance MAPE',
    'geo_hazard': 'Geo-Hazard',
    'dsm_penalty': 'DSM Penalty'
  };

  return (
    <div className="risk-summary-container">
      <div className="summary-header">
        <h3>Current Risk Status</h3>
        <div className="last-updated">
          Updated: {new Date().toLocaleTimeString()}
        </div>
      </div>

      <div className="overall-stats">
        <div className="stat-card">
          <div className="stat-number">{Object.keys(risk_scores).length}</div>
          <div className="stat-label">Total Assets</div>
        </div>
        
        <div className="stat-card">
          <div className="stat-number" style={{ color: '#d32f2f' }}>
            {summary?.high_risk_assets || 0}
          </div>
          <div className="stat-label">High Risk</div>
        </div>
        
        <div className="stat-card">
          <div className="stat-number">
            {summary?.max_risks ? 
              (Math.max(...Object.values(summary.max_risks)) * 100).toFixed(0) : 0}%
          </div>
          <div className="stat-label">Max Risk Level</div>
        </div>
      </div>

      <div className="highest-risk-assets">
        <h4>Highest Risk Assets</h4>
        {highestRiskAssets.map((asset, index) => {
          const riskLevel = getRiskLevel(asset.maxRisk);
          return (
            <div key={asset.assetId} className="risk-asset-item">
              <div className="asset-info">
                <div className="asset-name">{asset.assetId}</div>
                <div className="asset-risk-bar">
                  <div 
                    className="risk-fill"
                    style={{
                      width: `${asset.maxRisk * 100}%`,
                      backgroundColor: riskLevel.color
                    }}
                  ></div>
                </div>
              </div>
              <div className="risk-level">
                <span style={{ color: riskLevel.color }}>
                  {riskLevel.level}
                </span>
                <span className="risk-percentage">
                  {(asset.maxRisk * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          );
        })}
      </div>

      <div className="risk-type-breakdown">
        <h4>Risk Type Analysis</h4>
        {Object.entries(riskTypeSummary).map(([riskType, stats]) => {
          const riskLevel = getRiskLevel(stats.max);
          return (
            <div key={riskType} className="risk-type-item">
              <div className="risk-type-header">
                <span className="risk-type-name">
                  {riskTypeNames[riskType] || riskType}
                </span>
                <span className="risk-count">
                  {stats.count} assets
                </span>
              </div>
              <div className="risk-stats">
                <div className="risk-bar-container">
                  <div className="risk-bar">
                    <div 
                      className="risk-fill"
                      style={{
                        width: `${stats.max * 100}%`,
                        backgroundColor: riskLevel.color
                      }}
                    ></div>
                  </div>
                  <span className="risk-value">
                    Max: {(stats.max * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="risk-avg">
                  Avg: {(stats.avg * 100).toFixed(1)}%
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {summary?.max_risks && (
        <div className="max-risks-summary">
          <h4>Maximum Risk by Type</h4>
          {Object.entries(summary.max_risks).map(([riskType, maxRisk]) => {
            const riskLevel = getRiskLevel(maxRisk);
            return (
              <div key={riskType} className="max-risk-item">
                <span className="risk-type-name">
                  {riskTypeNames[riskType] || riskType}
                </span>
                <span 
                  className="risk-value"
                  style={{ color: riskLevel.color }}
                >
                  {(maxRisk * 100).toFixed(1)}%
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default RiskSummary;