/**
 * ArchMind VS Code Extension — Entry Point
 *
 * Lean activation: initializes services, registers sidebar/commands,
 * and optionally auto-starts Docker backend.
 */
import * as vscode from 'vscode';
import { ConfigManager } from './services/ConfigManager';
import { BackendClient } from './services/BackendClient';
import { DockerManager } from './services/DockerManager';
import { FileWatcher } from './services/FileWatcher';
import { ArchMindSidebarProvider } from './sidebar/ArchMindSidebarProvider';
import { registerAnalyzeWorkspaceCommand } from './commands/analyzeWorkspace';
import { registerOpenDashboardCommand } from './commands/openDashboard';
import { registerAskArchitectCommand } from './commands/askArchitect';
import { registerSimulateFailureCommand } from './commands/simulateFailure';
import * as logger from './utils/logger';

export function activate(context: vscode.ExtensionContext): void {
    logger.info('ArchMind extension activating...');

    // 1. Initialize services
    const config = new ConfigManager();
    const backendClient = new BackendClient(config);
    const dockerManager = new DockerManager(config, backendClient);
    const fileWatcher = new FileWatcher();

    dockerManager.setContext(context);

    // 2. Register sidebar
    const sidebarProvider = new ArchMindSidebarProvider(backendClient);
    context.subscriptions.push(
        vscode.window.registerTreeDataProvider('archmind-sidebar', sidebarProvider)
    );

    // 3. Register commands
    registerAnalyzeWorkspaceCommand(context, backendClient, () => {
        // Callback: refresh sidebar after successful ingestion
        sidebarProvider.refresh();
    });
    registerOpenDashboardCommand(context, backendClient);
    registerAskArchitectCommand(context);
    registerSimulateFailureCommand(context);

    // Reset Knowledge Graph command
    context.subscriptions.push(
        vscode.commands.registerCommand('archmind.resetKnowledgeGraph', async () => {
            const confirm = await vscode.window.showWarningMessage(
                'ArchMind: This will delete all nodes and edges from the knowledge graph. Continue?',
                { modal: true },
                'Reset'
            );
            if (confirm === 'Reset') {
                try {
                    const result = await backendClient.resetGraph();
                    vscode.window.showInformationMessage(
                        `ArchMind: Knowledge graph reset. ${result.nodes_removed} nodes removed.`
                    );
                    await sidebarProvider.refresh();
                } catch (err) {
                    const message = err instanceof Error ? err.message : String(err);
                    vscode.window.showErrorMessage(`ArchMind: Reset failed — ${message}`);
                }
            }
        })
    );

    // Docker toggle command (used by status bar)
    context.subscriptions.push(
        vscode.commands.registerCommand('archmind.toggleDocker', async () => {
            const isUp = await dockerManager.isRunning();
            if (isUp) {
                await dockerManager.stop();
            } else {
                await dockerManager.start();
            }
            await sidebarProvider.refresh();
        })
    );

    // 4. Start file watcher
    fileWatcher.start();
    context.subscriptions.push({ dispose: () => fileWatcher.dispose() });

    // 5. Auto-start Docker if configured
    dockerManager.ensureRunning().then(() => {
        // Initial sidebar refresh after backend check
        sidebarProvider.refresh();
    });

    // 6. Register disposables
    context.subscriptions.push({ dispose: () => dockerManager.dispose() });
    context.subscriptions.push({ dispose: () => logger.dispose() });

    logger.info('ArchMind extension activated');
}

export function deactivate(): void {
    logger.info('ArchMind extension deactivated');
}
