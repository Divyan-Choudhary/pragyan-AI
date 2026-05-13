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

    this.terminalPanel = document.createElement('div');
    this.terminalPanel.className = 'terminal-panel';
    this.terminalPanel.innerHTML = '<div class="terminal-header">Terminal / port info</div><pre class="terminal-output">Sandbox log output will appear here when available.</pre>';

    this.body.appendChild(this.previewGrid);
    this.body.appendChild(this.infoPanel);
    this.body.appendChild(this.openButton);
    this.body.appendChild(this.terminalPanel);

    this.element.appendChild(this.header);
    this.element.appendChild(this.body);

    document.addEventListener('sandbox-run', event => this.updatePreview(event.detail));

    // Auto-fetch QR code once tunnel might be ready
    setTimeout(() => {
      this.showQrCode();
    }, 3000);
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
}
