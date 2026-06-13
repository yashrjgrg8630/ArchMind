import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../hooks/useChat';

export const ArchitectChat: React.FC = () => {
    const { messages, loading, sendMessage } = useChat();
    const [inputValue, setInputValue] = useState('');
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, loading]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (inputValue.trim() && !loading) {
            sendMessage(inputValue);
            setInputValue('');
        }
    };

    return (
        <div className="architect-chat" style={{ display: 'flex', flexDirection: 'column', height: '100%', padding: '16px' }}>
            <div className="chat-messages" style={{ flex: 1, overflowY: 'auto', marginBottom: '16px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {messages.length === 0 && (
                    <div style={{ textAlign: 'center', color: 'var(--vscode-descriptionForeground)', marginTop: '20px' }}>
                        <p>Ask me anything about your project's architecture, dependencies, or codebase!</p>
                    </div>
                )}
                {messages.map((msg, idx) => (
                    <div
                        key={idx}
                        style={{
                            alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                            backgroundColor: msg.role === 'user' ? 'var(--vscode-button-background)' : 'var(--vscode-editor-inactiveSelectionBackground)',
                            color: msg.role === 'user' ? 'var(--vscode-button-foreground)' : 'var(--vscode-editor-foreground)',
                            padding: '8px 12px',
                            borderRadius: '8px',
                            maxWidth: '80%',
                        }}
                    >
                        <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                        {msg.sources && msg.sources.length > 0 && (
                            <div style={{ marginTop: '8px', fontSize: '0.85em', opacity: 0.8 }}>
                                <strong>Sources:</strong>
                                <ul>
                                    {msg.sources.map((s, i) => <li key={i}>{s}</li>)}
                                </ul>
                            </div>
                        )}
                    </div>
                ))}
                {loading && (
                    <div style={{ alignSelf: 'flex-start', padding: '8px 12px', color: 'var(--vscode-descriptionForeground)' }}>
                        <em>ArchMind is thinking...</em>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '8px' }}>
                <input
                    type="text"
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    placeholder="Ask about your architecture..."
                    disabled={loading}
                    style={{
                        flex: 1,
                        padding: '8px',
                        backgroundColor: 'var(--vscode-input-background)',
                        color: 'var(--vscode-input-foreground)',
                        border: '1px solid var(--vscode-input-border)',
                        borderRadius: '4px'
                    }}
                />
                <button
                    type="submit"
                    disabled={loading || !inputValue.trim()}
                    style={{
                        padding: '8px 16px',
                        backgroundColor: 'var(--vscode-button-background)',
                        color: 'var(--vscode-button-foreground)',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: loading || !inputValue.trim() ? 'not-allowed' : 'pointer'
                    }}
                >
                    Send
                </button>
            </form>
        </div>
    );
};
