/**
 * ArchitectureGraph — Interactive D3 force-directed graph visualization.
 *
 * Features:
 * - Color-coded nodes by type (Service=blue, Database=green, etc.)
 * - Styled edges by relationship type
 * - Drag nodes, click-to-select, zoom/pan
 * - Details panel on node click
 * - Legend overlay
 * - Empty state when no data
 */
import React, { useRef, useEffect, useState, useCallback } from 'react';
import * as d3 from 'd3';
import type { GraphNode, GraphEdge } from '../utilities/vscode';

// ─── Color & Size Config ────────────────────────────────

const NODE_COLORS: Record<string, string> = {
  Service: '#4A9EFF',
  Database: '#51CF66',
  Queue: '#FF922B',
  ExternalDep: '#868E96',
  InfraResource: '#CC5DE8',
  File: '#A9E34B',
  Endpoint: '#20C997',
  DeploymentUnit: '#E599F7',
  BusinessDomain: '#FFD43B',
};

const NODE_SIZES: Record<string, number> = {
  Service: 20,
  Database: 16,
  Queue: 14,
  ExternalDep: 12,
  InfraResource: 14,
  File: 10,
  Endpoint: 12,
  DeploymentUnit: 14,
  BusinessDomain: 14,
};

const EDGE_STYLES: Record<string, { stroke: string; width: number; dash: string }> = {
  CALLS: { stroke: '#4A9EFF', width: 2, dash: '' },
  DEPENDS_ON: { stroke: '#868E96', width: 1, dash: '5,3' },
  USES: { stroke: '#51CF66', width: 1.5, dash: '' },
  DEPLOYS: { stroke: '#CC5DE8', width: 1, dash: '3,3' },
  DEFINES: { stroke: '#A9E34B', width: 1, dash: '2,4' },
  EXPOSES: { stroke: '#20C997', width: 1, dash: '' },
  PUBLISHES_TO: { stroke: '#FF922B', width: 1.5, dash: '' },
  SUBSCRIBES_FROM: { stroke: '#FF922B', width: 1.5, dash: '5,3' },
  BELONGS_TO: { stroke: '#FFD43B', width: 1, dash: '3,3' },
};

// ─── D3 Types ───────────────────────────────────────────

interface SimNode extends d3.SimulationNodeDatum {
  id: string;
  label: string;
  name: string;
  data: GraphNode;
}

interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  type: string;
  confidence_score: number;
  data: GraphEdge;
}

// ─── Component ──────────────────────────────────────────

interface ArchitectureGraphProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNode: GraphNode | null;
  onSelectNode: (nodeId: string | null) => void;
}

