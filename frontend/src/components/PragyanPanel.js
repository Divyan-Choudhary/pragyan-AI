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
export default function PragyanPanel() {
    var _a = useState(null), qrUrl = _a[0], setQrUrl = _a[1];
    var _b = useState(false), qrExpanded = _b[0], setQrExpanded = _b[1];
    var _c = useState([
        { role: 'assistant', content: 'Hey — I\'m प्रज्ञान. What are we building?' }
    ]), messages = _c[0], setMessages = _c[1];
    var _d = useState(''), inputValue = _d[0], setInputValue = _d[1];
    var _e = useState(false), isConnected = _e[0], setIsConnected = _e[1];
    var _f = useState(false), isTyping = _f[0], setIsTyping = _f[1];
    var wsRef = useRef(null);
    var messagesEndRef = useRef(null);
    useEffect(function () {
        // Fetch the QR code URL from the backend
        fetch('/qr')
            .then(function (response) { return response.json(); })
            .then(function (data) {
            if (data.qr_url) {
                setQrUrl(data.qr_url);
            }
        })
            .catch(function (error) { return console.error('Failed to fetch QR URL:', error); });
        // Initialize WebSocket for chat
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
        var text = inputValue.trim();
        if (text && wsRef.current && isConnected) {
            wsRef.current.send(text);
            setMessages(function (prev) { return __spreadArray(__spreadArray([], prev, true), [{ role: 'user', content: text }], false); });
            setInputValue('');
            setIsTyping(true);
        }
    };
    return (<>
      <section className="panel pragyan-panel">
        <div className="panel-header">
          <h2>Pragyan AI</h2>
          <p>Chat with AI and access mobile version</p>
        </div>
        <div className="panel-body pragyan-body">
          <div className="pragyan-chat">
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
              <input type="text" value={inputValue} onChange={function (e) { return setInputValue(e.target.value); }} placeholder="Message Pragyan..." disabled={!isConnected}/>
              <button type="submit" disabled={!isConnected || !inputValue.trim()}>
                Send
              </button>
            </form>
          </div>
          <div className="qr-corner">
            {qrUrl ? (<>
                <img src={qrUrl} alt="QR Code for mobile access" className="qr-code-small"/>
                <button className="expand-qr-btn" onClick={function () { return setQrExpanded(true); }} title="Expand QR Code">
                  ↗
                </button>
              </>) : (<p>Loading QR...</p>)}
          </div>
        </div>
      </section>

      {qrExpanded && (<div className="qr-modal-overlay" onClick={function () { return setQrExpanded(false); }}>
          <div className="qr-modal" onClick={function (e) { return e.stopPropagation(); }}>
            <button className="qr-modal-close" onClick={function () { return setQrExpanded(false); }}>
              ✕
            </button>
            {qrUrl && (<img src={qrUrl} alt="QR Code for mobile access" className="qr-modal-image"/>)}
            <p className="qr-modal-text">Scan to access on mobile</p>
          </div>
        </div>)}
    </>);
}
