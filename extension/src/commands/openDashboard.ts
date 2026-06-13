/**
 * Command: ArchMind: Open Dashboard
 * Opens the webview dashboard panel.
 */
import * as vscode from 'vscode';
import { WebviewPanel } from '../webview/WebviewPanel';
import { BackendClient } from '../services/BackendClient';

export function registerOpenDashboardCommand(
    context: vscode.ExtensionContext,
    backendClient: BackendClient
): void {
    const command = vscode.commands.registerCommand(
        'archmind.openDashboard',
        () => {
            WebviewPanel.createOrShow(context, backendClient);
        }
    );

    context.subscriptions.push(command);

    // Also register showServiceGraph as an alias
    const showGraphCommand = vscode.commands.registerCommand(
        'archmind.showServiceGraph',
        () => {
            WebviewPanel.createOrShow(context, backendClient);
        }
    );

    context.subscriptions.push(showGraphCommand);
}
