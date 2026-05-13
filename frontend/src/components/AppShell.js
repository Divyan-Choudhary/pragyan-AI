import { ChatBox } from './ChatBox.js';
import { WorkspacePanel } from './WorkspacePanel.js';
import { SandboxPanel } from './SandboxPanel.js';

export class AppShell {
  constructor() {
    this.element = document.createElement('div');
    this.element.className = 'app-shell';

    // Top Header
    this.header = document.createElement('header');
    this.header.className = 'app-header';
    this.header.innerHTML = '<div><h1>Pragyan <span>AI</span></h1><p>Idea generation, sandbox preview, and chat control.</p></div>';

    // Main layout container
    this.mainGrid = document.createElement('div');
    this.mainGrid.className = 'main-grid';

    // Left Panel: Idea generation and code studio
    this.leftPanel = new WorkspacePanel();

    // Center Panel: Sandbox live preview and terminal
    this.centerPanel = new SandboxPanel();

    // Right Panel: Chat interface
    this.rightPanel = document.createElement('div');
    this.rightPanel.className = 'panel chat-panel';
    this.chatBox = new ChatBox();
    this.rightPanel.appendChild(this.chatBox.element);

    this.mainGrid.appendChild(this.leftPanel.element);
    this.mainGrid.appendChild(this.centerPanel.element);
    this.mainGrid.appendChild(this.rightPanel);

    this.element.appendChild(this.header);
    this.element.appendChild(this.mainGrid);
  }
}
