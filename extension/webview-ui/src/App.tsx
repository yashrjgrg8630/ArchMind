/**
 * App — Root React component for the ArchMind dashboard webview.
 *
 * Tab-based layout:
 * - Tab 1: Architecture Graph (active)
 * - Tab 2: Dependency Explorer (active)
 * - Tab 3: Debt Heatmap (Phase 3 placeholder)
 * - Tab 4: Failure Simulation (Phase 3 placeholder)
 * - Tab 5: AI Architect (Phase 2 placeholder)
 */
import React, { useState } from 'react';
import { useGraph } from './hooks/useGraph';
import { ArchitectureGraph } from './components/ArchitectureGraph';
import { DependencyExplorer } from './components/DependencyExplorer';
import { ChatPanel } from './components/ChatPanel';
import { DebtHeatmap } from './components/DebtHeatmap';
import { FailureSimulation } from './components/FailureSimulation';
import { LoginScreen } from './components/LoginScreen';

type TabId = 'graph' | 'dependencies' | 'heatmap' | 'simulation';

interface Tab {
  id: TabId;
  label: string;
  active: boolean;
  phase?: string;
}

const TABS: Tab[] = [
  { id: 'graph', label: 'Architecture Graph', active: true },
  { id: 'dependencies', label: 'Dependency Explorer', active: true },
  { id: 'heatmap', label: 'Debt Heatmap', active: true, phase: 'Phase 3' },
  { id: 'simulation', label: 'Failure Simulation', active: true, phase: 'Phase 3' },
];

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabId>('graph');
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(!!localStorage.getItem('archmind_token'));
  const { nodes, edges, loading, error, refreshGraph, selectNode, selectedNode } = useGraph();

  React.useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      const message = event.data;
      if (message.type === 'loginSuccess') {
        localStorage.setItem('archmind_token', message.payload.token);
        setIsAuthenticated(true);
      }
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, []);

  if (!isAuthenticated) {
    return <LoginScreen onLogin={() => setIsAuthenticated(true)} />;
  }

  const renderTab = () => {
    switch (activeTab) {
      case 'graph':
        return (
          <ArchitectureGraph
            nodes={nodes}
            edges={edges}
            selectedNode={selectedNode}
            onSelectNode={selectNode}
          />
        );

      case 'dependencies':
        return (
          <DependencyExplorer
            nodes={nodes}
            edges={edges}
            onSelectNode={selectNode}
          />
        );

      case 'heatmap':
        return (
          <DebtHeatmap />
        );

      case 'simulation':
        return (
          <FailureSimulation />
        );

      default:
        return null;
    }
  };

  if (loading) {
    return (
      <div className="dashboard">
        <div className="state-container">
          <div className="loading-spinner" />
          <h3>Loading graph data...</h3>
          <p>Fetching architecture data from Neo4j</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard">
        <div className="state-container">
          <div className="state-icon">⚠</div>
          <h3>Failed to load graph</h3>
          <p>{error}</p>
          <button onClick={refreshGraph}>Retry</button>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard" style={{ display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>
      {/* Header */}
      <div className="dashboard-header">
        <h1>ArchMind</h1>
        <div className="header-stats">
          <div className="stat">
            <span>Nodes:</span>
            <span className="stat-value">{nodes.length}</span>
          </div>
          <div className="stat">
            <span>Edges:</span>
            <span className="stat-value">{edges.length}</span>
          </div>
          <button
            onClick={refreshGraph}
            style={{
              background: 'transparent',
              border: '1px solid var(--vscode-panel-border)',
              color: 'var(--vscode-foreground)',
              padding: '4px 12px',
              borderRadius: 4,
              cursor: 'pointer',
              fontSize: 12,
              fontFamily: 'inherit',
            }}
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="tab-nav">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            className={`${activeTab === tab.id ? 'active' : ''} ${!tab.active ? 'disabled' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
            {tab.phase && ` (${tab.phase})`}
          </button>
        ))}
      </div>

      {/* Main Layout (Split View) */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left Side: Active Tab Content */}
        <div className="tab-content" style={{ flex: 7, overflow: 'hidden' }}>
          {renderTab()}
        </div>
        
        {/* Right Side: Persistent Chat Panel */}
        <div style={{ flex: 3, borderLeft: '1px solid var(--vscode-panel-border)' }}>
          <ChatPanel />
        </div>
      </div>
    </div>
  );
};
