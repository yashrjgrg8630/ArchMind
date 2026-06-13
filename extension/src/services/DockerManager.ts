/**
 * DockerManager — manages Docker Compose lifecycle for backend services.
 *
 * - ensureRunning(): check health, start if needed
 * - start(): docker compose up -d
 * - stop(): docker compose down
 * - Status bar indicator showing running/offline state
 */
import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { ConfigManager } from './ConfigManager';
import { BackendClient } from './BackendClient';
import * as logger from '../utils/logger';

export class DockerManager {
    private readonly config: ConfigManager;
    private readonly backendClient: BackendClient;
    private statusBarItem: vscode.StatusBarItem;
    private dockerOutputChannel: vscode.OutputChannel;
    private extensionContext?: vscode.ExtensionContext;

    constructor(config: ConfigManager, backendClient: BackendClient) {
        this.config = config;
        this.backendClient = backendClient;

        // Status bar item on the right side
        this.statusBarItem = vscode.window.createStatusBarItem(
            vscode.StatusBarAlignment.Right,
            100
        );
        this.statusBarItem.command = 'archmind.toggleDocker';
        this.statusBarItem.show();

        // Output channel for Docker logs
        this.dockerOutputChannel = vscode.window.createOutputChannel('ArchMind: Docker');
    }

    setContext(context: vscode.ExtensionContext) {
        this.extensionContext = context;
    }

    /**
     * Check if backend is healthy, start Docker if not.
     */
    async ensureRunning(): Promise<void> {
        const isUp = await this.isRunning();
        if (isUp) {
            this.setStatusRunning();
            logger.info('Backend is already running');
            return;
        }

        if (this.config.dockerAutoStart) {
            logger.info('Backend not running, auto-starting Docker Compose...');
            await this.start();
        } else {
            this.setStatusOffline();
            logger.info('Backend not running (auto-start disabled)');
        }
    }

    /**
     * Check if the backend is reachable.
     */
    async isRunning(): Promise<boolean> {
        try {
            const health = await this.backendClient.healthCheck();
            return health.status === 'ok';
        } catch {
            return false;
        }
    }

    /**
     * Start Docker Compose services.
     */
    async start(): Promise<void> {
        const composePath = this.getComposePath();
        if (!composePath) {
            logger.error('Cannot find docker-compose.yml');
            vscode.window.showErrorMessage(
                'ArchMind: Cannot find backend docker-compose.yml. Please start the backend manually or set archmind.docker.composePath.'
            );
            this.setStatusOffline();
            return;
        }

        this.setStatusStarting();
        this.dockerOutputChannel.show(true);
        this.dockerOutputChannel.appendLine(`Starting Docker Compose from: ${composePath}`);

        try {
            const composeDir = path.dirname(composePath);

            // Run docker compose up -d
            const terminal = vscode.window.createTerminal({
                name: 'ArchMind: Docker',
                cwd: composeDir,
            });
            terminal.sendText('docker compose up -d --build');
            terminal.show();

            // Poll for health
            const started = await this.waitForHealth(60);
            if (started) {
                this.setStatusRunning();
                logger.info('Docker Compose started successfully');
                vscode.window.showInformationMessage('ArchMind: Backend started successfully');
            } else {
                this.setStatusOffline();
                logger.error('Docker Compose failed to become healthy within 60s');
                vscode.window.showErrorMessage(
                    'ArchMind: Backend failed to start within 60 seconds. Check Docker logs.'
                );
            }
        } catch (err) {
            this.setStatusOffline();
            const message = err instanceof Error ? err.message : String(err);
            logger.error(`Failed to start Docker Compose: ${message}`);
            vscode.window.showErrorMessage(`ArchMind: Failed to start Docker — ${message}`);
        }
    }

    /**
     * Stop Docker Compose services.
     */
    async stop(): Promise<void> {
        const composePath = this.getComposePath();
        if (!composePath) {
            return;
        }

        const composeDir = path.dirname(composePath);
        const terminal = vscode.window.createTerminal({
            name: 'ArchMind: Docker Stop',
            cwd: composeDir,
        });
        terminal.sendText('docker compose down');
        terminal.show();

        this.setStatusOffline();
        logger.info('Docker Compose stopped');
    }

    /**
     * Poll backend health every 3 seconds for up to `maxSeconds`.
     */
    private async waitForHealth(maxSeconds: number): Promise<boolean> {
        const pollInterval = 3000;
        const maxAttempts = Math.ceil((maxSeconds * 1000) / pollInterval);

        for (let i = 0; i < maxAttempts; i++) {
            await new Promise((resolve) => setTimeout(resolve, pollInterval));
            if (await this.isRunning()) {
                return true;
            }
            this.dockerOutputChannel.appendLine(
                `Waiting for backend... (${(i + 1) * 3}s / ${maxSeconds}s)`
            );
        }
        return false;
    }

    /**
     * Find the docker-compose.yml path.
     */
    private getComposePath(): string | undefined {
        // Check custom path setting first
        const customPath = this.config.dockerComposePath;
        if (customPath && fs.existsSync(customPath)) {
            return customPath;
        }

        const candidates: string[] = [];

        // Look for backend/docker-compose.yml relative to active workspace
        const workspaceFolders = vscode.workspace.workspaceFolders;
        if (workspaceFolders && workspaceFolders.length > 0) {
            const wsRoot = workspaceFolders[0].uri.fsPath;
            candidates.push(
                path.join(wsRoot, 'backend', 'docker-compose.yml'),
                path.join(wsRoot, 'docker-compose.yml')
            );
        }

        // Look in extension installation directory
        if (this.extensionContext) {
            const extRoot = this.extensionContext.extensionPath;
            // The extension folder is usually nested when developing
            // extRoot will be /extension, so look in parent
            const projectRoot = path.join(extRoot, '..');
            candidates.push(
                path.join(projectRoot, 'backend', 'docker-compose.yml'),
                path.join(extRoot, 'backend', 'docker-compose.yml')
            );
        }

        for (const candidate of candidates) {
            if (fs.existsSync(candidate)) {
                return candidate;
            }
        }

        return undefined;
    }

    // ─── Status Bar Updates ──────────────────────────────

    private setStatusRunning(): void {
        this.statusBarItem.text = '$(server) ArchMind: Running';
        this.statusBarItem.backgroundColor = undefined;
        this.statusBarItem.tooltip = 'ArchMind backend is running. Click to stop.';
    }

    private setStatusOffline(): void {
        this.statusBarItem.text = '$(warning) ArchMind: Offline';
        this.statusBarItem.backgroundColor = new vscode.ThemeColor(
            'statusBarItem.warningBackground'
        );
        this.statusBarItem.tooltip = 'ArchMind backend is offline. Click to start.';
    }

    private setStatusStarting(): void {
        this.statusBarItem.text = '$(sync~spin) ArchMind: Starting...';
        this.statusBarItem.backgroundColor = undefined;
        this.statusBarItem.tooltip = 'ArchMind backend is starting...';
    }

    dispose(): void {
        this.statusBarItem.dispose();
        this.dockerOutputChannel.dispose();
    }
}
