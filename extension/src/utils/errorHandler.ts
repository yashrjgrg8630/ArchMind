/**
 * ArchMind Error Handler — centralized error handling with user-facing messages.
 */
import * as vscode from 'vscode';
import * as logger from './logger';

/** Thrown when the backend is not running or unreachable. */
export class BackendNotRunningError extends Error {
    constructor(message?: string) {
        super(message || 'ArchMind backend is not running');
        this.name = 'BackendNotRunningError';
    }
}

/** Thrown when a backend request times out. */
export class BackendTimeoutError extends Error {
    constructor(message?: string) {
        super(message || 'ArchMind backend request timed out');
        this.name = 'BackendTimeoutError';
    }
}

/**
 * Handle an error with appropriate user notification.
 * @param err The error to handle.
 * @param context Human-readable context about what was happening.
 */
export async function handleError(err: unknown, context: string): Promise<void> {
    const message = err instanceof Error ? err.message : String(err);
    logger.error(`${context}: ${message}`);

    if (err instanceof BackendNotRunningError) {
        const action = await vscode.window.showErrorMessage(
            `ArchMind: Backend is not running. ${context}`,
            'Start Docker',
            'View Logs'
        );
        if (action === 'Start Docker') {
            await vscode.commands.executeCommand('archmind.startDocker');
        } else if (action === 'View Logs') {
            logger.show();
        }
    } else if (err instanceof BackendTimeoutError) {
        const action = await vscode.window.showErrorMessage(
            `ArchMind: Request timed out. ${context}`,
            'Retry',
            'View Logs'
        );
        if (action === 'View Logs') {
            logger.show();
        }
    } else {
        vscode.window.showErrorMessage(
            `ArchMind: ${context} — ${message}`
        );
    }
}
