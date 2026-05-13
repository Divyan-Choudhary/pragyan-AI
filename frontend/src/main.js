// main.js – entry point for the QR Sandbox SPA
import { AppShell } from './components/AppShell.js';

// Wait for DOM ready
document.addEventListener('DOMContentLoaded', async () => {
  const container = document.getElementById('app');
  if (!container) return;

  // Simple health check (optional)
  try {
    const res = await fetch('/health');
    if (!res.ok) console.warn('Backend health check failed');
  } catch (e) { console.warn('Backend unreachable', e); }

  // Render based on path
  if (window.location.pathname === '/mobile') {
    // Add mobile-specific styles
    document.body.style.margin = '0';
    document.body.style.height = '100vh';
    document.body.style.display = 'flex';
    document.body.style.flexDirection = 'column';
    document.body.style.backgroundColor = 'var(--bg)';
    
    const header = document.createElement('header');
    header.className = 'app-header';
    header.style.padding = '1rem';
    header.innerHTML = '<div><h1>Pragyan <span>AI</span></h1><p>Mobile Chat</p></div>';
    
    const chatContainer = document.createElement('div');
    chatContainer.style.flex = '1';
    chatContainer.style.overflow = 'hidden';
    chatContainer.style.position = 'relative';
    
    // Import ChatBox dynamically to keep entry point simple
    import('./components/ChatBox.js').then(({ ChatBox }) => {
      const chatBox = new ChatBox();
      chatBox.element.style.height = '100%';
      chatBox.element.style.border = 'none';
      chatBox.element.style.borderRadius = '0';
      chatContainer.appendChild(chatBox.element);
    });
    
    container.appendChild(header);
    container.appendChild(chatContainer);
  } else {
    // Render the main desktop shell
    const shell = new AppShell();
    container.appendChild(shell.element);
  }
});
