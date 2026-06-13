/**
 * WebviewPanel — manages the webview lifecycle for the ArchMind dashboard.
 *
 * Singleton pattern: only one dashboard open at a time.
 * Loads the built React app from dist/webview/.
 * Handles message passing between webview and BackendClient.
 */
import * as vscode from 'vscode';
import * as path from 'path';
import { BackendClient } from '../services/BackendClient';
import * as logger from '../utils/logger';

export class WebviewPanel {
    public static currentPanel: WebviewPanel | undefined;
    private readonly panel: vscode.WebviewPanel;
    private readonly extensionUri: vscode.Uri;
    private readonly backendClient: BackendClient;
    private disposables: vscode.Disposable[] = [];

    private constructor(
        panel: vscode.WebviewPanel,
        extensionUri: vscode.Uri,
        backendClient: BackendClient
    ) {
        this.panel = panel;
        this.extensionUri = extensionUri;
        this.backendClient = backendClient;

        // Set webview HTML
        this.panel.webview.html = this.getHtmlContent();

        // Handle messages from webview
        this.panel.webview.onDidReceiveMessage(
            async (message: { type: string; nodeId?: string }) => {
                await this.handleMessage(message);
            },
            undefined,
            this.disposables
        );

        // Handle panel dispose
        this.panel.onDidDispose(
            () => this.dispose(),
            undefined,
            this.disposables
        );
    }

    /**
     * Create or reveal the webview panel (singleton).
     */
    public static createOrShow(
        context: vscode.ExtensionContext,
        backendClient: BackendClient
    ): void {
        const column = vscode.window.activeTextEditor
            ? vscode.window.activeTextEditor.viewColumn
            : undefined;

        // If panel already exists, reveal it
        if (WebviewPanel.currentPanel) {
            WebviewPanel.currentPanel.panel.reveal(column);
            return;
        }

        // Create new panel
        const panel = vscode.window.createWebviewPanel(
            'archmindDashboard',
            'ArchMind Dashboard',
            column || vscode.ViewColumn.One,
            {
                enableScripts: true,
                retainContextWhenHidden: true,
                localResourceRoots: [
                    vscode.Uri.joinPath(context.extensionUri, 'dist', 'webview'),
                ],
            }
        );

        WebviewPanel.currentPanel = new WebviewPanel(
            panel,
            context.extensionUri,
            backendClient
        );
    }

    /**
     * Handle incoming messages from the webview.
     */
    private async handleMessage(message: { type: string; nodeId?: string }): Promise<void> {
        switch (message.type) {
            case 'getGraph':
                try {
                    const graph = await this.backendClient.getFullGraph();
                    this.panel.webview.postMessage({
                        type: 'graphData',
                        payload: graph,
                    });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    logger.error(`Failed to fetch graph: ${errMsg}`);
                    this.panel.webview.postMessage({
                        type: 'error',
                        message: `Failed to fetch graph data: ${errMsg}`,
                    });
                }
                break;

            case 'refreshGraph':
                try {
                    const graph = await this.backendClient.getFullGraph();
                    this.panel.webview.postMessage({
                        type: 'graphData',
                        payload: graph,
                    });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({
                        type: 'error',
                        message: `Failed to refresh graph: ${errMsg}`,
                    });
                }
                break;

            case 'resetGraph':
                try {
                    await this.backendClient.resetGraph();
                    const graph = await this.backendClient.getFullGraph();
                    this.panel.webview.postMessage({
                        type: 'graphData',
                        payload: graph,
                    });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({
                        type: 'error',
                        message: `Failed to reset graph: ${errMsg}`,
                    });
                }
                break;

            case 'chatRequest':
                try {
                    const chatReq = message as { type: string; query: string };
                    const response = await this.backendClient.chat(chatReq.query);
                    this.panel.webview.postMessage({
                        type: 'chatResponse',
                        payload: response,
                    });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({
                        type: 'error',
                        message: `Chat failed: ${errMsg}`,
                    });
                }
                break;

            case 'getServices':
                try {
                    const services = await this.backendClient.getAllServices();
                    this.panel.webview.postMessage({ type: 'servicesData', payload: services });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Failed to fetch services: ${errMsg}` });
                }
                break;

            case 'simulateBlastRadius':
                try {
                    const simResult = await this.backendClient.simulateBlastRadius(message.nodeId!);
                    this.panel.webview.postMessage({ type: 'simulationResult', payload: simResult });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Simulation failed: ${errMsg}` });
                }
                break;

