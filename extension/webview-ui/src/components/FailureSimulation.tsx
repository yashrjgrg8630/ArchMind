import React from 'react';
import { useSimulation, ServiceNode } from '../hooks/useSimulation';

export const FailureSimulation: React.FC = () => {
    const {
        services,
        selectedService,
        simulationResult,
        cascadeChains,
        loading,
        error,
        selectService,
        runBlastRadius,
        runCascade
    } = useSimulation();

    const handleSimulate = async () => {
        if (!selectedService) return;
        await runBlastRadius();
        await runCascade();
    };

    return (
        <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', overflow: 'auto' }}>
            <div style={{ border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                <h2 style={{ margin: '0 0 10px 0' }}>Failure Simulation</h2>
                <p style={{ margin: '0 0 15px 0' }}>Simulate what happens when a service fails</p>
                
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                    <label>Select service: </label>
                    <select 
                        value={selectedService?.id || ''} 
                        onChange={(e) => {
                            const svc = services.find(s => s.id === e.target.value);
                            if (svc) selectService(svc);
                        }}
                        style={{ padding: '5px', background: 'var(--vscode-dropdown-background)', color: 'var(--vscode-dropdown-foreground)', border: '1px solid var(--vscode-dropdown-border)' }}
                    >
                        <option value="" disabled>-- Select a service --</option>
                        {services.map(s => (
                            <option key={s.id} value={s.id}>{s.name}</option>
                        ))}
                    </select>
                    <button 
                        onClick={handleSimulate} 
                        disabled={!selectedService || loading}
                        style={{ padding: '6px 12px', background: 'var(--vscode-button-background)', color: 'var(--vscode-button-foreground)', border: 'none', cursor: 'pointer' }}
                    >
                        Simulate ▶
                    </button>
                </div>
            </div>

            {loading && <div>Traversing dependency graph...</div>}
            
            {error && (
                <div style={{ color: 'var(--vscode-errorForeground)', border: '1px solid var(--vscode-errorForeground)', padding: '10px' }}>
                    {error.includes('404') ? 'Service not found in knowledge graph — run Analyze Workspace first' : 
                     error.includes('503') ? 'Neo4j unavailable — check Docker status' : error}
                </div>
            )}

            {!selectedService && !simulationResult && !loading && !error && (
                <div style={{ fontStyle: 'italic', color: 'var(--vscode-descriptionForeground)' }}>
                    Select a service above to simulate its failure impact
                </div>
            )}

            {simulationResult && !loading && (
                <div style={{ display: 'flex', gap: '20px' }}>
                    <div style={{ flex: 1, border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                        <h3>Blast Radius</h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                            {simulationResult.affected_services.map((svc, idx) => (
                                <div key={idx} style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                                    <div>● {svc.service_name}</div>
                                    <div style={{ display: 'flex', gap: '10px', alignItems: 'center', fontSize: '12px' }}>
                                        <span style={{ 
                                            background: svc.severity === 'critical' ? '#E03131' : svc.severity === 'high' ? '#E8590C' : '#F59F00',
                                            color: 'white',
                                            padding: '2px 6px',
                                            borderRadius: '3px',
                                            fontWeight: 'bold',
                                            textTransform: 'uppercase'
                                        }}>
                                            {svc.severity}
                                        </span>
                                        <span>hop:{svc.hop_count}</span>
                                        <span style={{ color: 'gray' }}>{svc.confidence_score.toFixed(2)}</span>
                                    </div>
                                </div>
                            ))}
                        </div>
                        <div style={{ marginTop: '20px' }}>
                            <div>Total affected: {simulationResult.total_affected}</div>
                            <div style={{ marginTop: '10px' }}>Recovery order:</div>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', marginTop: '5px' }}>
                                {simulationResult.estimated_recovery_order.map((name, idx) => (
                                    <React.Fragment key={idx}>
                                        <span style={{ background: 'var(--vscode-badge-background)', color: 'var(--vscode-badge-foreground)', padding: '2px 8px', borderRadius: '12px' }}>{name}</span>
                                        {idx < simulationResult.estimated_recovery_order.length - 1 && <span>→</span>}
                                    </React.Fragment>
                                ))}
                            </div>
                        </div>
                    </div>

                    <div style={{ flex: 1, border: '1px solid var(--vscode-panel-border)', padding: '15px', borderRadius: '4px' }}>
                        <h3>Failure Chains</h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
                            {cascadeChains.map((chain, idx) => (
                                <div key={idx}>
                                    {chain.chain.map((node, cidx) => (
                                        <div key={cidx} style={{ marginLeft: `${cidx * 15}px` }}>
                                            {cidx > 0 && '→ '}
                                            {node}
                                        </div>
                                    ))}
                                    <div style={{ color: 'gray', fontSize: '12px', marginTop: '4px' }}>
                                        [{chain.chain_length} hops] {chain.severity === 'critical' ? '⚠ CRITICAL' : ''}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};
