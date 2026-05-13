export class WorkspacePanel {
  constructor() {
    this.element = document.createElement('div');
    this.element.className = 'panel workspace-panel';

    this.header = document.createElement('div');
    this.header.className = 'panel-header';
    this.header.innerHTML = '<h2>Idea & Code Studio</h2><p>Generate app ideas, inspect code, and launch the sandbox.</p>';

    this.body = document.createElement('div');
    this.body.className = 'panel-body';

    this.promptLabel = document.createElement('label');
    this.promptLabel.textContent = 'Idea prompt';
    this.promptLabel.htmlFor = 'idea-prompt';

    this.promptInput = document.createElement('textarea');
    this.promptInput.id = 'idea-prompt';
    this.promptInput.placeholder = 'Ask Pragyan to generate a small Streamlit app idea or code snippet...';

    this.generateButton = document.createElement('button');
    this.generateButton.type = 'button';
    this.generateButton.className = 'btn btn-primary';
    this.generateButton.textContent = 'Generate code';
    this.generateButton.onclick = () => this.generateCode();

    this.generatedLabel = document.createElement('label');
    this.generatedLabel.textContent = 'Generated code';
    this.generatedLabel.htmlFor = 'generated-code';

    this.generatedCode = document.createElement('textarea');
    this.generatedCode.id = 'generated-code';
    this.generatedCode.readOnly = true;
    this.generatedCode.placeholder = 'Generated code will appear here after you click Generate code.';

    this.validateButton = document.createElement('button');
    this.validateButton.type = 'button';
    this.validateButton.className = 'btn btn-tertiary';
    this.validateButton.textContent = 'Validate code';
    this.validateButton.onclick = () => this.validateCode();
    this.validateButton.disabled = true;

    this.runButton = document.createElement('button');
    this.runButton.type = 'button';
    this.runButton.className = 'btn btn-secondary';
    this.runButton.textContent = 'Run in sandbox';
    this.runButton.onclick = () => this.runSandbox();
    this.runButton.disabled = true;

    this.statusMessage = document.createElement('div');
    this.statusMessage.className = 'panel-status';
    this.statusMessage.textContent = 'No sandbox launched yet.';

    this.diagnosticsHeader = document.createElement('div');
    this.diagnosticsHeader.className = 'validation-header';
    this.diagnosticsHeader.innerHTML = '<h3>Validation diagnostics</h3>';

    this.diagnosticsList = document.createElement('div');
    this.diagnosticsList.className = 'validation-list';

    this.historyHeader = document.createElement('div');
    this.historyHeader.className = 'workspace-history-header';
    this.historyHeader.innerHTML = '<h3>Sandbox history</h3><p>Recent app runs are tracked here for quick access.</p>';

    this.historyList = document.createElement('div');
    this.historyList.className = 'app-history-list';

    this.activeApps = [];

    this.body.appendChild(this.promptLabel);
    this.body.appendChild(this.promptInput);
    this.body.appendChild(this.generateButton);
    this.body.appendChild(this.generatedLabel);
    this.body.appendChild(this.generatedCode);
    this.body.appendChild(this.validateButton);
    this.body.appendChild(this.runButton);
    this.body.appendChild(this.statusMessage);
    this.body.appendChild(this.diagnosticsHeader);
    this.body.appendChild(this.diagnosticsList);
    this.body.appendChild(this.historyHeader);
    this.body.appendChild(this.historyList);

    this.element.appendChild(this.header);
    this.element.appendChild(this.body);
  }

  async generateCode() {
    const prompt = this.promptInput.value.trim();
    if (!prompt) {
      this.setStatus('Enter an idea prompt first.', false);
      return;
    }

    this.setStatus('Generating code...', true);
    this.generateButton.disabled = true;

    try {
      const response = await fetch('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });
      const data = await response.json();
      if (data.status === 'success') {
        this.generatedCode.value = data.code;
        this.generatedRequirements = data.requirements || 'streamlit';
        this.runButton.disabled = false;
        this.setStatus('Code generated. Ready to run.', true);
      } else {
        this.setStatus(data.message || 'Generate failed.', false);
      }
    } catch (error) {
      this.setStatus('Generate request failed.', false);
      console.error(error);
    } finally {
      this.generateButton.disabled = false;
    this.validateButton.disabled = false;
    this.lastValidation = null;
    this.renderDiagnostics([]);
    }
  }

  async runSandbox() {
    const code = this.generatedCode.value.trim();
    if (!code) {
      this.setStatus('Generate code first before running.', false);
      return;
    }

    const validated = await this.validateCode();
    if (!validated) {
      this.setStatus('Validation failed. Fix diagnostics before launching.', false);
      return;
    }

    this.setStatus('Launching sandbox...', true);
    this.runButton.disabled = true;

    try {
      const response = await fetch('/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, requirements: this.generatedRequirements || 'streamlit' }),
      });
      const data = await response.json();
      if (data.status === 'success') {
        const meta = data.meta;
        this.addHistory(meta);
        document.dispatchEvent(new CustomEvent('sandbox-run', { detail: meta }));
        this.setStatus(`Sandbox launched on port ${meta.port}. Preview URL: ${meta.public_url || 'localhost'}.`, true);
      } else {
        this.setStatus(data.message || 'Run failed.', false);
        if (data.diagnostics) {
          this.renderDiagnostics(data.diagnostics);
        }
      }
    } catch (error) {
      this.setStatus('Sandbox launch failed.', false);
      console.error(error);
    } finally {
      this.runButton.disabled = false;
    }
  }

  addHistory(meta) {
    if (!meta || !meta.app_id) return;
    this.activeApps.unshift(meta);

    const card = document.createElement('div');
    card.className = 'app-history-card';

    const titleRow = document.createElement('div');
    titleRow.className = 'app-history-title';
    titleRow.innerHTML = `<strong>${meta.app_id}</strong> · port ${meta.port}`;

    const urlRow = document.createElement('div');
    urlRow.className = 'app-history-url';
    const url = meta.local_url || meta.public_url || `http://localhost:${meta.port}`;
    urlRow.textContent = url;

    const actions = document.createElement('div');
    actions.className = 'app-history-actions';

    const openButton = document.createElement('button');
    openButton.type = 'button';
    openButton.className = 'btn btn-secondary';
    openButton.textContent = 'Open preview';
    openButton.onclick = () => window.open(url, '_blank');

    const stopButton = document.createElement('button');
    stopButton.type = 'button';
    stopButton.className = 'btn btn-primary';
    stopButton.textContent = 'Stop app';
    stopButton.onclick = () => this.stopApp(meta.app_id, card);

    actions.appendChild(openButton);
    actions.appendChild(stopButton);

    card.appendChild(titleRow);
    card.appendChild(urlRow);
    card.appendChild(actions);
    this.historyList.prepend(card);
  }

  async stopApp(appId, card) {
    try {
      const response = await fetch('/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ app_id: appId }),
      });
      const data = await response.json();
      if (data.status === 'success') {
        this.setStatus(`Stopped ${appId}.`, true);
        card.remove();
      } else {
        this.setStatus(data.message || `Failed to stop ${appId}.`, false);
      }
    } catch (error) {
      this.setStatus('Stop request failed.', false);
      console.error(error);
    }
  }

  async validateCode() {
    const code = this.generatedCode.value.trim();
    if (!code) {
      this.setStatus('Generate code first before validation.', false);
      return false;
    }

    this.setStatus('Validating code...', true);
    this.validateButton.disabled = true;
    this.diagnosticsList.innerHTML = '';

    try {
      const response = await fetch('/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, requirements: this.generatedRequirements || 'streamlit' }),
      });
      const data = await response.json();
      if (data.status === 'success') {
        this.setStatus('Code is valid. Ready to run.', true);
        this.renderDiagnostics(data.diagnostics || []);
        this.lastValidation = true;
        return true;
      }

      this.setStatus(data.message || 'Validation failed.', false);
      this.renderDiagnostics(data.diagnostics || []);
      this.lastValidation = false;
      return false;
    } catch (error) {
      this.setStatus('Validation request failed.', false);
      console.error(error);
      this.lastValidation = false;
      return false;
    } finally {
      this.validateButton.disabled = false;
    }
  }

  renderDiagnostics(diagnostics) {
    this.diagnosticsList.innerHTML = '';
    if (!diagnostics || diagnostics.length === 0) {
      const successItem = document.createElement('div');
      successItem.className = 'validation-item success';
      successItem.textContent = 'No validation issues detected.';
      this.diagnosticsList.appendChild(successItem);
      return;
    }

    diagnostics.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'validation-item';
      row.innerHTML = `
        <strong>${item.type}</strong>: ${item.message}
        ${item.details ? `<div class="validation-details">${item.details}</div>` : ''}
        ${item.suggested_fix ? `<div class="validation-fix">${item.suggested_fix}</div>` : ''}
      `;
      this.diagnosticsList.appendChild(row);
    });
  }

  setStatus(message, success) {
    this.statusMessage.textContent = message;
    this.statusMessage.className = `panel-status ${success ? 'success' : 'error'}`;
  }
}
