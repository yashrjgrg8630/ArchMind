/**
 * useGraph — custom React hook for graph data management.
 *
 * Fetches graph data via postMessage to the extension host,
 * listens for responses, and manages loading/error/selection state.
 */
import { useState, useEffect, useCallback } from 'react';
import { getVsCodeApi, GraphNode, GraphEdge, IncomingMessage } from '../utilities/vscode';

export interface UseGraphReturn {
    nodes: GraphNode[];
    edges: GraphEdge[];
    loading: boolean;
    error: string | null;
    refreshGraph: () => void;
    selectNode: (nodeId: string | null) => void;
    selectedNode: GraphNode | null;
}

export function useGraph(): UseGraphReturn {
    const [nodes, setNodes] = useState<GraphNode[]>([]);
    const [edges, setEdges] = useState<GraphEdge[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

    const vscodeApi = getVsCodeApi();

    // Listen for messages from extension host
    useEffect(() => {
        const handler = (event: MessageEvent<IncomingMessage>) => {
            const message = event.data;

            switch (message.type) {
                case 'graphData':
                    setNodes(message.payload.nodes);
                    setEdges(message.payload.edges);
                    setLoading(false);
                    setError(null);
                    break;

                case 'error':
                    if (!message.command || ['getGraph', 'refreshGraph', 'resetGraph'].includes(message.command)) {
                        setError(message.message);
                        setLoading(false);
                    }
                    break;
            }
        };

        window.addEventListener('message', handler);
        return () => window.removeEventListener('message', handler);
    }, []);

    // Request graph data on mount
    useEffect(() => {
        setLoading(true);
        vscodeApi.postMessage({ type: 'getGraph' });
    }, []);

    const refreshGraph = useCallback(() => {
        setLoading(true);
        setError(null);
        vscodeApi.postMessage({ type: 'getGraph' });
    }, []);

    const selectNode = useCallback(
        (nodeId: string | null) => {
            if (nodeId === null) {
                setSelectedNode(null);
                return;
            }
            const node = nodes.find((n) => n.id === nodeId) ?? null;
            setSelectedNode(node);
        },
        [nodes]
    );

    return {
        nodes,
        edges,
        loading,
        error,
        refreshGraph,
        selectNode,
        selectedNode,
    };
}