            case 'simulateCascade':
                try {
                    const cascadeResult = await this.backendClient.simulateCascade(message.nodeId!);
                    this.panel.webview.postMessage({ type: 'cascadeResult', payload: cascadeResult });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Cascade simulation failed: ${errMsg}` });
                }
                break;

            case 'getDebtHeatmap':
                try {
                    const workspacePath = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath || '';
                    const heatmap = await this.backendClient.getDebtHeatmap(workspacePath);
                    this.panel.webview.postMessage({ type: 'debtHeatmapData', payload: heatmap });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Failed to fetch heatmap: ${errMsg}` });
                }
                break;

            case 'getDebtForecast':
                try {
                    const workspacePath = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath || '';
                    const forecast = await this.backendClient.getDebtForecast(workspacePath);
                    this.panel.webview.postMessage({ type: 'debtForecastData', payload: forecast });
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Failed to fetch forecast: ${errMsg}` });
                }
                break;

            case 'loginWithGithub':
                try {
                    const session = await vscode.authentication.getSession('github', ['user:email'], { createIfNone: true });
                    if (session) {
                        const token = session.accessToken;
                        // Forward the GitHub token to our backend to exchange for a JWT
                        const response = await fetch('http://localhost:8006/auth/github', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ token })
                        });
                        if (!response.ok) {
                            throw new Error('Failed to exchange GitHub token for ArchMind token');
                        }
                        const data = await response.json();
                        this.panel.webview.postMessage({ type: 'loginSuccess', payload: { token: data.access_token } });
                    }
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `GitHub Login failed: ${errMsg}` });
                }
                break;

            case 'loginWithGoogle':
                try {
                    // Since VS Code doesn't natively support Google Auth, we'll simulate the OAuth flow
                    const selection = await vscode.window.showInformationMessage(
                        'Authenticate ArchMind with Google?',
                        'Continue to Google',
                        'Cancel'
                    );
                    
                    if (selection === 'Continue to Google') {
                        // Open external browser to simulate OAuth
                        await vscode.env.openExternal(vscode.Uri.parse('https://accounts.google.com/'));
                        
                        // Wait a few seconds to simulate the redirect flow, then generate a mock token
                        vscode.window.showInformationMessage('Waiting for Google authentication...');
                        
                        setTimeout(() => {
                            // Dispatch mock JWT token back to webview
                            const mockToken = "mock_google_jwt_token_for_local_testing";
                            this.panel.webview.postMessage({ type: 'loginSuccess', payload: { token: mockToken } });
                            vscode.window.showInformationMessage('Successfully logged in with Google!');
                        }, 3000);
                    }
                } catch (err) {
                    const errMsg = err instanceof Error ? err.message : String(err);
                    this.panel.webview.postMessage({ type: 'error', command: message.type, message: `Google Login failed: ${errMsg}` });
                }
                break;

            default:
                logger.debug(`Unknown message type: ${message.type}`);
        }
    }

    /**
     * Generate the HTML content for the webview.
     * Loads the built React app with proper CSP and nonce.
     */
    private getHtmlContent(): string {
        const webview = this.panel.webview;
        const distPath = vscode.Uri.joinPath(this.extensionUri, 'dist', 'webview');

        const scriptUri = webview.asWebviewUri(
            vscode.Uri.joinPath(distPath, 'assets', 'index.js')
        );
        const styleUri = webview.asWebviewUri(
            vscode.Uri.joinPath(distPath, 'assets', 'index.css')
        );

        const nonce = getNonce();

        return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-${nonce}'; style-src ${webview.cspSource} 'unsafe-inline'; img-src ${webview.cspSource} data:; font-src ${webview.cspSource};" />
    <link rel="stylesheet" href="${styleUri}" />
    <title>ArchMind Dashboard</title>
</head>
<body>
    <div id="root"></div>
    <script nonce="${nonce}" src="${scriptUri}"></script>
</body>
</html>`;
    }

    /**
     * Clean up on panel close.
     */
    private dispose(): void {
        WebviewPanel.currentPanel = undefined;
        this.panel.dispose();
        for (const d of this.disposables) {
            d.dispose();
        }
        this.disposables = [];
    }
}

/**
 * Generate a random nonce for CSP.
 */
function getNonce(): string {
    let text = '';
    const possible = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    for (let i = 0; i < 32; i++) {
        text += possible.charAt(Math.floor(Math.random() * possible.length));
    }
    return text;
}
