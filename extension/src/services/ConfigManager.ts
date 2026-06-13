/**
 * ConfigManager — reads extension settings from VS Code configuration.
 * No secrets in code — all via vscode.workspace.getConfiguration.
 */
import * as vscode from 'vscode';

export class ConfigManager {
    private get config(): vscode.WorkspaceConfiguration {
        return vscode.workspace.getConfiguration('archmind');
    }

    get ingestionUrl(): string {
        return this.config.get<string>('backend.ingestionUrl', 'http://localhost:8001');
    }

    get graphUrl(): string {
        return this.config.get<string>('backend.graphUrl', 'http://localhost:8002');
    }

    get dockerAutoStart(): boolean {
        return this.config.get<boolean>('docker.autoStart', true);
    }

    get dockerComposePath(): string {
        return this.config.get<string>('docker.composePath', '');
    }

    get simulationUrl(): string {
        return this.config.get<string>('backend.simulationUrl', 'http://localhost:8003');
    }

    get forecastingUrl(): string {
        return this.config.get<string>('backend.forecastingUrl', 'http://localhost:8004');
    }
}
