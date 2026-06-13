/**
 * BackendClient — typed REST client for all ArchMind backend services.
 *
 * All calls have a 30-second timeout via AbortController.
 * Throws BackendNotRunningError on ECONNREFUSED.
 * Throws BackendTimeoutError on timeout.
 */
import { ConfigManager } from './ConfigManager';
import { BackendNotRunningError, BackendTimeoutError } from '../utils/errorHandler';
import * as logger from '../utils/logger';

// ─── Response Types ──────────────────────────────────────

export interface HealthStatus {
    status: string;
    neo4j_connected: boolean;
    node_count: number;
}

export interface IngestionResult {
    snapshot_id: string;
    timestamp: string;
    services_found: number;
    edges_found: number;
    files_parsed: number;
    errors: string[];
}

export interface GraphSummary {
    total_nodes: number;
    total_edges: number;
    nodes_by_type: Record<string, number>;
    edges_by_type: Record<string, number>;
    last_snapshot_id: string | null;
    last_snapshot_time: string | null;
}

export interface GraphNode {
    id: string;
    label: string;
    name: string;
    [key: string]: unknown;
}

export interface GraphEdge {
    source_id: string;
    target_id: string;
    type: string;
    source_label: string;
    target_label: string;
    confidence_score: number;
    [key: string]: unknown;
}

export interface FullGraph {
    nodes: GraphNode[];
    edges: GraphEdge[];
}

export interface DeleteResult {
    deleted: boolean;
    nodes_removed: number;
}

export interface ServiceNode {
    id: string;
    name: string;
}

export interface AffectedService {
    service_id: string;
    service_name: string;
    hop_count: number;
    severity: string;
    dependency_paths: number;
    confidence_score: number;
}

export interface BlastRadiusResult {
    trigger_service_id: string;
    trigger_service_name: string;
    affected_services: AffectedService[];
    total_affected: number;
    max_severity: string;
    estimated_recovery_order: string[];
    confidence_score: number;
    simulation_timestamp: string;
}

export interface CascadeChain {
    chain: string[];
    chain_length: number;
    severity: string;
}

export interface UpstreamImpact {
    service_name: string;
    load_increase_factor: number;
    risk_level: string;
}

export interface TrafficSurgeResult {
    surge_point: string;
    surge_multiplier: number;
    affected_upstream: UpstreamImpact[];
}

export interface DebtComponents {
    coupling_score: number;
    churn_rate: number;
    size_drift: number;
    defect_density: number;
    git_available: boolean;
}

export interface ServiceDebtScore {
    service_id: string;
    service_name: string;
    debt_score: number;
    severity: string;
    components: DebtComponents;
    confidence_score: number;
}

export interface HeatmapSummary {
    critical_count: number;
    warning_count: number;
    healthy_count: number;
    highest_debt_service: string;
    average_debt_score: number;
    git_available: boolean;
}

export interface DebtHeatmapResult {
    computed_at: string;
    workspace_path: string;
    services: ServiceDebtScore[];
    summary: HeatmapSummary;
}

export interface ForecastResult {
    service_name: string;
    current_score: number;
    predictions: Record<number, number>;
    trend: string;
    confidence_score: number;
    data_points_used: number;
}

// ─── Client Implementation ───────────────────────────────

const TIMEOUT_MS = 300_000; // 5 minutes (300 seconds)

export class BackendClient {
    private readonly config: ConfigManager;

    constructor(config: ConfigManager) {
        this.config = config;
    }

    private get baseUrl(): string {
        return this.config.ingestionUrl;
    }

    private async fetchWithTimeout(
        url: string,
        options: RequestInit = {}
    ): Promise<Response> {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);