export const ArchitectureGraph: React.FC<ArchitectureGraphProps> = ({
  nodes,
  edges,
  selectedNode,
  onSelectNode,
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });

  // Resize observer
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        setDimensions({
          width: entry.contentRect.width,
          height: entry.contentRect.height,
        });
      }
    });

    observer.observe(container);
    return () => observer.disconnect();
  }, []);

  // D3 rendering
  useEffect(() => {
    if (!svgRef.current || nodes.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll('*').remove();

    const { width, height } = dimensions;

    // Build node/link data for D3
    const simNodes: SimNode[] = nodes.map((n) => ({
      id: n.id,
      label: n.label,
      name: n.name || n.id,
      data: n,
    }));

    const nodeMap = new Map(simNodes.map((n) => [n.id, n]));

    const simLinks: SimLink[] = edges
      .filter((e) => nodeMap.has(e.source_id) && nodeMap.has(e.target_id))
      .map((e) => ({
        source: e.source_id,
        target: e.target_id,
        type: e.type,
        confidence_score: e.confidence_score,
        data: e,
      }));

    // Zoom behavior
    const zoomBehavior = d3.zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.1, 4])
      .on('zoom', (event) => {
        g.attr('transform', event.transform);
      });

    svg.call(zoomBehavior);

    const g = svg.append('g');

    // Arrow markers for directed edges
    const defs = svg.append('defs');
    Object.entries(EDGE_STYLES).forEach(([type, style]) => {
      defs.append('marker')
        .attr('id', `arrow-${type}`)
        .attr('viewBox', '0 -5 10 10')
        .attr('refX', 25)
        .attr('refY', 0)
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', style.stroke)
        .attr('opacity', 0.6);
    });

    // Force simulation
    const simulation = d3.forceSimulation<SimNode>(simNodes)
      .force('link', d3.forceLink<SimNode, SimLink>(simLinks)
        .id((d) => d.id)
        .distance(120)
      )
      .force('charge', d3.forceManyBody().strength(-300))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collide', d3.forceCollide().radius(40));

    // Draw edges
    const link = g.append('g')
      .selectAll<SVGLineElement, SimLink>('line')
      .data(simLinks)
      .join('line')
      .attr('class', 'graph-edge')
      .attr('stroke', (d) => EDGE_STYLES[d.type]?.stroke || '#666')
      .attr('stroke-width', (d) => EDGE_STYLES[d.type]?.width || 1)
      .attr('stroke-dasharray', (d) => EDGE_STYLES[d.type]?.dash || '')
      .attr('marker-end', (d) => `url(#arrow-${d.type})`)
      .attr('opacity', 0.7);

    // Draw nodes
    const node = g.append('g')
      .selectAll<SVGGElement, SimNode>('g')
      .data(simNodes)
      .join('g')
      .attr('class', 'graph-node')
      .call(
        d3.drag<SVGGElement, SimNode>()
          .on('start', (event, d) => {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on('drag', (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on('end', (event, d) => {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          })
      );

    // Node circles
    node.append('circle')
      .attr('r', (d) => NODE_SIZES[d.label] || 12)
      .attr('fill', (d) => NODE_COLORS[d.label] || '#666')
      .attr('stroke', (d) => NODE_COLORS[d.label] || '#666')
      .attr('stroke-width', 1.5)
      .attr('fill-opacity', 0.2);

    // Node labels
    node.append('text')
      .text((d) => {
        const name = d.name;
        return name.length > 15 ? name.slice(0, 14) + '…' : name;
      })
      .attr('dy', (d) => (NODE_SIZES[d.label] || 12) + 14)
      .attr('text-anchor', 'middle')
      .style('font-size', '10px')
      .style('fill', 'var(--vscode-foreground, #ccc)');

    // Click handler
    node.on('click', (_event, d) => {
      onSelectNode(selectedNode?.id === d.id ? null : d.id);
    });

    // Hover tooltip
    const tooltip = d3.select(tooltipRef.current);

    node.on('mouseenter', (event, d) => {
      const connectedEdges = simLinks.filter(
        (l) => {
          const src = typeof l.source === 'object' ? l.source.id : l.source;
          const tgt = typeof l.target === 'object' ? l.target.id : l.target;
          return src === d.id || tgt === d.id;
        }
      );

      tooltip
        .style('display', 'block')
        .style('left', `${event.pageX + 12}px`)
        .style('top', `${event.pageY - 10}px`)
        .html(`
          <div class="tooltip-type">${d.label}</div>
          <div class="tooltip-name">${d.name}</div>
          <div class="tooltip-meta">Connections: ${connectedEdges.length}</div>
        `);
    });

    node.on('mousemove', (event) => {
      tooltip
        .style('left', `${event.pageX + 12}px`)
        .style('top', `${event.pageY - 10}px`);
    });

    node.on('mouseleave', () => {
      tooltip.style('display', 'none');
    });

    // Highlight selection
    const updateHighlight = () => {
      if (selectedNode) {
        const connectedIds = new Set<string>();
        connectedIds.add(selectedNode.id);
        simLinks.forEach((l) => {
          const src = typeof l.source === 'object' ? l.source.id : l.source;
          const tgt = typeof l.target === 'object' ? l.target.id : l.target;
          if (src === selectedNode.id) connectedIds.add(tgt as string);
          if (tgt === selectedNode.id) connectedIds.add(src as string);
        });

        node.classed('faded', (d) => !connectedIds.has(d.id));
        node.classed('selected', (d) => d.id === selectedNode.id);
        link.classed('faded', (d) => {
          const src = typeof d.source === 'object' ? d.source.id : d.source;
          const tgt = typeof d.target === 'object' ? d.target.id : d.target;
          return src !== selectedNode.id && tgt !== selectedNode.id;
        });
      } else {
        node.classed('faded', false).classed('selected', false);
        link.classed('faded', false);
      }
    };

    updateHighlight();

    // Tick
    simulation.on('tick', () => {
      link
        .attr('x1', (d) => (d.source as SimNode).x!)
        .attr('y1', (d) => (d.source as SimNode).y!)
        .attr('x2', (d) => (d.target as SimNode).x!)
        .attr('y2', (d) => (d.target as SimNode).y!);

      node.attr('transform', (d) => `translate(${d.x},${d.y})`);
    });

    return () => {
      simulation.stop();
    };
  }, [nodes, edges, dimensions, selectedNode, onSelectNode]);

  // Empty state
  if (nodes.length === 0) {
    return (
      <div className="state-container">
        <div className="state-icon">◈</div>
        <h3>No graph data</h3>
        <p>Run "ArchMind: Analyze Workspace" from the command palette to build your architecture graph.</p>
      </div>
    );
  }

  return (
    <div className="graph-container fade-in">
      <div className="graph-svg-wrapper" ref={containerRef}>
        {/* Legend */}
        <div className="graph-legend">
          <h4>Node Types</h4>
          {Object.entries(NODE_COLORS)
            .filter(([type]) => nodes.some((n) => n.label === type))
            .map(([type, color]) => (
              <div className="legend-item" key={type}>
                <div className="legend-dot" style={{ backgroundColor: color }} />
                <span>{type}</span>
              </div>
            ))}
        </div>

        <svg ref={svgRef} width={dimensions.width} height={dimensions.height} />
        <div className="graph-tooltip" ref={tooltipRef} style={{ display: 'none' }} />
      </div>

      {/* Details panel */}
      {selectedNode && (
        <div className="node-details fade-in">
          <div
            className="detail-badge"
            style={{ backgroundColor: NODE_COLORS[selectedNode.label] || '#666' }}
          >
            {selectedNode.label}
          </div>
          <h3>{selectedNode.name}</h3>

          {selectedNode.language && (
            <div className="detail-row">
              <span className="detail-label">Language</span>
              <span className="detail-value">{selectedNode.language}</span>
            </div>
          )}
          {selectedNode.framework && (
            <div className="detail-row">
              <span className="detail-label">Framework</span>
              <span className="detail-value">{selectedNode.framework}</span>
            </div>
          )}
          {selectedNode.version && (
            <div className="detail-row">
              <span className="detail-label">Version</span>
              <span className="detail-value">{selectedNode.version}</span>
            </div>
          )}
          {selectedNode.risk_score !== undefined && selectedNode.label === 'Service' && (
            <div className="detail-row">
              <span className="detail-label">Risk Score</span>
              <span className="detail-value">{selectedNode.risk_score}</span>
            </div>
          )}
          {selectedNode.debt_score !== undefined && selectedNode.label === 'Service' && (
            <div className="detail-row">
              <span className="detail-label">Debt Score</span>
              <span className="detail-value">{selectedNode.debt_score}</span>
            </div>
          )}
          {selectedNode.package_name && (
            <div className="detail-row">
              <span className="detail-label">Package</span>
              <span className="detail-value">{selectedNode.package_name}</span>
            </div>
          )}
          {selectedNode.registry && (
            <div className="detail-row">
              <span className="detail-label">Registry</span>
              <span className="detail-value">{selectedNode.registry}</span>
            </div>
          )}
          {selectedNode.type && selectedNode.label === 'Database' && (
            <div className="detail-row">
              <span className="detail-label">DB Type</span>
              <span className="detail-value">{selectedNode.type}</span>
            </div>
          )}
          {selectedNode.host && (
            <div className="detail-row">
              <span className="detail-label">Host</span>
              <span className="detail-value">{selectedNode.host}</span>
            </div>
          )}
          {selectedNode.provider && (
            <div className="detail-row">
              <span className="detail-label">Provider</span>
              <span className="detail-value">{selectedNode.provider}</span>
            </div>
          )}
          {selectedNode.path && selectedNode.label !== 'File' && (
            <div className="detail-row">
              <span className="detail-label">Path</span>
              <span className="detail-value">{selectedNode.path}</span>
            </div>
          )}
          {selectedNode.method && (
            <div className="detail-row">
              <span className="detail-label">Method</span>
              <span className="detail-value">{selectedNode.method}</span>
            </div>
          )}

          <div className="detail-row" style={{ marginTop: 8 }}>
            <span className="detail-label">Connections</span>
            <span className="detail-value">
              {edges.filter(
                (e) =>
                  e.source_id === selectedNode.id || e.target_id === selectedNode.id
              ).length}
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
