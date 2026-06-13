import { useState, useEffect, useCallback } from 'react';
import { getVsCodeApi } from '../utilities/vscode';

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

export interface UseSimulationReturn {
    services: ServiceNode[];
    selectedService: ServiceNode | null;
    simulationResult: BlastRadiusResult | null;
    cascadeChains: CascadeChain[];
    loading: boolean;
    error: string | null;
    selectService: (service: ServiceNode) => void;
    runBlastRadius: () => Promise<void>;
    runCascade: () => Promise<void>;
    clearResults: () => void;
}

export function useSimulation(): UseSimulationReturn {
    const [services, setServices] = useState<ServiceNode[]>([]);
    const [selectedService, setSelectedService] = useState<ServiceNode | null>(null);
    const [simulationResult, setSimulationResult] = useState<BlastRadiusResult | null>(null);
    const [cascadeChains, setCascadeChains] = useState<CascadeChain[]>([]);
    const [loading, setLoading] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);

    const vscodeApi = getVsCodeApi();

    useEffect(() => {
        const handleMessage = (event: MessageEvent) => {
            const message = event.data;
            if (message.type === 'servicesData') {
                setServices(message.payload);
            } else if (message.type === 'simulationResult') {
                setSimulationResult(message.payload);
                setLoading(false);
            } else if (message.type === 'cascadeResult') {
                setCascadeChains(message.payload);
                setLoading(false);
            } else if (message.type === 'error' && (!message.command || ['getServices', 'simulateBlastRadius', 'simulateCascade'].includes(message.command))) {
                setError(message.message);
                setLoading(false);
            }
        };

        window.addEventListener('message', handleMessage);
        vscodeApi.postMessage({ type: 'getServices' });

        return () => window.removeEventListener('message', handleMessage);
    }, []);

    const selectService = useCallback((service: ServiceNode) => {
        setSelectedService(service);
        clearResults();
    }, []);

    const runBlastRadius = useCallback(async () => {
        if (!selectedService) return;
        setLoading(true);
        setError(null);
        vscodeApi.postMessage({ type: 'simulateBlastRadius', nodeId: selectedService.id });
    }, [selectedService]);

    const runCascade = useCallback(async () => {
        if (!selectedService) return;
        setLoading(true);
        setError(null);
        vscodeApi.postMessage({ type: 'simulateCascade', nodeId: selectedService.id });
    }, [selectedService]);

    const clearResults = useCallback(() => {
        setSimulationResult(null);
        setCascadeChains([]);
        setError(null);
    }, []);

    return {
        services,
        selectedService,
        simulationResult,
        cascadeChains,
        loading,
        error,
        selectService,
        runBlastRadius,
        runCascade,
        clearResults
    };
}
