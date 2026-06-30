var __awaiter = (this && this.__awaiter) || function (thisArg, _arguments, P, generator) {
    function adopt(value) { return value instanceof P ? value : new P(function (resolve) { resolve(value); }); }
    return new (P || (P = Promise))(function (resolve, reject) {
        function fulfilled(value) { try { step(generator.next(value)); } catch (e) { reject(e); } }
        function rejected(value) { try { step(generator["throw"](value)); } catch (e) { reject(e); } }
        function step(result) { result.done ? resolve(result.value) : adopt(result.value).then(fulfilled, rejected); }
        step((generator = generator.apply(thisArg, _arguments || [])).next());
    });
};
var __generator = (this && this.__generator) || function (thisArg, body) {
    var _ = { label: 0, sent: function() { if (t[0] & 1) throw t[1]; return t[1]; }, trys: [], ops: [] }, f, y, t, g = Object.create((typeof Iterator === "function" ? Iterator : Object).prototype);
    return g.next = verb(0), g["throw"] = verb(1), g["return"] = verb(2), typeof Symbol === "function" && (g[Symbol.iterator] = function() { return this; }), g;
    function verb(n) { return function (v) { return step([n, v]); }; }
    function step(op) {
        if (f) throw new TypeError("Generator is already executing.");
        while (g && (g = 0, op[0] && (_ = 0)), _) try {
            if (f = 1, y && (t = op[0] & 2 ? y["return"] : op[0] ? y["throw"] || ((t = y["return"]) && t.call(y), 0) : y.next) && !(t = t.call(y, op[1])).done) return t;
            if (y = 0, t) op = [op[0] & 2, t.value];
            switch (op[0]) {
                case 0: case 1: t = op; break;
                case 4: _.label++; return { value: op[1], done: false };
                case 5: _.label++; y = op[1]; op = [0]; continue;
                case 7: op = _.ops.pop(); _.trys.pop(); continue;
                default:
                    if (!(t = _.trys, t = t.length > 0 && t[t.length - 1]) && (op[0] === 6 || op[0] === 2)) { _ = 0; continue; }
                    if (op[0] === 3 && (!t || (op[1] > t[0] && op[1] < t[3]))) { _.label = op[1]; break; }
                    if (op[0] === 6 && _.label < t[1]) { _.label = t[1]; t = op; break; }
                    if (t && _.label < t[2]) { _.label = t[2]; _.ops.push(op); break; }
                    if (t[2]) _.ops.pop();
                    _.trys.pop(); continue;
            }
            op = body.call(thisArg, _);
        } catch (e) { op = [6, e]; y = 0; } finally { f = t = 0; }
        if (op[0] & 5) throw op[1]; return { value: op[0] ? op[1] : void 0, done: true };
    }
};
var __spreadArray = (this && this.__spreadArray) || function (to, from, pack) {
    if (pack || arguments.length === 2) for (var i = 0, l = from.length, ar; i < l; i++) {
        if (ar || !(i in from)) {
            if (!ar) ar = Array.prototype.slice.call(from, 0, i);
            ar[i] = from[i];
        }
    }
    return to.concat(ar || Array.prototype.slice.call(from));
};
import React, { useEffect, useState } from 'react';
var initialStatus = {
    message: 'No sandbox launched yet.',
    success: true,
};
export default function WorkspacePanel() {
    var _a = useState(''), prompt = _a[0], setPrompt = _a[1];
    var _b = useState(''), generatedCode = _b[0], setGeneratedCode = _b[1];
    var _c = useState('streamlit'), generatedRequirements = _c[0], setGeneratedRequirements = _c[1];
    var _d = useState([]), diagnostics = _d[0], setDiagnostics = _d[1];
    var _e = useState([]), history = _e[0], setHistory = _e[1];
    var _f = useState(initialStatus), status = _f[0], setStatus = _f[1];
    var _g = useState(false), isLoading = _g[0], setIsLoading = _g[1];
    var _h = useState(null), lastValidation = _h[0], setLastValidation = _h[1];
    var _j = useState(null), logModalAppId = _j[0], setLogModalAppId = _j[1];
    var _k = useState(''), logText = _k[0], setLogText = _k[1];
    var _l = useState(false), isLogLoading = _l[0], setIsLogLoading = _l[1];
    useEffect(function () {
        fetchHistory();
    }, []);
    function fetchJson(path, init) {
        return __awaiter(this, void 0, void 0, function () {
            var response, data;
            return __generator(this, function (_a) {
                switch (_a.label) {
                    case 0: return [4 /*yield*/, fetch(path, init)];
                    case 1:
                        response = _a.sent();
                        return [4 /*yield*/, response.json()];
                    case 2:
                        data = (_a.sent());
                        return [2 /*return*/, data];
                }
            });
        });
    }
    function fetchHistory() {
        return __awaiter(this, void 0, void 0, function () {
            var data, error_1;
            return __generator(this, function (_a) {
                switch (_a.label) {
                    case 0:
                        _a.trys.push([0, 2, , 3]);
                        return [4 /*yield*/, fetchJson('/history?status=running', {
                                method: 'GET',
                            })];
                    case 1:
                        data = _a.sent();
                        if (data.status === 'success' && data.history) {
                            setHistory(data.history);
                        }
                        return [3 /*break*/, 3];
                    case 2:
                        error_1 = _a.sent();
                        console.error('History load failed.', error_1);
                        return [3 /*break*/, 3];
                    case 3: return [2 /*return*/];
                }
            });
        });
    }
    function generateCode() {
        return __awaiter(this, void 0, void 0, function () {
            var data, error_2;
            var _a, _b, _c, _d;
            return __generator(this, function (_e) {
                switch (_e.label) {
                    case 0:
                        if (!prompt.trim()) {
                            return [2 /*return*/, setStatus({ message: 'Enter an idea prompt first.', success: false })];
                        }
                        setIsLoading(true);
                        setStatus({ message: 'Generating code...', success: true });
                        _e.label = 1;
                    case 1:
                        _e.trys.push([1, 3, 4, 5]);
                        return [4 /*yield*/, fetchJson('/generate', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ prompt: prompt }),
                            })];
                    case 2:
                        data = _e.sent();
                        if (data.status === 'success' && data.code) {
                            setGeneratedCode(data.code);
                            setGeneratedRequirements((_a = data.requirements) !== null && _a !== void 0 ? _a : 'streamlit');
                            setStatus({ message: 'Code generated. Ready to run.', success: true });
                            setDiagnostics((_b = data.diagnostics) !== null && _b !== void 0 ? _b : []);
                            setLastValidation(null);
                        }
                        else {
                            setStatus({ message: (_c = data.message) !== null && _c !== void 0 ? _c : 'Generate failed.', success: false });
                            setDiagnostics((_d = data.diagnostics) !== null && _d !== void 0 ? _d : []);
                        }
                        return [3 /*break*/, 5];
                    case 3:
                        error_2 = _e.sent();
                        console.error(error_2);
                        setStatus({ message: 'Generate request failed.', success: false });
                        return [3 /*break*/, 5];
                    case 4:
                        setIsLoading(false);
                        return [7 /*endfinally*/];
                    case 5: return [2 /*return*/];
                }
            });
        });
    }
    function validateCode() {
        return __awaiter(this, void 0, void 0, function () {
            var data, error_3;
            var _a, _b, _c, _d, _e;
            return __generator(this, function (_f) {
                switch (_f.label) {
                    case 0:
                        if (!generatedCode.trim()) {
                            setStatus({ message: 'Generate code first before validation.', success: false });
                            return [2 /*return*/, false];
                        }
                        setIsLoading(true);
                        setStatus({ message: 'Validating code...', success: true });
                        setDiagnostics([]);
                        _f.label = 1;
                    case 1:
                        _f.trys.push([1, 3, 4, 5]);
                        return [4 /*yield*/, fetchJson('/validate', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ code: generatedCode, requirements: generatedRequirements }),
                            })];
                    case 2:
                        data = _f.sent();
                        if (data.status === 'success') {
                            setStatus({ message: 'Code is valid. Ready to run.', success: true });
                            setDiagnostics((_a = data.diagnostics) !== null && _a !== void 0 ? _a : []);
                            setLastValidation(true);
                            setGeneratedRequirements((_b = data.requirements) !== null && _b !== void 0 ? _b : generatedRequirements);
                            return [2 /*return*/, true];
                        }
                        setGeneratedRequirements((_c = data.requirements) !== null && _c !== void 0 ? _c : generatedRequirements);
                        setStatus({ message: (_d = data.message) !== null && _d !== void 0 ? _d : 'Validation failed.', success: false });
                        setDiagnostics((_e = data.diagnostics) !== null && _e !== void 0 ? _e : []);
                        setLastValidation(false);
                        return [2 /*return*/, false];
                    case 3:
                        error_3 = _f.sent();
                        console.error(error_3);
                        setStatus({ message: 'Validation request failed.', success: false });
                        setLastValidation(false);
                        return [2 /*return*/, false];
                    case 4:
                        setIsLoading(false);
                        return [7 /*endfinally*/];
                    case 5: return [2 /*return*/];
                }
            });
        });
    }
    function runSandbox() {
        return __awaiter(this, void 0, void 0, function () {
            var valid, _a, data_1, url, errorMsg, error_4;
            var _b, _c, _d, _e;
            return __generator(this, function (_f) {
                switch (_f.label) {
                    case 0:
                        if (!generatedCode.trim()) {
                            setStatus({ message: 'Generate code first before running.', success: false });
                            return [2 /*return*/];
                        }
                        if (!(lastValidation === true)) return [3 /*break*/, 1];
                        _a = true;
                        return [3 /*break*/, 3];
                    case 1: return [4 /*yield*/, validateCode()];
                    case 2:
                        _a = _f.sent();
                        _f.label = 3;
                    case 3:
                        valid = _a;
                        if (!valid) {
                            setStatus({ message: 'Validation failed. Fix diagnostics before launching.', success: false });
                            return [2 /*return*/];
                        }
                        setIsLoading(true);
                        setStatus({ message: 'Running pipeline: Bug Prevention → Dependency → Execution → Debugging → Verification', success: true });
                        _f.label = 4;
                    case 4:
                        _f.trys.push([4, 6, 7, 8]);
                        return [4 /*yield*/, fetchJson('/run', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ code: generatedCode, requirements: generatedRequirements, prompt: prompt.trim() || null }),
                            })];
                    case 5:
                        data_1 = _f.sent();
                        if (data_1.status === 'success' && data_1.meta) {
                            url = (_c = (_b = data_1.meta.public_url) !== null && _b !== void 0 ? _b : data_1.meta.local_url) !== null && _c !== void 0 ? _c : "http://localhost:".concat(data_1.meta.port);
                            setStatus({
                                message: "\u2713 Sandbox running! Click below to open.",
                                success: true,
                            });
                            setHistory(function (prev) { return __spreadArray([data_1.meta], prev, true); });
                        }
                        else {
                            errorMsg = (_d = data_1.message) !== null && _d !== void 0 ? _d : 'Run failed.';
                            setStatus({ message: "Error: ".concat(errorMsg), success: false });
                            setDiagnostics((_e = data_1.diagnostics) !== null && _e !== void 0 ? _e : []);
                            console.error('Launch error:', data_1);
                        }
                        return [3 /*break*/, 8];
                    case 6:
                        error_4 = _f.sent();
                        console.error('Launch exception:', error_4);
                        setStatus({ message: "Launch error: ".concat(error_4 instanceof Error ? error_4.message : 'Unknown error'), success: false });
                        return [3 /*break*/, 8];
                    case 7:
                        setIsLoading(false);
                        return [7 /*endfinally*/];
                    case 8: return [2 /*return*/];
                }
            });
        });
    }
    function stopApp(appId) {
        return __awaiter(this, void 0, void 0, function () {
            var data, error_5;
            var _a;
            return __generator(this, function (_b) {
                switch (_b.label) {
                    case 0:
                        _b.trys.push([0, 2, , 3]);
                        return [4 /*yield*/, fetchJson('/stop', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ app_id: appId }),
                            })];
                    case 1:
                        data = _b.sent();
                        if (data.status === 'success') {
                            setStatus({ message: "Stopped ".concat(appId, "."), success: true });
                            fetchHistory();
                        }
                        else {
                            setStatus({ message: (_a = data.message) !== null && _a !== void 0 ? _a : "Failed to stop ".concat(appId, "."), success: false });
                        }
                        return [3 /*break*/, 3];
                    case 2:
                        error_5 = _b.sent();
                        console.error(error_5);
                        setStatus({ message: 'Stop request failed.', success: false });
                        return [3 /*break*/, 3];
                    case 3: return [2 /*return*/];
                }
            });
        });
    }
    function deleteApp(appId) {
        return __awaiter(this, void 0, void 0, function () {
            var response, data, error_6;
            var _a;
            return __generator(this, function (_b) {
                switch (_b.label) {
                    case 0:
                        if (!window.confirm("Delete sandbox ".concat(appId, "? This will stop and remove the running app."))) {
                            return [2 /*return*/];
                        }
                        _b.label = 1;
                    case 1:
                        _b.trys.push([1, 4, , 5]);
                        return [4 /*yield*/, fetch("/apps/".concat(appId), {
                                method: 'DELETE',
                            })];
                    case 2:
                        response = _b.sent();
                        return [4 /*yield*/, response.json()];
                    case 3:
                        data = (_b.sent());
                        if (data.status === 'success') {
                            setStatus({ message: "Deleted sandbox ".concat(appId, "."), success: true });
                            setHistory(function (prev) { return prev.filter(function (item) { return item.app_id !== appId; }); });
                        }
                        else {
                            setStatus({ message: (_a = data.message) !== null && _a !== void 0 ? _a : "Failed to delete ".concat(appId, "."), success: false });
                        }
                        return [3 /*break*/, 5];
                    case 4:
                        error_6 = _b.sent();
                        console.error(error_6);
                        setStatus({ message: 'Delete request failed.', success: false });
                        return [3 /*break*/, 5];
                    case 5: return [2 /*return*/];
                }
            });
        });
    }
    function fetchAppLogs(appId) {
        return __awaiter(this, void 0, void 0, function () {
            var response, data, error_7;
            var _a, _b;
            return __generator(this, function (_c) {
                switch (_c.label) {
                    case 0:
                        setIsLogLoading(true);
                        setLogModalAppId(appId);
                        _c.label = 1;
                    case 1:
                        _c.trys.push([1, 4, 5, 6]);
                        return [4 /*yield*/, fetch("/app-logs/".concat(appId))];
                    case 2:
                        response = _c.sent();
                        return [4 /*yield*/, response.json()];
                    case 3:
                        data = (_c.sent());
                        if (data.status === 'success') {
                            setLogText((_a = data.log) !== null && _a !== void 0 ? _a : '[no logs available]');
                        }
                        else {
                            setLogText((_b = data.message) !== null && _b !== void 0 ? _b : 'Unable to fetch logs.');
                        }
                        return [3 /*break*/, 6];
                    case 4:
                        error_7 = _c.sent();
                        console.error('Failed to load logs:', error_7);
                        setLogText('Failed to load logs.');
                        return [3 /*break*/, 6];
                    case 5:
                        setIsLogLoading(false);
                        return [7 /*endfinally*/];
                    case 6: return [2 /*return*/];
                }
            });
        });
    }
    function cleanupStaleSandboxes() {
        return __awaiter(this, void 0, void 0, function () {
            var response, data, error_8;
            var _a, _b, _c;
            return __generator(this, function (_d) {
                switch (_d.label) {
                    case 0:
                        setIsLoading(true);
                        _d.label = 1;
                    case 1:
                        _d.trys.push([1, 4, 5, 6]);
                        return [4 /*yield*/, fetch('/cleanup?age_hours=24', {
                                method: 'POST',
                            })];
                    case 2:
                        response = _d.sent();
                        return [4 /*yield*/, response.json()];
                    case 3:
                        data = (_d.sent());
                        if (data.status === 'success') {
                            setStatus({ message: "Cleanup completed. Removed ".concat((_b = (_a = data.deleted_runs) === null || _a === void 0 ? void 0 : _a.length) !== null && _b !== void 0 ? _b : 0, " runs."), success: true });
                            fetchHistory();
                        }
                        else {
                            setStatus({ message: (_c = data.message) !== null && _c !== void 0 ? _c : 'Cleanup failed.', success: false });
                        }
                        return [3 /*break*/, 6];
                    case 4:
                        error_8 = _d.sent();
                        console.error(error_8);
                        setStatus({ message: 'Cleanup request failed.', success: false });
                        return [3 /*break*/, 6];
                    case 5:
                        setIsLoading(false);
                        return [7 /*endfinally*/];
                    case 6: return [2 /*return*/];
                }
            });
        });
    }
    var renderDiagnostics = function () {
        if (diagnostics.length === 0) {
            return (<div className="validation-item success">
          No validation issues detected.
        </div>);
        }
        return diagnostics.map(function (item, index) { return (<div key={"".concat(item.type, "-").concat(index)} className="validation-item">
        <strong>{item.type}</strong>: {item.message}
        {item.details && <div className="validation-details">{item.details}</div>}
        {item.suggested_fix && <div className="validation-fix">{item.suggested_fix}</div>}
      </div>); });
    };
    return (<section className="panel workspace-panel">
      <div className="panel-header">
        <h2>Idea & Code Studio</h2>
        <p>Generate app ideas, inspect code, and launch the sandbox.</p>
      </div>

      <div className="panel-body">
        <label htmlFor="idea-prompt">Idea prompt</label>
        <textarea id="idea-prompt" value={prompt} onChange={function (event) { return setPrompt(event.target.value); }} placeholder="Ask Pragyan to generate a small Streamlit app idea or code snippet..."/>

        <div className="workspace-controls">
          <button type="button" className="btn btn-primary" onClick={generateCode} disabled={isLoading}>
            Generate code
          </button>
          <button type="button" className="btn btn-tertiary" onClick={validateCode} disabled={isLoading || !generatedCode.trim()}>
            Validate code
          </button>
          <button type="button" className="btn btn-secondary" onClick={runSandbox} disabled={isLoading || !generatedCode.trim()}>
            Run in sandbox
          </button>
          <button type="button" className="btn btn-secondary" onClick={fetchHistory} disabled={isLoading}>
            Refresh history
          </button>
          <button type="button" className="btn btn-tertiary" onClick={cleanupStaleSandboxes} disabled={isLoading}>
            Cleanup stale sandboxes
          </button>
        </div>

        <label htmlFor="generated-code">Generated code</label>
        <textarea id="generated-code" value={generatedCode} readOnly placeholder="Generated code will appear here after you click Generate code."/>

        <div className={"panel-status ".concat(status.success ? 'success' : 'error')}>
          {status.message}
          {isLoading && (<div className="loading-progress">
              <div className="progress-bar indeterminate">
                <div className="progress-fill"></div>
              </div>
              <div className="progress-text">Processing... This may take a few minutes</div>
            </div>)}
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
          {history.length === 0 ? (<div className="sandbox-placeholder">No recent runs yet.</div>) : (history.map(function (meta) {
            var _a, _b, _c, _d;
            var url = (_b = (_a = meta.local_url) !== null && _a !== void 0 ? _a : meta.public_url) !== null && _b !== void 0 ? _b : (meta.port ? "http://localhost:".concat(meta.port) : 'Unknown URL');
            var isRunning = meta.status === 'running';
            return (<div key={(_c = meta.app_id) !== null && _c !== void 0 ? _c : url} className={"app-history-card ".concat(isRunning ? 'running' : 'stopped')}>
                  <div className="app-history-title">
                    <span className={"status-dot ".concat(isRunning ? 'live' : '')}></span>
                    <strong>{meta.app_id || 'Unknown sandbox'}</strong>
                    <span className="app-history-port">· port {(_d = meta.port) !== null && _d !== void 0 ? _d : 'N/A'}</span>
                  </div>
                  {meta.prompt ? (<div className="app-history-prompt">{meta.prompt}</div>) : (<div className="app-history-prompt placeholder">Running sandbox</div>)}
                  <div className="app-history-url">{url}</div>
                  <div className="app-history-meta">
                    {meta.created_at && (<span>Started {new Date(meta.created_at).toLocaleString()}</span>)}
                  </div>
                  <div className="app-history-actions">
                    <button type="button" className="btn btn-secondary" onClick={function () { return window.open(url, '_blank'); }}>
                      {isRunning ? '▶ Open App' : 'Open'}
                    </button>
                    <button type="button" className="btn btn-primary" onClick={function () { return stopApp(meta.app_id); }} disabled={!isRunning}>
                      Stop
                    </button>
                    <button type="button" className="btn btn-secondary" onClick={function () { return fetchAppLogs(meta.app_id); }}>
                      View logs
                    </button>
                    <button type="button" className="btn btn-tertiary" onClick={function () { return deleteApp(meta.app_id); }}>
                      Delete
                    </button>
                  </div>
                </div>);
        }))}
        </div>

        {logModalAppId && (<div className="log-modal-overlay" onClick={function () { return setLogModalAppId(null); }}>
            <div className="log-modal" onClick={function (e) { return e.stopPropagation(); }}>
              <button type="button" className="log-modal-close" onClick={function () { return setLogModalAppId(null); }}>
                ✕
              </button>
              <div className="log-modal-header">
                <h3>Logs for {logModalAppId}</h3>
              </div>
              <div className="log-modal-body">
                {isLogLoading ? (<p>Loading logs…</p>) : (<pre>{logText}</pre>)}
              </div>
            </div>
          </div>)}
      </div>
    </section>);
}
