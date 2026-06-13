/**
 * Command: ArchMind: Analyze Workspace
 * Triggers full workspace ingestion via the backend.
 */
import * as vscode from 'vscode';
import { BackendClient } from '../services/BackendClient';
import { toWSL2Path } from '../utils/pathConverter';
import { handleError } from '../utils/errorHandler';
import * as logger from '../utils/logger';

export function registerAnalyzeWorkspaceCommand(
    context: vscode.ExtensionContext,
    backendClient: BackendClient,
    onComplete: () => void
): void {
    const command = vscode.commands.registerCommand(
        'archmind.analyzeWorkspace',
        async () => {
            const workspaceFolders = vscode.workspace.workspaceFolders;
            if (!workspaceFolders || workspaceFolders.length === 0) {
                vscode.window.showWarningMessage(
                    'ArchMind: No workspace folder open. Open a project first.'
                );
                return;
            }

            const workspacePath = workspaceFolders[0].uri.fsPath;
            const wsl2Path = toWSL2Path(workspacePath);

            logger.info(`Analyzing workspace: ${workspacePath} → ${wsl2Path}`);

            await vscode.window.withProgress(
                {
                    location: vscode.ProgressLocation.Notification,
                    title: 'ArchMind: Analyzing Workspace',
                    cancellable: false,
                },
                async (progress) => {
                    try {
                        progress.report({ message: 'Ingesting workspace files...' });

                        const result = await backendClient.ingest(wsl2Path);

                        const message = [
                            `✅ Analysis complete!`,
                            `Services: ${result.services_found}`,
                            `Dependencies: ${result.edges_found}`,
                            `Files parsed: ${result.files_parsed}`,
                        ].join(' | ');

                        vscode.window.showInformationMessage(message);
                        logger.info(message);

                        if (result.errors.length > 0) {
                            logger.warn(`Ingestion errors: ${result.errors.join(', ')}`);
                        }

                        // Refresh sidebar and dashboard
                        onComplete();
                    } catch (err) {
                        await handleError(err, 'Failed to analyze workspace');
                    }
                }
            );
        }
    );

    context.subscriptions.push(command);
}
