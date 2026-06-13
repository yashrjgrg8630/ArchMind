import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../hooks/useChat';

export const ChatPanel: React.FC = () => {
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
        <div className="chat-panel" style={{ display: 'flex', flexDirection: 'column', height: '100%', backgroundColor: 'var(--vscode-sideBar-background)' }}>
            <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--vscode-panel-border)', fontWeight: 'bold' }}>
                AI Architect
            </div>
            
            <div className="chat-messages" style={{ flex: 1, overflowY: 'auto', padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {messages.length === 0 && (
                    <div style={{ textAlign: 'center', color: 'var(--vscode-descriptionForeground)', marginTop: '20px', fontSize: '13px' }}>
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
                            maxWidth: '85%',
                            fontSize: '13px'
                        }}
                    >
                        <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                        {msg.sources && msg.sources.length > 0 && (
                            <div style={{ marginTop: '8px', fontSize: '0.85em', opacity: 0.8 }}>
                                <strong>Sources:</strong>
                                <ul style={{ paddingLeft: '20px', margin: '4px 0 0 0' }}>
                                    {msg.sources.map((s, i) => <li key={i}>{s}</li>)}
                                </ul>
                            </div>
                        )}
                    </div>
                ))}
                {loading && (
                    <div style={{ alignSelf: 'flex-start', padding: '8px 12px', color: 'var(--vscode-descriptionForeground)', fontSize: '13px' }}>
                        <em>ArchMind is synthesizing an answer...</em>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            <div style={{ padding: '12px', borderTop: '1px solid var(--vscode-panel-border)' }}>
                <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '8px' }}>
                    <input
                        type="text"
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        placeholder="Ask a question..."
                        disabled={loading}
                        style={{
                            flex: 1,
                            padding: '8px',
                            backgroundColor: 'var(--vscode-input-background)',
                            color: 'var(--vscode-input-foreground)',
                            border: '1px solid var(--vscode-input-border)',
                            borderRadius: '4px',
                            outline: 'none',
                            fontSize: '13px'
                        }}
                    />
                    <button
                        type="submit"
                        disabled={loading || !inputValue.trim()}
                        style={{
                            padding: '8px 12px',
                            backgroundColor: 'var(--vscode-button-background)',
                            color: 'var(--vscode-button-foreground)',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: loading || !inputValue.trim() ? 'not-allowed' : 'pointer',
                            fontSize: '13px'
                        }}
                    >
                        Send
                    </button>
                </form>
            </div>
        </div>
    );
};
