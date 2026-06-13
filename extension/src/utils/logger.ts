/**
 * ArchMind Logger — centralized logging via VS Code OutputChannel.
 */
import * as vscode from 'vscode';

let outputChannel: vscode.OutputChannel | undefined;

function getChannel(): vscode.OutputChannel {
    if (!outputChannel) {
        outputChannel = vscode.window.createOutputChannel('ArchMind');
    }
    return outputChannel;
}

function timestamp(): string {
    return new Date().toISOString();
}

export function info(message: string): void {
    getChannel().appendLine(`[${timestamp()}] [INFO] ${message}`);
}

export function warn(message: string): void {
    getChannel().appendLine(`[${timestamp()}] [WARN] ${message}`);
}

export function error(message: string): void {
    getChannel().appendLine(`[${timestamp()}] [ERROR] ${message}`);
}

export function debug(message: string): void {
    getChannel().appendLine(`[${timestamp()}] [DEBUG] ${message}`);
}

export function show(): void {
    getChannel().show(true);
}

export function dispose(): void {
    outputChannel?.dispose();
    outputChannel = undefined;
}
