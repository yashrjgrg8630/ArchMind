/**
 * Command: ArchMind: Simulate Failure
 * Phase 1 stub — will be fully implemented in Phase 3 with Simulation Agent.
 */
import * as vscode from 'vscode';

export function registerSimulateFailureCommand(
    context: vscode.ExtensionContext
): void {
    const command = vscode.commands.registerCommand(
        'archmind.simulateFailure',
        async () => {
            vscode.window.showInformationMessage(
                'ArchMind: Failure simulation will be available in Phase 3. ' +
                'Use "Open Dashboard" to explore your architecture graph now.'
            );
        }
    );

    context.subscriptions.push(command);
}
