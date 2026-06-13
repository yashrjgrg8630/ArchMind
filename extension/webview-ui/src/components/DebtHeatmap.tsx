import React from 'react';
import { useForecasting, ServiceDebtScore } from '../hooks/useForecasting';

export const DebtHeatmap: React.FC = () => {
    const {
        heatmapData,
        forecastData,
        loading,
        error,
        refreshHeatmap,
        selectedService,
        selectService
    } = useForecasting();

    if (loading) return <div style={{ padding: '20px' }}>Analyzing git history and structural metrics...</div>;
    
    if (error) return (
        <div style={{ padding: '20px', color: 'var(--vscode-errorForeground)' }}>
            Error loading heatmap: {error}
        </div>
    );

    if (!heatmapData) return (
        <div style={{ padding: '20px' }}>
            Run Analyze Workspace to compute debt scores
        </div>
    );

    const getScoreColor = (score: number) => {
        if (score >= 0.7) return '#E03131';
        if (score >= 0.4) return '#F59F00';
        return '#51CF66';
    };

    const getTrendIcon = (trend: string) => {
        if (trend === 'increasing') return <span style={{ color: '#E03131' }}>↑</span>;
        if (trend === 'decreasing') return <span style={{ color: '#51CF66' }}>↓</span>;
        return <span style={{ color: 'gray' }}>→</span>;
    };

    const selectedServiceData = heatmapData.services.find(s => s.service_name === selectedService);
    const selectedForecast = forecastData.find(f => f.service_name === selectedService);

    return (
        <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', overflow: 'auto' }}>
            <div style={{ border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <h2 style={{ margin: '0' }}>Technical Debt Heatmap</h2>
                    <button onClick={refreshHeatmap} style={{ padding: '4px 8px', background: 'var(--vscode-button-background)', color: 'var(--vscode-button-foreground)', border: 'none', cursor: 'pointer' }}>Refresh</button>
                </div>
                <div style={{ display: 'flex', gap: '15px', marginTop: '10px', fontSize: '14px' }}>
                    <span>● {heatmapData.summary.critical_count} Critical</span>
                    <span>● {heatmapData.summary.warning_count} Warning</span>
                    <span>● {heatmapData.summary.healthy_count} Healthy</span>
                </div>
                {!heatmapData.summary.git_available && (
                    <div style={{ marginTop: '10px', color: 'var(--vscode-editorWarning-foreground)', fontSize: '12px' }}>
                        ⚠ Git not available — debt scores based on structural metrics only
                    </div>
                )}
            </div>

            <div style={{ display: 'flex', gap: '20px', flex: 1, minHeight: '300px' }}>
                <div style={{ flex: 1, border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px', overflowY: 'auto' }}>
                    <h3>Service Grid</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {[...heatmapData.services].sort((a, b) => b.debt_score - a.debt_score).map(svc => (
                            <div 
                                key={svc.service_id} 
                                onClick={() => selectService(svc.service_name)}
                                style={{ 
                                    display: 'flex', 
                                    justifyContent: 'space-between', 
                                    alignItems: 'center',
                                    padding: '5px',
                                    cursor: 'pointer',
                                    background: selectedService === svc.service_name ? 'var(--vscode-list-activeSelectionBackground)' : 'transparent',
                                    color: selectedService === svc.service_name ? 'var(--vscode-list-activeSelectionForeground)' : 'inherit',
                                    borderRadius: '3px'
                                }}
                            >
                                <span style={{ width: '120px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{svc.service_name}</span>
                                <div style={{ flex: 1, margin: '0 10px', height: '15px', background: 'var(--vscode-editorWidget-background)' }}>
                                    <div style={{ 
                                        width: `${svc.debt_score * 100}%`, 
                                        maxWidth: '200px',
                                        height: '100%', 
                                        background: getScoreColor(svc.debt_score) 
                                    }} />
                                </div>
                                <span style={{ width: '40px', textAlign: 'right' }}>{svc.debt_score.toFixed(2)}</span>
                            </div>
                        ))}
                    </div>
                </div>

                <div style={{ flex: 1, border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                    <h3>Forecast Panel</h3>
                    {selectedForecast ? (
                        <div>
                            <div style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '15px' }}>{selectedForecast.service_name}</div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                <div>Now: {selectedForecast.current_score.toFixed(2)}</div>
                                <div>30d: {selectedForecast.predictions[30]?.toFixed(2) || '0.00'} {getTrendIcon(selectedForecast.trend)}</div>
                                <div>60d: {selectedForecast.predictions[60]?.toFixed(2) || '0.00'} {getTrendIcon(selectedForecast.trend)}</div>
                                <div>90d: {selectedForecast.predictions[90]?.toFixed(2) || '0.00'} {getTrendIcon(selectedForecast.trend)}</div>
                            </div>
                            <div style={{ marginTop: '20px', display: 'flex', flexDirection: 'column', gap: '5px' }}>
                                <div>Trend: <span style={{ textTransform: 'uppercase', fontWeight: 'bold' }}>{selectedForecast.trend}</span></div>
                                <div>Confidence: {selectedForecast.confidence_score.toFixed(2)}</div>
                                {selectedForecast.trend === 'increasing' && selectedForecast.predictions[90] > 0.7 && (
                                    <div style={{ color: '#F59F00', marginTop: '10px' }}>⚠ Refactor soon</div>
                                )}
                            </div>
                        </div>
                    ) : (
                        <div style={{ color: 'var(--vscode-descriptionForeground)' }}>Select a service to view forecast</div>
                    )}
                </div>
            </div>

            {selectedServiceData && (
                <div style={{ border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                    <h3>Debt Components ({selectedServiceData.service_name})</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: '100px 1fr 50px', gap: '10px', alignItems: 'center' }}>
                        <div>Coupling:</div>
                        <div style={{ height: '15px', background: 'var(--vscode-editorWidget-background)' }}>
                            <div style={{ width: `${selectedServiceData.components.coupling_score * 100}%`, height: '100%', background: 'var(--vscode-progressBar-background)' }} />
                        </div>
                        <div>{selectedServiceData.components.coupling_score.toFixed(2)}</div>

                        <div>Churn:</div>
                        <div style={{ height: '15px', background: 'var(--vscode-editorWidget-background)' }}>
                            <div style={{ width: `${selectedServiceData.components.churn_rate * 100}%`, height: '100%', background: 'var(--vscode-progressBar-background)' }} />
                        </div>
                        <div>{selectedServiceData.components.churn_rate.toFixed(2)}</div>

                        <div>Size Drift:</div>
                        <div style={{ height: '15px', background: 'var(--vscode-editorWidget-background)' }}>
                            <div style={{ width: `${selectedServiceData.components.size_drift * 100}%`, height: '100%', background: 'var(--vscode-progressBar-background)' }} />
                        </div>
                        <div>{selectedServiceData.components.size_drift.toFixed(2)}</div>

                        <div>Defects:</div>
                        <div style={{ height: '15px', background: 'var(--vscode-editorWidget-background)' }}>
                            <div style={{ width: `${selectedServiceData.components.defect_density * 100}%`, height: '100%', background: 'var(--vscode-progressBar-background)' }} />
                        </div>
                        <div>{selectedServiceData.components.defect_density.toFixed(2)}</div>
                    </div>
                </div>
            )}
        </div>
    );
};
