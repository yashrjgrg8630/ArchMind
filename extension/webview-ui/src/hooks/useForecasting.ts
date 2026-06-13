import { useState, useEffect, useCallback } from 'react';
import { getVsCodeApi } from '../utilities/vscode';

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

export interface UseForecastingReturn {
    heatmapData: DebtHeatmapResult | null;
    forecastData: ForecastResult[];
    loading: boolean;
    error: string | null;
    refreshHeatmap: () => Promise<void>;
    selectedService: string | null;
    selectService: (name: string) => void;
}

export function useForecasting(): UseForecastingReturn {
    const [heatmapData, setHeatmapData] = useState<DebtHeatmapResult | null>(null);
    const [forecastData, setForecastData] = useState<ForecastResult[]>([]);
    const [loading, setLoading] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);
    const [selectedService, setSelectedService] = useState<string | null>(null);

    const vscodeApi = getVsCodeApi();

    useEffect(() => {
        const handleMessage = (event: MessageEvent) => {
            const message = event.data;
            if (message.type === 'debtHeatmapData') {
                setHeatmapData(message.payload);
                setLoading(false);
            } else if (message.type === 'debtForecastData') {
                setForecastData(message.payload);
            } else if (message.type === 'error' && (!message.command || ['getDebtHeatmap', 'getDebtForecast'].includes(message.command))) {
                setError(message.message);
                setLoading(false);
            }
        };

        window.addEventListener('message', handleMessage);
        
        // Initial fetch
        refreshHeatmap();

        return () => window.removeEventListener('message', handleMessage);
    }, []);

    const refreshHeatmap = useCallback(async () => {
        setLoading(true);
        setError(null);
        vscodeApi.postMessage({ type: 'getDebtHeatmap', workspacePath: '' });
        vscodeApi.postMessage({ type: 'getDebtForecast', workspacePath: '' });
    }, []);

    const selectService = useCallback((name: string) => {
        setSelectedService(name);
    }, []);

    return {
        heatmapData,
        forecastData,
        loading,
        error,
        refreshHeatmap,
        selectedService,
        selectService
    };
}
