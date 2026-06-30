import React, { useEffect, useState, useRef } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export default function PragyanPanel() {
  const [qrUrl, setQrUrl] = useState<string | null>(null);
  const [qrExpanded, setQrExpanded] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Fetch the QR code URL from the backend
    fetch('/qr')
      .then(response => response.json())
      .then(data => {
        if (data.qr_url) {
          setQrUrl(data.qr_url);
        }
      })
      .catch(error => console.error('Failed to fetch QR URL:', error));

    // Initialize WebSocket for chat
    const cleanup = initWebSocket();

    return cleanup;
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const initWebSocket = () => {
    let isMounted = true;
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const sessionId = Math.random().toString(36).substring(2, 10);
    
    const connect = () => {
      const ws = new WebSocket(`${protocol}//${host}/ws/chat/${sessionId}`);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        setMessages([]);
      };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.role === 'user') {
          setMessages(prev => [...prev, { role: 'user', content: data.content }]);
        } else if (data.role === 'assistant') {
          setMessages(prev => [...prev, { role: 'assistant', content: data.content }]);
          setIsTyping(false);
        } else if (data.role === 'assistant_chunk') {
          setMessages(prev => {
            const newMessages = [...prev];
            const lastMessage = newMessages[newMessages.length - 1];
            if (lastMessage && lastMessage.role === 'assistant') {
              lastMessage.content += data.content;
            } else {
              newMessages.push({ role: 'assistant', content: data.content });
            }
            return newMessages;
          });
        } else if (data.role === 'assistant_done') {
          setIsTyping(false);
        }
      } catch (error) {
        console.error('WebSocket message error:', error);
      }
    };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        setIsConnected(false);
        if (isMounted) {
          setTimeout(connect, 3000);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setIsConnected(false);
      };
    };

    connect();

    return () => {
      isMounted = false;
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  };

  const sendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    const text = inputValue.trim();
    if (text && wsRef.current && isConnected) {
      wsRef.current.send(text);
      setMessages(prev => [...prev, { role: 'user', content: text }]);
      setInputValue('');
      setIsTyping(true);
    }
  };

  return (
    <>
      <section className="panel pragyan-panel">
        <div className="panel-header">
          <h2>Pragyan AI</h2>
          <p>Chat with AI and access mobile version</p>
        </div>
        <div className="panel-body pragyan-body">
          <div className="pragyan-chat">
            <div className="chat-messages">
              {messages.map((message, index) => (
                <div key={index} className={`message ${message.role}`}>
                  <div className="message-content">{message.content}</div>
                </div>
              ))}
              {isTyping && (
                <div className="message assistant typing">
                  <div className="message-content">Typing...</div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
            <form className="chat-input-form" onSubmit={sendMessage}>
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Message Pragyan..."
                disabled={!isConnected}
              />
              <button type="submit" disabled={!isConnected || !inputValue.trim()}>
                Send
              </button>
            </form>
          </div>
          <div className="qr-corner">
            {qrUrl ? (
              <>
                <img src={qrUrl} alt="QR Code for mobile access" className="qr-code-small" />
                <button 
                  className="expand-qr-btn" 
                  onClick={() => setQrExpanded(true)}
                  title="Expand QR Code"
                >
                  ↗
                </button>
              </>
            ) : (
              <p>Loading QR...</p>
            )}
          </div>
        </div>
      </section>

      {qrExpanded && (
        <div className="qr-modal-overlay" onClick={() => setQrExpanded(false)}>
          <div className="qr-modal" onClick={(e) => e.stopPropagation()}>
            <button 
              className="qr-modal-close" 
              onClick={() => setQrExpanded(false)}
            >
              ✕
            </button>
            {qrUrl && (
              <img src={qrUrl} alt="QR Code for mobile access" className="qr-modal-image" />
            )}
            <p className="qr-modal-text">Scan to access on mobile</p>
          </div>
        </div>
      )}
    </>
  );
}