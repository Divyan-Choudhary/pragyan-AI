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
import React, { useEffect, useState, useRef } from 'react';
export default function MobileApp() {
    var _this = this;
    var _a = useState('chat'), activeTab = _a[0], setActiveTab = _a[1];
    var _b = useState([
        { role: 'assistant', content: 'Hey — I\'m प्रज्ञान. What are we building?' }
    ]), messages = _b[0], setMessages = _b[1];
    var _c = useState(''), chatInput = _c[0], setCharInput = _c[1];
    var _d = useState(false), isConnected = _d[0], setIsConnected = _d[1];
    var _e = useState(false), isTyping = _e[0], setIsTyping = _e[1];
    var _f = useState(''), prompt = _f[0], setPrompt = _f[1];
    var _g = useState(''), generatedCode = _g[0], setGeneratedCode = _g[1];
    var _h = useState(false), generatingCode = _h[0], setGeneratingCode = _h[1];
    var _j = useState(''), codeStatus = _j[0], setCodeStatus = _j[1];
    var wsRef = useRef(null);
    var messagesEndRef = useRef(null);
    useEffect(function () {
        initWebSocket();
        return function () {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, []);
    useEffect(function () {
        scrollToBottom();
    }, [messages]);
    var scrollToBottom = function () {
        var _a;
        (_a = messagesEndRef.current) === null || _a === void 0 ? void 0 : _a.scrollIntoView({ behavior: 'smooth' });
    };
    var initWebSocket = function () {
        var protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        var host = window.location.host;
        var sessionId = Math.random().toString(36).substring(2, 10);
        var ws = new WebSocket("".concat(protocol, "//").concat(host, "/ws/chat/").concat(sessionId));
        wsRef.current = ws;
        ws.onopen = function () {
            console.log('WebSocket connected');
            setIsConnected(true);
        };
        ws.onmessage = function (event) {
            try {
                var data_1 = JSON.parse(event.data);
                if (data_1.role === 'user') {
                    setMessages(function (prev) { return __spreadArray(__spreadArray([], prev, true), [{ role: 'user', content: data_1.content }], false); });
                }
                else if (data_1.role === 'assistant') {
                    setMessages(function (prev) { return __spreadArray(__spreadArray([], prev, true), [{ role: 'assistant', content: data_1.content }], false); });
                    setIsTyping(false);
                }
                else if (data_1.role === 'assistant_chunk') {
                    setMessages(function (prev) {
                        var newMessages = __spreadArray([], prev, true);
                        var lastMessage = newMessages[newMessages.length - 1];
                        if (lastMessage && lastMessage.role === 'assistant') {
                            lastMessage.content += data_1.content;
                        }
                        else {
                            newMessages.push({ role: 'assistant', content: data_1.content });
                        }
                        return newMessages;
                    });
                }
                else if (data_1.role === 'assistant_done') {
                    setIsTyping(false);
                }
            }
            catch (error) {
                console.error('WebSocket message error:', error);
            }
        };
        ws.onclose = function () {
            console.log('WebSocket disconnected');
            setIsConnected(false);
        };
        ws.onerror = function (error) {
            console.error('WebSocket error:', error);
            setIsConnected(false);
        };
    };
    var sendMessage = function (e) {
        e.preventDefault();
        var text = chatInput.trim();
        if (text && wsRef.current && isConnected) {
            wsRef.current.send(text);
            setMessages(function (prev) { return __spreadArray(__spreadArray([], prev, true), [{ role: 'user', content: text }], false); });
            setCharInput('');
            setIsTyping(true);
        }
    };
    var generateCode = function (e) { return __awaiter(_this, void 0, void 0, function () {
        var response, data, error_1;
        return __generator(this, function (_a) {
            switch (_a.label) {
                case 0:
                    e.preventDefault();
                    if (!prompt.trim()) {
                        setCodeStatus('Enter a prompt first');
                        return [2 /*return*/];
                    }
                    setGeneratingCode(true);
                    setCodeStatus('Generating code...');
                    _a.label = 1;
                case 1:
                    _a.trys.push([1, 4, 5, 6]);
                    return [4 /*yield*/, fetch('/generate', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ prompt: prompt }),
                        })];
                case 2:
                    response = _a.sent();
                    return [4 /*yield*/, response.json()];
                case 3:
                    data = _a.sent();
                    if (data.status === 'success') {
                        setGeneratedCode(data.code);
                        setCodeStatus('✓ Code generated');
                    }
                    else {
                        setCodeStatus("Error: ".concat(data.message));
                    }
                    return [3 /*break*/, 6];
                case 4:
                    error_1 = _a.sent();
                    setCodeStatus('Generation failed');
                    console.error(error_1);
                    return [3 /*break*/, 6];
                case 5:
                    setGeneratingCode(false);
                    return [7 /*endfinally*/];
                case 6: return [2 /*return*/];
            }
        });
    }); };
    return (<div className="mobile-app">
      <header className="mobile-header">
        <h1>प्रज्ञान</h1>
        <p>Pragyan AI</p>
      </header>

      <div className="mobile-tabs">
        <button className={"tab ".concat(activeTab === 'chat' ? 'active' : '')} onClick={function () { return setActiveTab('chat'); }}>
          Chat
        </button>
        <button className={"tab ".concat(activeTab === 'generate' ? 'active' : '')} onClick={function () { return setActiveTab('generate'); }}>
          Generate
        </button>
      </div>

      {activeTab === 'chat' ? (<div className="mobile-chat">
          <div className="chat-messages">
            {messages.map(function (message, index) { return (<div key={index} className={"message ".concat(message.role)}>
                <div className="message-content">{message.content}</div>
              </div>); })}
            {isTyping && (<div className="message assistant typing">
                <div className="message-content">Typing...</div>
              </div>)}
            <div ref={messagesEndRef}/>
          </div>
          <form className="chat-input-form" onSubmit={sendMessage}>
            <input type="text" value={chatInput} onChange={function (e) { return setCharInput(e.target.value); }} placeholder="Message Pragyan..." disabled={!isConnected}/>
            <button type="submit" disabled={!isConnected || !chatInput.trim()}>
              Send
            </button>
          </form>
          <div className={"connection-indicator ".concat(isConnected ? 'connected' : 'disconnected')}>
            {isConnected ? '● Connected' : '○ Connecting...'}
          </div>
        </div>) : (<div className="mobile-generate">
          <form onSubmit={generateCode} className="generate-form">
            <label>What do you want to build?</label>
            <textarea value={prompt} onChange={function (e) { return setPrompt(e.target.value); }} placeholder="Example: A calculator app that adds two numbers" rows={4} disabled={generatingCode}/>
            <button type="submit" disabled={generatingCode || !prompt.trim()}>
              {generatingCode ? 'Generating...' : 'Generate Code'}
            </button>
          </form>

          {codeStatus && (<div className={"status-message ".concat(codeStatus.includes('✓') ? 'success' : 'error')}>
              {codeStatus}
            </div>)}

          {generatedCode && (<div className="code-output">
              <label>Generated Code</label>
              <pre>
                <code>{generatedCode}</code>
              </pre>
            </div>)}
        </div>)}
    </div>);
}
