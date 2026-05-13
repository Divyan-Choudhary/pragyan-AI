import React, { useEffect, useState } from 'react';

type Diagnostic = {
  type: string;
  message: string;
  details?: string;
  suggested_fix?: string;
  auto_fixed?: boolean;
};

type AppHistoryItem = {
  app_id: string;
  port?: number;
  public_url?: string;
  local_url?: string;
  status?: string;
  created_at?: string;
  prompt?: string;
};

type ApiResponse = {
  status: string;
  message?: string;
  diagnostics?: Diagnostic[];
  requirements?: string;
  code?: string;
  meta?: AppHistoryItem;
  history?: AppHistoryItem[];
  deleted_runs?: string[];
  log?: string;
};

const initialStatus = {
  message: 'No sandbox launched yet.',
  success: true,
};

export default function WorkspacePanel() {
  const [prompt, setPrompt] = useState('');
  const [generatedCode, setGeneratedCode] = useState('');
  const [generatedRequirements, setGeneratedRequirements] = useState('streamlit');
  const [diagnostics, setDiagnostics] = useState<Diagnostic[]>([]);
  const [history, setHistory] = useState<AppHistoryItem[]>([]);
  const [status, setStatus] = useState(initialStatus);
  const [isLoading, setIsLoading] = useState(false);
  const [lastValidation, setLastValidation] = useState<boolean | null>(null);
  const [logModalAppId, setLogModalAppId] = useState<string | null>(null);
  const [logText, setLogText] = useState('');
  const [isLogLoading, setIsLogLoading] = useState(false);

  useEffect(() => {
    fetchHistory();
  }, []);

  async function fetchJson<T>(path: string, init: RequestInit) {
    const response = await fetch(path, init);
    const data = (await response.json()) as T;
    return data;
  }

  async function fetchHistory() {
    try {
      const data = await fetchJson<ApiResponse>('/history?status=running', {
        method: 'GET',
      });
      if (data.status === 'success' && data.history) {
        setHistory(data.history);
      }
    } catch (error) {
      console.error('History load failed.', error);
    }
  }

  async function generateCode() {
    if (!prompt.trim()) {
      return setStatus({ message: 'Enter an idea prompt first.', success: false });
    }

    setIsLoading(true);
    setStatus({ message: 'Generating code...', success: true });

    try {
      const data = await fetchJson<ApiResponse>('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });

      if (data.status === 'success' && data.code) {
        setGeneratedCode(data.code);
        setGeneratedRequirements(data.requirements ?? 'streamlit');
        setStatus({ message: 'Code generated. Ready to run.', success: true });
        setDiagnostics(data.diagnostics ?? []);
        setLastValidation(null);
      } else {
        setStatus({ message: data.message ?? 'Generate failed.', success: false });
        setDiagnostics(data.diagnostics ?? []);
      }
    } catch (error) {
      console.error(error);
      setStatus({ message: 'Generate request failed.', success: false });
    } finally {
      setIsLoading(false);
    }
  }

  async function validateCode() {
    if (!generatedCode.trim()) {
      setStatus({ message: 'Generate code first before validation.', success: false });
      return false;
    }

    setIsLoading(true);
    setStatus({ message: 'Validating code...', success: true });
    setDiagnostics([]);

    try {
      const data = await fetchJson<ApiResponse>('/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: generatedCode, requirements: generatedRequirements }),
      });

      if (data.status === 'success') {
        setStatus({ message: 'Code is valid. Ready to run.', success: true });
        setDiagnostics(data.diagnostics ?? []);
        setLastValidation(true);
        setGeneratedRequirements(data.requirements ?? generatedRequirements);
        return true;
      }

      setGeneratedRequirements(data.requirements ?? generatedRequirements);
      setStatus({ message: data.message ?? 'Validation failed.', success: false });
      setDiagnostics(data.diagnostics ?? []);
      setLastValidation(false);
      return false;
    } catch (error) {
      console.error(error);
      setStatus({ message: 'Validation request failed.', success: false });
      setLastValidation(false);
      return false;
    } finally {
      setIsLoading(false);
    }
  }

  async function runSandbox() {
    if (!generatedCode.trim()) {
      setStatus({ message: 'Generate code first before running.', success: false });
      return;
    }

    const valid = lastValidation === true ? true : await validateCode();
    if (!valid) {
      setStatus({ message: 'Validation failed. Fix diagnostics before launching.', success: false });
      return;
    }

    setIsLoading(true);
    setStatus({ message: 'Running pipeline: Bug Prevention → Dependency → Execution → Debugging → Verification', success: true });

    try {
      const data = await fetchJson<ApiResponse>('/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: generatedCode, requirements: generatedRequirements, prompt: prompt.trim() || null }),
      });

      if (data.status === 'success' && data.meta) {
        const url = data.meta.public_url ?? data.meta.local_url ?? `http://localhost:${data.meta.port}`;
        setStatus({
          message: `✓ Sandbox running! Click below to open.`,
          success: true,
        });
        setHistory((prev) => [data.meta!, ...prev]);
      } else {
        const errorMsg = data.message ?? 'Run failed.';
        setStatus({ message: `Error: ${errorMsg}`, success: false });
        setDiagnostics(data.diagnostics ?? []);
        console.error('Launch error:', data);
      }
    } catch (error) {
      console.error('Launch exception:', error);
      setStatus({ message: `Launch error: ${error instanceof Error ? error.message : 'Unknown error'}`, success: false });
    } finally {
      setIsLoading(false);
    }
  }

  async function stopApp(appId: string) {
    try {
      const data = await fetchJson<ApiResponse>('/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ app_id: appId }),
      });

      if (data.status === 'success') {
        setStatus({ message: `Stopped ${appId}.`, success: true });
        fetchHistory();
      } else {
        setStatus({ message: data.message ?? `Failed to stop ${appId}.`, success: false });
      }
    } catch (error) {
      console.error(error);
      setStatus({ message: 'Stop request failed.', success: false });
    }
  }

  async function deleteApp(appId: string) {
    if (!window.confirm(`Delete sandbox ${appId}? This will stop and remove the running app.`)) {
      return;
    }

    try {
      const response = await fetch(`/apps/${appId}`, {
        method: 'DELETE',
      });
      const data = (await response.json()) as ApiResponse;
      if (data.status === 'success') {
        setStatus({ message: `Deleted sandbox ${appId}.`, success: true });
        setHistory((prev) => prev.filter((item) => item.app_id !== appId));
      } else {
        setStatus({ message: data.message ?? `Failed to delete ${appId}.`, success: false });
      }
    } catch (error) {
      console.error(error);
      setStatus({ message: 'Delete request failed.', success: false });
    }
  }

  async function fetchAppLogs(appId: string) {
    setIsLogLoading(true);
    setLogModalAppId(appId);
    try {
      const response = await fetch(`/app-logs/${appId}`);
      const data = (await response.json()) as ApiResponse & { log?: string };
      if (data.status === 'success') {
        setLogText(data.log ?? '[no logs available]');
      } else {
        setLogText(data.message ?? 'Unable to fetch logs.');
      }
    } catch (error) {
      console.error('Failed to load logs:', error);
      setLogText('Failed to load logs.');
    } finally {
      setIsLogLoading(false);
    }
  }

  async function cleanupStaleSandboxes() {
    setIsLoading(true);
    try {
      const response = await fetch('/cleanup?age_hours=24', {
        method: 'POST',
      });
      const data = (await response.json()) as ApiResponse;
      if (data.status === 'success') {
        setStatus({ message: `Cleanup completed. Removed ${data.deleted_runs?.length ?? 0} runs.`, success: true });
        fetchHistory();
      } else {
        setStatus({ message: data.message ?? 'Cleanup failed.', success: false });
      }
    } catch (error) {
      console.error(error);
      setStatus({ message: 'Cleanup request failed.', success: false });
    } finally {
      setIsLoading(false);
    }
  }

  const renderDiagnostics = () => {
    if (diagnostics.length === 0) {
      return (
        <div className="validation-item success">
          No validation issues detected.
        </div>
      );
    }

    return diagnostics.map((item, index) => (
      <div key={`${item.type}-${index}`} className="validation-item">
        <strong>{item.type}</strong>: {item.message}
        {item.details && <div className="validation-details">{item.details}</div>}
        {item.suggested_fix && <div className="validation-fix">{item.suggested_fix}</div>}
      </div>
    ));
  };

  return (
    <section className="panel workspace-panel">
      <div className="panel-header">
        <h2>Idea & Code Studio</h2>
        <p>Generate app ideas, inspect code, and launch the sandbox.</p>
      </div>

      <div className="panel-body">
        <label htmlFor="idea-prompt">Idea prompt</label>
        <textarea
          id="idea-prompt"
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          placeholder="Ask Pragyan to generate a small Streamlit app idea or code snippet..."
        />

        <div className="workspace-controls">
          <button
            type="button"
            className="btn btn-primary"
            onClick={generateCode}
            disabled={isLoading}
          >
            Generate code
          </button>
          <button
            type="button"
            className="btn btn-tertiary"
            onClick={validateCode}
            disabled={isLoading || !generatedCode.trim()}
          >
            Validate code
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={runSandbox}
            disabled={isLoading || !generatedCode.trim()}
          >
            Run in sandbox
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={fetchHistory}
            disabled={isLoading}
          >
            Refresh history
          </button>
          <button
            type="button"
            className="btn btn-tertiary"
            onClick={cleanupStaleSandboxes}
            disabled={isLoading}
          >
            Cleanup stale sandboxes
          </button>
        </div>

        <label htmlFor="generated-code">Generated code</label>
        <textarea
          id="generated-code"
          value={generatedCode}
          readOnly
          placeholder="Generated code will appear here after you click Generate code."
        />

        <div className={`panel-status ${status.success ? 'success' : 'error'}`}>
          {status.message}
          {isLoading && (
            <div className="loading-progress">
              <div className="progress-bar indeterminate">
                <div className="progress-fill"></div>
              </div>
              <div className="progress-text">Processing... This may take a few minutes</div>
            </div>
          )}
        </div>

        <div className="validation-header">
          <h3>Validation diagnostics</h3>
        </div>
        <div className="validation-list">{renderDiagnostics()}</div>

        <div className="workspace-history-header">
          <h3>Running sandbox apps</h3>
          <p>Only active sandboxes are shown here. Use delete to remove a running app.</p>
        </div>
        <div className="app-history-list">
          {history.length === 0 ? (
            <div className="sandbox-placeholder">No recent runs yet.</div>
          ) : (
            history.map((meta) => {
              const url = meta.local_url ?? meta.public_url ?? (meta.port ? `http://localhost:${meta.port}` : 'Unknown URL');
              const isRunning = meta.status === 'running';
              return (
                <div key={meta.app_id ?? url} className={`app-history-card ${isRunning ? 'running' : 'stopped'}`}>
                  <div className="app-history-title">
                    <span className={`status-dot ${isRunning ? 'live' : ''}`}></span>
                    <strong>{meta.app_id || 'Unknown sandbox'}</strong>
                    <span className="app-history-port">· port {meta.port ?? 'N/A'}</span>
                  </div>
                  {meta.prompt ? (
                    <div className="app-history-prompt">{meta.prompt}</div>
                  ) : (
                    <div className="app-history-prompt placeholder">Running sandbox</div>
                  )}
                  <div className="app-history-url">{url}</div>
                  <div className="app-history-meta">
                    {meta.created_at && (
                      <span>Started {new Date(meta.created_at).toLocaleString()}</span>
                    )}
                  </div>
                  <div className="app-history-actions">
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => window.open(url, '_blank')}
                    >
                      {isRunning ? '▶ Open App' : 'Open'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => stopApp(meta.app_id)}
                      disabled={!isRunning}
                    >
                      Stop
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => fetchAppLogs(meta.app_id)}
                    >
                      View logs
                    </button>
                    <button
                      type="button"
                      className="btn btn-tertiary"
                      onClick={() => deleteApp(meta.app_id)}
                    >
                      Delete
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {logModalAppId && (
          <div className="log-modal-overlay" onClick={() => setLogModalAppId(null)}>
            <div className="log-modal" onClick={(e) => e.stopPropagation()}>
              <button
                type="button"
                className="log-modal-close"
                onClick={() => setLogModalAppId(null)}
              >
                ✕
              </button>
              <div className="log-modal-header">
                <h3>Logs for {logModalAppId}</h3>
              </div>
              <div className="log-modal-body">
                {isLogLoading ? (
                  <p>Loading logs…</p>
                ) : (
                  <pre>{logText}</pre>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
