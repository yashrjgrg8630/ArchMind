/**
 * DependencyExplorer — Sortable, filterable table of all graph edges.
 *
 * Features:
 * - Columns: Service | Type | Target | Relationship | Confidence Score
 * - Sortable by any column
 * - Filter by service name or target name
 * - Color-coded confidence badge (≥0.9 green, ≥0.7 yellow, <0.7 red)
 * - Click row to select node
 * - Empty state
 */
import React, { useState, useMemo } from 'react';
import type { GraphNode, GraphEdge } from '../utilities/vscode';

interface DependencyExplorerProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  onSelectNode: (nodeId: string | null) => void;
}

type SortField = 'source' | 'type' | 'target' | 'relationship' | 'confidence';
type SortDir = 'asc' | 'desc';

export const DependencyExplorer: React.FC<DependencyExplorerProps> = ({
  nodes,
  edges,
  onSelectNode,
}) => {
  const [filter, setFilter] = useState('');
  const [sortField, setSortField] = useState<SortField>('confidence');
  const [sortDir, setSortDir] = useState<SortDir>('desc');

  // Build node lookup
  const nodeMap = useMemo(() => {
    const map = new Map<string, GraphNode>();
    nodes.forEach((n) => map.set(n.id, n));
    return map;
  }, [nodes]);

  // Build table rows with node names resolved
  const rows = useMemo(() => {
    return edges.map((edge) => {
      const sourceNode = nodeMap.get(edge.source_id);
      const targetNode = nodeMap.get(edge.target_id);
      return {
        edge,
        sourceName: sourceNode?.name || edge.source_id.slice(0, 8),
        sourceLabel: edge.source_label || sourceNode?.label || '?',
        targetName: targetNode?.name || edge.target_id.slice(0, 8),
        targetLabel: edge.target_label || targetNode?.label || '?',
        relationship: edge.type,
        confidence: edge.confidence_score,
      };
    });
  }, [edges, nodeMap]);

  // Filter
  const filteredRows = useMemo(() => {
    if (!filter) return rows;
    const lower = filter.toLowerCase();
    return rows.filter(
      (r) =>
        r.sourceName.toLowerCase().includes(lower) ||
        r.targetName.toLowerCase().includes(lower) ||
        r.relationship.toLowerCase().includes(lower)
    );
  }, [rows, filter]);

  // Sort
  const sortedRows = useMemo(() => {
    const sorted = [...filteredRows];
    sorted.sort((a, b) => {
      let cmp = 0;
      switch (sortField) {
        case 'source':
          cmp = a.sourceName.localeCompare(b.sourceName);
          break;
        case 'type':
          cmp = a.sourceLabel.localeCompare(b.sourceLabel);
          break;
        case 'target':
          cmp = a.targetName.localeCompare(b.targetName);
          break;
        case 'relationship':
          cmp = a.relationship.localeCompare(b.relationship);
          break;
        case 'confidence':
          cmp = a.confidence - b.confidence;
          break;
      }
      return sortDir === 'asc' ? cmp : -cmp;
    });
    return sorted;
  }, [filteredRows, sortField, sortDir]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDir(sortDir === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDir('desc');
    }
  };

  const getSortArrow = (field: SortField) => {
    if (sortField !== field) return '';
    return sortDir === 'asc' ? '▲' : '▼';
  };

  const getConfidenceClass = (score: number) => {
    if (score >= 0.9) return 'confidence-high';
    if (score >= 0.7) return 'confidence-medium';
    return 'confidence-low';
  };

  // Empty state
  if (edges.length === 0) {
    return (
      <div className="state-container">
        <div className="state-icon">⟶</div>
        <h3>No dependencies found</h3>
        <p>Run "ArchMind: Analyze Workspace" from the command palette to discover dependencies.</p>
      </div>
    );
  }

  return (
    <div className="dependency-explorer fade-in">
      <div className="table-controls">
        <input
          type="text"
          placeholder="Filter by service name, target, or relationship..."
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
        <span style={{ color: 'var(--vscode-descriptionForeground)', fontSize: 12 }}>
          {sortedRows.length} of {rows.length} edges
        </span>
      </div>

      <div className="dep-table-wrapper">
        <table className="dep-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('source')}>
                Source <span className="sort-arrow">{getSortArrow('source')}</span>
              </th>
              <th onClick={() => handleSort('type')}>
                Type <span className="sort-arrow">{getSortArrow('type')}</span>
              </th>
              <th onClick={() => handleSort('target')}>
                Target <span className="sort-arrow">{getSortArrow('target')}</span>
              </th>
              <th onClick={() => handleSort('relationship')}>
                Relationship <span className="sort-arrow">{getSortArrow('relationship')}</span>
              </th>
              <th onClick={() => handleSort('confidence')}>
                Confidence <span className="sort-arrow">{getSortArrow('confidence')}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {sortedRows.map((row, i) => (
              <tr
                key={`${row.edge.source_id}-${row.edge.target_id}-${row.relationship}-${i}`}
                onClick={() => onSelectNode(row.edge.source_id)}
              >
                <td>{row.sourceName}</td>
                <td style={{ color: 'var(--vscode-descriptionForeground)' }}>{row.sourceLabel}</td>
                <td>{row.targetName}</td>
                <td>
                  <code style={{ fontSize: 11 }}>{row.relationship}</code>
                </td>
                <td>
                  <span className={`confidence-badge ${getConfidenceClass(row.confidence)}`}>
                    {row.confidence.toFixed(2)}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
