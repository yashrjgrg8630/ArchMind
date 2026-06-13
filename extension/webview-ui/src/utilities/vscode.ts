/**
 * VS Code API wrapper for type-safe message passing between
 * the webview (React) and the extension host.
 */

// Acquire the VS Code API — can only be called once
interface VsCodeApi {
    postMessage(message: unknown): void;
    getState(): unknown;
    setState(state: unknown): void;
}

declare function acquireVsCodeApi(): VsCodeApi;

let vscodeApi: VsCodeApi | undefined;

export function getVsCodeApi(): VsCodeApi {
    if (!vscodeApi) {
        vscodeApi = acquireVsCodeApi();
    }
    return vscodeApi;
}

// ─── Message Types ──────────────────────────────────────

export interface GetGraphMessage {
    type: 'getGraph';
}

export interface RefreshGraphMessage {
    type: 'refreshGraph';
}

export interface ResetGraphMessage {
    type: 'resetGraph';
}

export interface SelectNodeMessage {
    type: 'selectNode';
    nodeId: string;
}

export interface ChatRequestMessage {
    type: 'chatRequest';
    query: string;
}

export interface GetServicesMessage {
    type: 'getServices';
}

export interface SimulateBlastRadiusMessage {
    type: 'simulateBlastRadius';
    nodeId: string;
}

export interface SimulateCascadeMessage {
    type: 'simulateCascade';
    nodeId: string;
}

export interface SimulateTrafficSurgeMessage {
    type: 'simulateTrafficSurge';
    nodeId: string;
    surgeMultiplier: number;
}

export interface GetDebtHeatmapMessage {
    type: 'getDebtHeatmap';
    workspacePath: string;
}

export interface GetDebtForecastMessage {
    type: 'getDebtForecast';
    workspacePath: string;
}

export type OutgoingMessage =
    | GetGraphMessage
    | RefreshGraphMessage
    | ResetGraphMessage
    | SelectNodeMessage
    | ChatRequestMessage
    | GetServicesMessage
    | SimulateBlastRadiusMessage
    | SimulateCascadeMessage
    | SimulateTrafficSurgeMessage
    | GetDebtHeatmapMessage
    | GetDebtForecastMessage;

export interface GraphDataMessage {
    type: 'graphData';
    payload: {
        nodes: GraphNode[];
        edges: GraphEdge[];
    };
}

export interface ErrorMessage {
    type: 'error';
    command?: string;
    message: string;
}

export interface ChatResponseMessage {
    type: 'chatResponse';
    payload: {
        response: string;
        sources: string[];
    };
}

export interface ServicesDataMessage {
    type: 'servicesData';
    payload: { id: string; name: string }[];
}

export interface SimulationResultMessage {
    type: 'simulationResult';
    payload: any; // BlastRadiusResult
}

export interface CascadeResultMessage {
    type: 'cascadeResult';
    payload: any[]; // CascadeChain[]
}

export interface DebtHeatmapDataMessage {
    type: 'debtHeatmapData';
    payload: any; // DebtHeatmapResult
}

export interface DebtForecastDataMessage {
    type: 'debtForecastData';
    payload: any[]; // ForecastResult[]
}

export type IncomingMessage = GraphDataMessage | ErrorMessage | ChatResponseMessage | ServicesDataMessage | SimulationResultMessage | CascadeResultMessage | DebtHeatmapDataMessage | DebtForecastDataMessage;

// ─── Graph Types ────────────────────────────────────────

export interface GraphNode {
    id: string;
    label: string;
    name: string;
    language?: string;
    framework?: string;
    version?: string;
    file_paths?: string[];
    risk_score?: number;
    debt_score?: number;
    type?: string;
    host?: string;
    port?: number;
    package_name?: string;
    registry?: string;
    path?: string;
    method?: string;
    provider?: string;
    resource_type?: string;
    region?: string;
    line_count?: number;
    [key: string]: unknown;
}

export interface GraphEdge {
    source_id: string;
    target_id: string;
    type: string;
    source_label: string;
    target_label: string;
    confidence_score: number;
    is_dev_dep?: boolean;
    access_type?: string;
    version?: string;
    [key: string]: unknown;
}
