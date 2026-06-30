import React, { useEffect, useState, useRef } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

type LibraryApp = {
  id: string;
  name: string;
  code: string;
};

export default function MobileApp() {
  const [activeTab, setActiveTab] = useState<'chat' | 'generate'>('chat');
  const [messages, setMessages] = useState<Message[]>([]);
  const [chatInput, setCharInput] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  
  const [prompt, setPrompt] = useState('');
  const [generatedCode, setGeneratedCode] = useState('');
  const [generatedRequirements, setGeneratedRequirements] = useState('streamlit');
  const [generatingCode, setGeneratingCode] = useState(false);
  const [codeStatus, setCodeStatus] = useState('');
  const [activeAppUrl, setActiveAppUrl] = useState('');
  const [libraryApps, setLibraryApps] = useState<LibraryApp[]>([]);
  const [suggestions, setSuggestions] = useState<LibraryApp[]>([]);
  
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const cleanupWS = initWebSocket();
    fetchLibraryApps();
    return cleanupWS;
  }, []);

  async function fetchLibraryApps() {
    try {
      const response = await fetch('/api/apps/library');
      const data = await response.json();
      if (data.status === 'success' && data.apps) {
        setLibraryApps(data.apps);
        shuffleSuggestions(data.apps);
      }
    } catch (error) {
      console.error('Failed to load library apps', error);
    }
  }

  function shuffleSuggestions(appsList: LibraryApp[] = libraryApps) {
    if (appsList.length === 0) return;
    const shuffled = [...appsList].sort(() => 0.5 - Math.random());
    setSuggestions(shuffled.slice(0, 3));
  }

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
        setGeneratedRequirements(data.requirements ?? 'streamlit');
        setCodeStatus('✓ Code generated');
        setActiveAppUrl('');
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

  const runSandbox = async () => {
    setGeneratingCode(true);
    setCodeStatus('Validating & Launching...');

    try {
      const valRes = await fetch('/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: generatedCode, requirements: generatedRequirements }),
      });
      const valData = await valRes.json();
      
      const currentReqs = valData.requirements || generatedRequirements;
      setGeneratedRequirements(currentReqs);

      if (valData.status !== 'success') {
         setCodeStatus(`Validation Error: ${valData.message || 'Unknown'}`);
         setGeneratingCode(false);
         return;
      }

      const runRes = await fetch('/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: generatedCode, requirements: currentReqs, prompt: prompt.trim() || null }),
      });
      const runData = await runRes.json();

      if (runData.status === 'success' && runData.meta) {
        const url = runData.meta.public_url ?? runData.meta.local_url ?? `http://localhost:${runData.meta.port}`;
        setActiveAppUrl(url);
        setCodeStatus('✓ Sandbox running!');
      } else {
        setCodeStatus(`Launch Error: ${runData.message || 'Unknown'}`);
      }
    } catch (error) {
      setCodeStatus('Launch failed');
      console.error(error);
    } finally {
      setGeneratingCode(false);
    }
  };

  const launchPreinstalledApp = async (app: LibraryApp) => {
    setPrompt(`Launch ${app.name}`);
    setGeneratedCode(app.code);
    setGeneratedRequirements('streamlit');
    setCodeStatus(`Instant launching ${app.name}...`);
    setGeneratingCode(true);

    try {
      const runRes = await fetch('/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: app.code, requirements: 'streamlit', prompt: `Launch ${app.name}` }),
      });
      const runData = await runRes.json();

      if (runData.status === 'success' && runData.meta) {
        const url = runData.meta.public_url ?? runData.meta.local_url ?? `http://localhost:${runData.meta.port}`;
        setActiveAppUrl(url);
        setCodeStatus('✓ Sandbox running!');
      } else {
        setCodeStatus(`Launch Error: ${runData.message || 'Unknown'}`);
      }
    } catch (error) {
      setCodeStatus('Launch failed');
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
            
            {suggestions.length > 0 && (
              <div className="suggestions-container" style={{ display: 'flex', gap: '6px', marginTop: '10px', alignItems: 'center', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '12px', color: '#666', width: '100%', marginBottom: '4px' }}>Instant Launch Pre-installed:</span>
                {suggestions.map(app => (
                  <button 
                    key={app.id} 
                    type="button"
                    onClick={() => launchPreinstalledApp(app)}
                    disabled={generatingCode}
                    style={{ flex: '1 1 auto', background: '#f0f4ff', color: '#2563eb', border: '1px solid #bfdbfe', borderRadius: '16px', padding: '6px 10px', fontSize: '12px', fontWeight: '500' }}
                  >
                    ✨ {app.name}
                  </button>
                ))}
                <button 
                  type="button"
                  onClick={() => shuffleSuggestions()} 
                  disabled={generatingCode}
                  style={{ background: 'none', border: 'none', fontSize: '20px', padding: '0 5px' }}
                >
                  🔄
                </button>
              </div>
            )}

            <button type="submit" disabled={generatingCode || !prompt.trim()} style={{ marginTop: '15px' }}>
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
              <button 
                type="button" 
                onClick={runSandbox} 
                disabled={generatingCode}
                className="btn-launch"
                style={{ marginTop: '10px', width: '100%', padding: '12px', background: '#2563eb', color: 'white', border: 'none', borderRadius: '6px', fontWeight: 'bold' }}
              >
                Launch Sandbox
              </button>
              {activeAppUrl && (
                <a 
                  href={activeAppUrl} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  style={{ display: 'block', marginTop: '15px', textAlign: 'center', color: '#3b82f6', fontWeight: 'bold', textDecoration: 'none' }}
                >
                  ▶ Open Running App
                </a>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
