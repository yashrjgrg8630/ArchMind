import { useState, useEffect, useCallback } from 'react';
import { getVsCodeApi, IncomingMessage } from '../utilities/vscode';

export interface ChatMessage {
    role: 'user' | 'assistant';
    content: string;
    sources?: string[];
}

export function useChat() {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [loading, setLoading] = useState(false);
    const vscodeApi = getVsCodeApi();

    useEffect(() => {
        const handler = (event: MessageEvent<IncomingMessage>) => {
            const message = event.data;
            if (message.type === 'chatResponse') {
                setMessages((prev) => [
                    ...prev,
                    {
                        role: 'assistant',
                        content: message.payload.response,
                        sources: message.payload.sources,
                    },
                ]);
                setLoading(false);
            } else if (message.type === 'error' && (!message.command || message.command === 'chatRequest')) {
                setLoading(false);
                setMessages((prev) => [
                    ...prev,
                    {
                        role: 'assistant',
                        content: `Error: ${message.message}`,
                    },
                ]);
            }
        };

        window.addEventListener('message', handler);
        return () => window.removeEventListener('message', handler);
    }, []);

    const sendMessage = useCallback((query: string) => {
        if (!query.trim()) return;
        
        setMessages((prev) => [...prev, { role: 'user', content: query }]);
        setLoading(true);
        vscodeApi.postMessage({ type: 'chatRequest', query });
    }, [vscodeApi]);

    return {
        messages,
        loading,
        sendMessage,
    };
}
