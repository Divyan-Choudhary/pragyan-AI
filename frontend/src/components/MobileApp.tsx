import React, { useEffect, useState, useRef } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export default function MobileApp() {
  const [activeTab, setActiveTab] = useState<'chat' | 'generate'>('chat');
  const [messages, setMessages] = useState<Message[]>([
    { role: 'assistant', content: 'Hey — I\'m प्रज्ञान. What are we building?' }
  ]);
  const [chatInput, setCharInput] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  
  const [prompt, setPrompt] = useState('');
  const [generatedCode, setGeneratedCode] = useState('');
  const [generatingCode, setGeneratingCode] = useState(false);
  const [codeStatus, setCodeStatus] = useState('');
  
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    initWebSocket();
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const initWebSocket = () => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const sessionId = Math.random().toString(36).substring(2, 10);
    const ws = new WebSocket(`${protocol}//${host}/ws/chat/${sessionId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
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
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
    };
  };

  const sendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    const text = chatInput.trim();
    if (text && wsRef.current && isConnected) {
      wsRef.current.send(text);
      setMessages(prev => [...prev, { role: 'user', content: text }]);
      setCharInput('');
      setIsTyping(true);
    }
  };

  const generateCode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) {
      setCodeStatus('Enter a prompt first');
      return;
    }

    setGeneratingCode(true);
    setCodeStatus('Generating code...');

    try {
      const response = await fetch('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });

      const data = await response.json();
      if (data.status === 'success') {
        setGeneratedCode(data.code);
        setCodeStatus('✓ Code generated');
      } else {
        setCodeStatus(`Error: ${data.message}`);
      }
    } catch (error) {
      setCodeStatus('Generation failed');
      console.error(error);
    } finally {
      setGeneratingCode(false);
    }
  };

  return (
    <div className="mobile-app">
      <header className="mobile-header">
        <h1>प्रज्ञान</h1>
        <p>Pragyan AI</p>
      </header>

      <div className="mobile-tabs">
        <button
          className={`tab ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          Chat
        </button>
        <button
          className={`tab ${activeTab === 'generate' ? 'active' : ''}`}
          onClick={() => setActiveTab('generate')}
        >
          Generate
        </button>
      </div>

      {activeTab === 'chat' ? (
        <div className="mobile-chat">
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
              value={chatInput}
              onChange={(e) => setCharInput(e.target.value)}
              placeholder="Message Pragyan..."
              disabled={!isConnected}
            />
            <button type="submit" disabled={!isConnected || !chatInput.trim()}>
              Send
            </button>
          </form>
          <div className={`connection-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
            {isConnected ? '● Connected' : '○ Connecting...'}
          </div>
        </div>
      ) : (
        <div className="mobile-generate">
          <form onSubmit={generateCode} className="generate-form">
            <label>What do you want to build?</label>
            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Example: A calculator app that adds two numbers"
              rows={4}
              disabled={generatingCode}
            />
            <button type="submit" disabled={generatingCode || !prompt.trim()}>
              {generatingCode ? 'Generating...' : 'Generate Code'}
            </button>
          </form>

          {codeStatus && (
            <div className={`status-message ${codeStatus.includes('✓') ? 'success' : 'error'}`}>
              {codeStatus}
            </div>
          )}

          {generatedCode && (
            <div className="code-output">
              <label>Generated Code</label>
              <pre>
                <code>{generatedCode}</code>
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
