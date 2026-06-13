import * as vscode from 'vscode';

export interface Citation {
    source: string;
    reference: string;
    confidence_score: number;
}

export interface ChatResponse {
    answer: string;
    citations: Citation[];
    confidence: number;
    confidence_label: string;
    fallback_mode: boolean;
    sources_used: string[];
    error: string | null;
    processing_time_ms: number;
}

export class SynthesisClient {
    private baseUrl: string;

    constructor() {
        // Hardcoded for MVP as per spec
        this.baseUrl = 'http://localhost:8005';
    }

    async chat(question: string): Promise<ChatResponse> {
        try {
            const response = await fetch(`${this.baseUrl}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ question })
            });

            if (!response.ok) {
                const text = await response.text();
                throw new Error(`Synthesis Service error: ${response.status} - ${text}`);
            }

            return await response.json() as ChatResponse;
        } catch (error: any) {
            throw new Error(`Synthesis Service unavailable: ${error.message}`);
        }
    }
}
