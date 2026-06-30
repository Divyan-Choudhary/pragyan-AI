export class SandboxPanel {
  constructor() {
    this.element = document.createElement('div');
    this.element.className = 'panel sandbox-panel';

    this.header = document.createElement('div');
    this.header.className = 'panel-header';
    this.header.innerHTML = '<h2>Sandbox Preview</h2><p>Live app preview and sandbox status.</p>';

    this.body = document.createElement('div');
    this.body.className = 'panel-body sandbox-body';

    this.previewGrid = document.createElement('div');
    this.previewGrid.className = 'sandbox-preview-grid';

    this.previewContainer = document.createElement('div');
    this.previewContainer.className = 'sandbox-preview';
    this.previewPlaceholder = document.createElement('div');
    this.previewPlaceholder.className = 'sandbox-placeholder';
    this.previewPlaceholder.textContent = 'Run an app from the Idea & Code Studio to see live preview here.';

    this.previewFrame = document.createElement('iframe');
    this.previewFrame.className = 'sandbox-frame';
    this.previewFrame.allow = 'clipboard-read clipboard-write';
    this.previewFrame.style.display = 'none';

    this.previewContainer.appendChild(this.previewPlaceholder);
    this.previewContainer.appendChild(this.previewFrame);

    this.qrPanel = document.createElement('div');
    this.qrPanel.className = 'sandbox-qr-panel';

    const qrHeader = document.createElement('div');
    qrHeader.className = 'sandbox-qr-header';
    qrHeader.textContent = 'Mobile QR Tunnel';

    this.qrImage = document.createElement('img');
    this.qrImage.className = 'qr-image';
    this.qrImage.alt = 'Mobile access QR code';
    this.qrImage.style.display = 'none';

    this.qrStatus = document.createElement('div');
    this.qrStatus.className = 'sandbox-qr-status';
    this.qrStatus.textContent = 'Scan from your phone to open Pragyan AI directly.';

    this.qrUrl = document.createElement('div');
    this.qrUrl.className = 'sandbox-qr-url';
    this.qrUrl.textContent = '';

    this.qrButton = document.createElement('button');
    this.qrButton.type = 'button';
    this.qrButton.className = 'btn btn-primary sandbox-qr-btn';
    this.qrButton.textContent = 'Generate mobile QR';
    this.qrButton.onclick = () => this.showQrCode();
    this.qrButton.disabled = true;

    this.qrPanel.appendChild(qrHeader);
    this.qrPanel.appendChild(this.qrImage);
    this.qrPanel.appendChild(this.qrStatus);
    this.qrPanel.appendChild(this.qrUrl);
    this.qrPanel.appendChild(this.qrButton);

    this.previewGrid.appendChild(this.previewContainer);
    this.previewGrid.appendChild(this.qrPanel);

    this.infoPanel = document.createElement('div');
    this.infoPanel.className = 'sandbox-info';
    this.infoPanel.innerHTML = '<div><strong>Sandbox port:</strong> <span class="sandbox-port">-</span></div><div><strong>Public URL:</strong> <span class="sandbox-url">-</span></div><div><strong>Local URL:</strong> <span class="sandbox-local-url">-</span></div>';

    this.openButton = document.createElement('button');
    this.openButton.type = 'button';
    this.openButton.className = 'btn btn-secondary sandbox-open-btn';
    this.openButton.textContent = 'Open in new tab';
    this.openButton.disabled = true;

    this.deployButton = document.createElement('button');
    this.deployButton.type = 'button';
    this.deployButton.className = 'btn btn-primary sandbox-deploy-btn';
    this.deployButton.innerHTML = '<svg width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px; vertical-align: text-bottom;"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg> Deploy to GitHub';
    this.deployButton.disabled = true;
    this.deployButton.style.marginLeft = '10px';
    this.deployButton.onclick = () => this.showDeployModal();

    this.terminalPanel = document.createElement('div');
    this.terminalPanel.className = 'terminal-panel';
    this.terminalPanel.innerHTML = '<div class="terminal-header">Terminal / port info</div><pre class="terminal-output">Sandbox log output will appear here when available.</pre>';

    this.body.appendChild(this.previewGrid);
    this.body.appendChild(this.infoPanel);
    
    const actionsRow = document.createElement('div');
    actionsRow.style.display = 'flex';
    actionsRow.style.marginTop = '10px';
    actionsRow.appendChild(this.openButton);
    actionsRow.appendChild(this.deployButton);
    this.body.appendChild(actionsRow);
    this.body.appendChild(this.terminalPanel);

    this.element.appendChild(this.header);
    this.element.appendChild(this.body);

    document.addEventListener('sandbox-run', event => this.updatePreview(event.detail));

    // Auto-fetch QR code once tunnel might be ready
    setTimeout(() => {
      this.showQrCode();
    }, 3000);

    this._lastPlatformUrl = null;
    setInterval(async () => {
      try {
        const res = await fetch('/system/status');
        const data = await res.json();
        if (data.status === 'ok' && data.platform_url !== this._lastPlatformUrl) {
          this._lastPlatformUrl = data.platform_url;
          this.showQrCode();
        }
      } catch (e) {}
    }, 5000);
  }

  updatePreview(meta) {
    if (!meta) return;
    const url = meta.local_url || meta.public_url || `http://localhost:${meta.port}`;
    const publicUrl = meta.public_url || '-';
    const localUrl = meta.local_url || `http://127.0.0.1:${meta.port}`;

    this.previewFrame.src = url;
    this.previewFrame.style.display = 'block';
    this.previewPlaceholder.style.display = 'none';

    this.element.querySelector('.sandbox-port').textContent = meta.port || '-';
    this.element.querySelector('.sandbox-url').textContent = publicUrl;
    this.element.querySelector('.sandbox-url').title = publicUrl;
    this.element.querySelector('.sandbox-local-url').textContent = localUrl;
    this.openButton.disabled = false;
    this.openButton.onclick = () => window.open(url, '_blank');
    this.deployButton.disabled = false;
    this.currentAppId = meta.app_id || 'main';
    this.qrButton.disabled = false;
    this.qrStatus.textContent = 'Tap Generate mobile QR to scan from your phone.';

    const logLine = `Sandbox started at ${new Date().toLocaleTimeString()} on ${url}`;
    this.element.querySelector('.terminal-output').textContent = logLine;
  }

  async showQrCode() {
    this.qrButton.disabled = true;
    this.qrButton.textContent = 'Generating QR...';
    this.qrStatus.textContent = 'Creating mobile access link...';

    try {
      const response = await fetch('/qr');
      const data = await response.json();
      if (data.status === 'success') {
        this.qrImage.src = data.qr_url + '?t=' + Date.now();
        this.qrImage.style.display = 'block';
        this.qrStatus.textContent = `Scan to open: ${data.access_url}`;
        this.qrUrl.textContent = data.access_url;
      } else {
        this.qrImage.style.display = 'none';
        this.qrStatus.textContent = data.message || 'Unable to generate mobile QR code.';
        this.qrUrl.textContent = '';
      }
    } catch (error) {
      this.qrImage.style.display = 'none';
      this.qrStatus.textContent = 'Mobile QR request failed. Try again.';
      this.qrUrl.textContent = '';
      console.error(error);
    } finally {
      this.qrButton.disabled = false;
      this.qrButton.textContent = 'Generate mobile QR';
    }
  }

  showDeployModal() {
    const token = prompt("Enter your GitHub Personal Access Token (classic or fine-grained with repo access):\n\nYour token is not stored and only used once.");
    if (!token) return;
    const repoName = prompt("Enter the desired repository name (e.g. my-cool-app):");
    if (!repoName) return;

    this.deployButton.disabled = true;
    this.deployButton.textContent = 'Deploying...';

    fetch('/deploy', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        app_id: this.currentAppId || 'main',
        github_token: token,
        repo_name: repoName
      })
    })
    .then(res => res.json())
    .then(data => {
      if (data.status === 'success') {
        alert("Success! App deployed to " + data.repo_url);
        window.open(data.repo_url, '_blank');
      } else {
        alert("Deploy failed: " + data.message);
      }
    })
    .catch(err => alert("Deployment error: " + err))
    .finally(() => {
      this.deployButton.disabled = false;
      this.deployButton.innerHTML = '<svg width="16" height="16" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 5px; vertical-align: text-bottom;"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg> Deploy to GitHub';
    });
  }
}
