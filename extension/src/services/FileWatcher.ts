/**
 * FileWatcher — watches workspace for file changes.
 *
 * Phase 1: Registers the watcher but does NOT auto-trigger ingestion.
 * Auto-ingestion on save is deferred to Phase 4.
 */
import * as vscode from 'vscode';
import * as logger from '../utils/logger';

export class FileWatcher {
    private watcher: vscode.FileSystemWatcher | undefined;

    /**
     * Start watching the workspace for file changes.
     * In Phase 1 this only logs — no auto-ingestion.
     */
    start(): void {
        this.watcher = vscode.workspace.createFileSystemWatcher('**/*');

        this.watcher.onDidChange((uri) => {
            logger.debug(`File changed: ${uri.fsPath}`);
            // Phase 4: trigger debounced incremental ingestion
        });

        this.watcher.onDidCreate((uri) => {
            logger.debug(`File created: ${uri.fsPath}`);
        });

        this.watcher.onDidDelete((uri) => {
            logger.debug(`File deleted: ${uri.fsPath}`);
        });

        logger.info('File watcher started (auto-ingestion deferred to Phase 4)');
    }

    dispose(): void {
        this.watcher?.dispose();
    }
}
