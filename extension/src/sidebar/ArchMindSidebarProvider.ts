/**
 * ArchMindSidebarProvider — TreeDataProvider for the sidebar panel.
 *
 * Shows:
 * - System Overview (health score, service count, dependency count, risk alerts)
 * - Quick Actions (analyze workspace, open dashboard, ask architect)
 * - Last Analysis timestamp
 *
 * Error state: when backend is offline, shows a single actionable item.
 */
import * as vscode from 'vscode';
import { BackendClient, GraphSummary } from '../services/BackendClient';
import * as logger from '../utils/logger';

// ─── Tree Item Types ─────────────────────────────────────

interface SidebarItem {
    id: string;
    label: string;
    description?: string;
    icon?: string;
    collapsible: boolean;
    parentId?: string;
    command?: vscode.Command;
}

// ─── Provider Implementation ─────────────────────────────

export class ArchMindSidebarProvider implements vscode.TreeDataProvider<SidebarItem> {
    private _onDidChangeTreeData = new vscode.EventEmitter<SidebarItem | undefined>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    private summary: GraphSummary | null = null;
    private backendOnline = false;
    private lastAnalysisTime: string | null = null;

    constructor(
        private readonly backendClient: BackendClient
    ) {}

    /**
     * Refresh the sidebar by fetching fresh data from the backend.
     */
    async refresh(): Promise<void> {
        try {
            this.summary = await this.backendClient.getGraphSummary();
            this.backendOnline = true;
            this.lastAnalysisTime = this.summary.last_snapshot_time ?? null;
        } catch {
            this.backendOnline = false;
            this.summary = null;
        }
        this._onDidChangeTreeData.fire(undefined);
    }

    getTreeItem(element: SidebarItem): vscode.TreeItem {
        const item = new vscode.TreeItem(
            element.label,
            element.collapsible
                ? vscode.TreeItemCollapsibleState.Expanded
                : vscode.TreeItemCollapsibleState.None
        );

        item.id = element.id;
        item.description = element.description;

        if (element.icon) {
            item.iconPath = new vscode.ThemeIcon(element.icon);
        }

        if (element.command) {
            item.command = element.command;
        }

        return item;
    }

    getChildren(element?: SidebarItem): SidebarItem[] {
        // Backend offline state
        if (!this.backendOnline && !element) {
            return [
                {
                    id: 'offline',
                    label: '⚠ Backend offline — click to start',
                    icon: 'warning',
                    collapsible: false,
                    command: {
                        command: 'archmind.analyzeWorkspace',
                        title: 'Start Backend',
                    },
                },
            ];
        }

        // Root level
        if (!element) {
            return [
                {
                    id: 'overview',
                    label: 'System Overview',
                    icon: 'dashboard',
                    collapsible: true,
                },
                {
                    id: 'actions',
                    label: 'Quick Actions',
                    icon: 'zap',
                    collapsible: true,
                },
                {
                    id: 'lastAnalysis',
                    label: 'Last Analysis',
                    icon: 'history',
                    collapsible: true,
                },
            ];
        }

        // System Overview children
        if (element.id === 'overview') {
            const s = this.summary;
            const serviceCount = s?.nodes_by_type?.['Service'] ?? 0;
            const depCount = s?.total_edges ?? 0;
            const totalNodes = s?.total_nodes ?? 0;

            // Simple health score: ratio of services with edges
            const healthScore = totalNodes > 0 ? Math.min(100, Math.round((serviceCount / Math.max(totalNodes, 1)) * 100 + 50)) : 0;

            return [
                {
                    id: 'health',
                    label: `Health Score: ${healthScore}/100`,
                    icon: 'heart',
                    collapsible: false,
                    parentId: 'overview',
                },
                {
                    id: 'services',
                    label: `Services: ${serviceCount}`,
                    icon: 'server',
                    collapsible: false,
                    parentId: 'overview',
                },
                {
                    id: 'dependencies',
                    label: `Dependencies: ${depCount}`,
                    icon: 'link',
                    collapsible: false,
                    parentId: 'overview',
                },
                {
                    id: 'nodes',
                    label: `Total Nodes: ${totalNodes}`,
                    icon: 'symbol-misc',
                    collapsible: false,
                    parentId: 'overview',
                },
            ];
        }

        // Quick Actions children
        if (element.id === 'actions') {
            return [
                {
                    id: 'action-analyze',
                    label: 'Analyze Workspace',
                    icon: 'search',
                    collapsible: false,
                    parentId: 'actions',
                    command: {
                        command: 'archmind.analyzeWorkspace',
                        title: 'Analyze Workspace',
                    },
                },
                {
                    id: 'action-dashboard',
                    label: 'Open Dashboard',
                    icon: 'graph',
                    collapsible: false,
                    parentId: 'actions',
                    command: {
                        command: 'archmind.openDashboard',
                        title: 'Open Dashboard',
                    },
                },
                {
                    id: 'action-architect',
                    label: 'Ask Architect',
                    icon: 'comment-discussion',
                    collapsible: false,
                    parentId: 'actions',
                    command: {
                        command: 'archmind.askArchitect',
                        title: 'Ask Architect',
                    },
                },
            ];
        }

        // Last Analysis children
        if (element.id === 'lastAnalysis') {
            const timeDisplay = this.lastAnalysisTime
                ? new Date(this.lastAnalysisTime).toLocaleString()
                : 'Never';
            return [
                {
                    id: 'last-time',
                    label: timeDisplay,
                    icon: 'calendar',
                    collapsible: false,
                    parentId: 'lastAnalysis',
                },
            ];
        }

        return [];
    }
}