        try {
            const response = await fetch(url, {
                ...options,
                signal: controller.signal,
            });
            return response;
        } catch (err: unknown) {
            if (err instanceof Error) {
                if (err.name === 'AbortError') {
                    throw new BackendTimeoutError(
                        `Request to ${url} timed out after ${TIMEOUT_MS / 1000}s`
                    );
                }
                if (
                    err.message.includes('ECONNREFUSED') ||
                    err.message.includes('fetch failed') ||
                    err.message.includes('network')
                ) {
                    throw new BackendNotRunningError(
                        `Cannot connect to backend at ${url}`
                    );
                }
            }
            throw err;
        } finally {
            clearTimeout(timer);
        }
    }

    private async request<T>(
        method: string,
        path: string,
        body?: unknown
    ): Promise<T> {
        const url = `${this.baseUrl}${path}`;
        logger.debug(`${method} ${url}`);

        const options: RequestInit = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };

        if (body !== undefined) {
            options.body = JSON.stringify(body);
        }

        const response = await this.fetchWithTimeout(url, options);

        if (!response.ok) {
            const text = await response.text();
            throw new Error(`Backend returned ${response.status}: ${text}`);
        }

        return response.json() as Promise<T>;
    }

    // ─── Public API ────────────────────────────────────────

    async healthCheck(): Promise<HealthStatus> {
        return this.request<HealthStatus>('GET', '/health');
    }

    async ingest(workspacePath: string, trigger: string = 'manual'): Promise<IngestionResult> {
        return this.request<IngestionResult>('POST', '/ingest', {
            workspace_path: workspacePath,
            trigger,
        });
    }

    async getGraphSummary(): Promise<GraphSummary> {
        return this.request<GraphSummary>('GET', '/graph/summary');
    }

    async getFullGraph(): Promise<FullGraph> {
        return this.request<FullGraph>('GET', '/graph/full');
    }

    async getNodesByType(type: string): Promise<GraphNode[]> {
        return this.request<GraphNode[]>('GET', `/graph/nodes?type=${encodeURIComponent(type)}`);
    }

    async resetGraph(): Promise<DeleteResult> {
        return this.request<DeleteResult>('DELETE', '/graph');
    }

    async chat(query: string, context?: unknown): Promise<{ response: string; sources: string[] }> {
        const url = `http://localhost:8005/chat`; // synthesis service runs on port 8005
        logger.debug(`POST ${url}`);

        const options: RequestInit = {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: query, context }),
        };

        const response = await this.fetchWithTimeout(url, options);

        if (!response.ok) {
            const text = await response.text();
            throw new Error(`Synthesis backend returned ${response.status}: ${text}`);
        }

        const data = await response.json() as any;
        return {
            response: data.answer || "No answer provided.",
            sources: data.sources_used || []
        };
    }

    async getAllServices(): Promise<ServiceNode[]> {
        const url = `${this.config.simulationUrl}/services`;
        const response = await this.fetchWithTimeout(url);
        if (!response.ok) throw new Error(`Simulation backend returned ${response.status}`);
        return response.json() as Promise<ServiceNode[]>;
    }

    async simulateBlastRadius(nodeId: string): Promise<BlastRadiusResult> {
        const url = `${this.config.simulationUrl}/simulate/blast-radius`;
        const options: RequestInit = {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ node_id: nodeId }),
        };
        const response = await this.fetchWithTimeout(url, options);
        if (response.status === 404) throw new Error('ServiceNotFoundError');
        if (!response.ok) throw new Error(`Simulation backend returned ${response.status}`);
        return response.json() as Promise<BlastRadiusResult>;
    }

    async simulateCascade(nodeId: string): Promise<CascadeChain[]> {
        const url = `${this.config.simulationUrl}/simulate/cascade`;
        const options: RequestInit = {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ node_id: nodeId }),
        };
        const response = await this.fetchWithTimeout(url, options);
        if (!response.ok) throw new Error(`Simulation backend returned ${response.status}`);
        return response.json() as Promise<CascadeChain[]>;
    }

    async simulateTrafficSurge(nodeId: string, surgeMultiplier: number = 10): Promise<TrafficSurgeResult> {
        const url = `${this.config.simulationUrl}/simulate/traffic-surge`;
        const options: RequestInit = {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ node_id: nodeId, surge_multiplier: surgeMultiplier }),
        };
        const response = await this.fetchWithTimeout(url, options);
        if (!response.ok) throw new Error(`Simulation backend returned ${response.status}`);
        return response.json() as Promise<TrafficSurgeResult>;
    }

    async getDebtHeatmap(workspacePath: string): Promise<DebtHeatmapResult> {
        // toWSL2Path is typically something like replacing C:\ with /mnt/c/
        let formattedPath = workspacePath;
        if (formattedPath.match(/^[a-zA-Z]:\\/)) {
            const drive = formattedPath[0].toLowerCase();
            formattedPath = `/mnt/${drive}/${formattedPath.slice(3).replace(/\\/g, '/')}`;
        } else if (formattedPath.match(/^[a-zA-Z]:\//)) {
            const drive = formattedPath[0].toLowerCase();
            formattedPath = `/mnt/${drive}/${formattedPath.slice(3)}`;
        }
        
        const url = `${this.config.forecastingUrl}/debt/heatmap?workspace_path=${encodeURIComponent(formattedPath)}`;
        const response = await this.fetchWithTimeout(url);
        if (!response.ok) throw new Error(`Forecasting backend returned ${response.status}`);
        return response.json() as Promise<DebtHeatmapResult>;
    }

    async getDebtForecast(workspacePath: string): Promise<ForecastResult[]> {
        let formattedPath = workspacePath;
        if (formattedPath.match(/^[a-zA-Z]:\\/)) {
            const drive = formattedPath[0].toLowerCase();
            formattedPath = `/mnt/${drive}/${formattedPath.slice(3).replace(/\\/g, '/')}`;
        } else if (formattedPath.match(/^[a-zA-Z]:\//)) {
            const drive = formattedPath[0].toLowerCase();
            formattedPath = `/mnt/${drive}/${formattedPath.slice(3)}`;
        }

        const url = `${this.config.forecastingUrl}/debt/forecast?workspace_path=${encodeURIComponent(formattedPath)}`;
        const response = await this.fetchWithTimeout(url);
        if (!response.ok) throw new Error(`Forecasting backend returned ${response.status}`);
        return response.json() as Promise<ForecastResult[]>;
    }
}
