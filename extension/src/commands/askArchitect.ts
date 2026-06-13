import * as vscode from 'vscode';
import { SynthesisClient } from '../api/synthesisClient';

export function registerAskArchitectCommand(
    context: vscode.ExtensionContext
): void {
    const synthesisClient = new SynthesisClient();

    const command = vscode.commands.registerCommand(
        'archmind.askArchitect',
        async () => {
            const question = await vscode.window.showInputBox({
                prompt: 'Ask the AI Architect a question about your workspace',
                placeHolder: 'e.g., Which service is the biggest bottleneck?'
            });

            if (!question) {
                return;
            }

            vscode.window.withProgress(
                {
                    location: vscode.ProgressLocation.Notification,
                    title: 'ArchMind: Synthesizing answer...',
                    cancellable: false
                },
                async (progress) => {
                    try {
                        const response = await synthesisClient.chat(question);

                        if (response.error) {
                            vscode.window.showErrorMessage(`ArchMind Error: ${response.error}`);
                            return;
                        }

                        // For Step 8, display response in a new document window
                        const content = `# ArchMind Architect Answer\n\n` +
                            `**Question:** ${question}\n\n` +
                            `**Answer:**\n${response.answer}\n\n` +
                            `---\n` +
                            `*Confidence:* ${response.confidence_label} (${(response.confidence * 100).toFixed(0)}%)\n` +
                            `*Sources Used:* ${response.sources_used.join(', ')}\n` +
                            `*Time:* ${response.processing_time_ms}ms\n\n` +
                            `**Citations:**\n` +
                            response.citations.map(c => `- [${c.source}] ${c.reference} (Score: ${c.confidence_score})`).join('\n');

                        const doc = await vscode.workspace.openTextDocument({
                            content: content,
                            language: 'markdown'
                        });
                        
                        await vscode.window.showTextDocument(doc, vscode.ViewColumn.Beside);

                    } catch (error: any) {
                        vscode.window.showErrorMessage(error.message);
                    }
                }
            );
        }
    );

    context.subscriptions.push(command);
}
