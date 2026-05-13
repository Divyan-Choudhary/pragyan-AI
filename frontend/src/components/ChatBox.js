import { WaveVisualizer } from './WaveVisualizer.js';

export class ChatBox {
  constructor() {
    this.element = document.createElement('div');
    this.element.className = 'chatbox-container';

    // Status indicator
    this.statusIndicator = document.createElement('div');
    this.statusIndicator.className = 'connection-status';
    this.statusIndicator.innerHTML = '◯ Connecting...';
    this.element.appendChild(this.statusIndicator);

    this.messagesContainer = document.createElement('div');
    this.messagesContainer.className = 'chatbox-messages';

    this.controlsContainer = document.createElement('div');
    this.controlsContainer.className = 'chatbox-controls';

    // The single minimal Stop button (hidden by default, desktop only)
    this.stopBtn = document.createElement('button');
    this.stopBtn.className = 'stop-btn';
    this.stopBtn.innerHTML = '&#9632;'; // Square symbol
    this.stopBtn.style.display = 'none';
    this.stopBtn.onclick = () => this.stopVoice();
    
    // Desktop-only wave visualizer
    this.waveVisualizer = new WaveVisualizer();
    
    this.controlsContainer.appendChild(this.waveVisualizer.element);
    this.controlsContainer.appendChild(this.stopBtn);

    this.element.appendChild(this.messagesContainer);
    this.element.appendChild(this.controlsContainer);

    this.ws = null;
    this.sessionId = this.generateSessionId();
    this.mediaRecorder = null;
    this.isRecording = false;
    this.wsConnected = false;

    // Text input for chat
    this.inputForm = document.createElement('form');
    this.inputForm.className = 'chatbox-form';
    this.inputField = document.createElement('input');
    this.inputField.type = 'text';
    this.inputField.placeholder = 'Message Pragyan...';
    this.inputField.disabled = true;
    this.inputForm.appendChild(this.inputField);
    
    this.inputForm.onsubmit = (e) => {
      e.preventDefault();
      const text = this.inputField.value.trim();
      if (text && this.wsConnected) {
        this.sendText(text);
        this.inputField.value = '';
      }
    };

    this.element.appendChild(this.inputForm);

    this.initWebSocket();
  }

  generateSessionId() {
    return Math.random().toString(36).substring(2, 10);
  }

  updateStatus(text, connected) {
    this.wsConnected = connected;
    this.statusIndicator.innerHTML = connected 
      ? '◉ Connected' 
      : '◯ ' + text;
    this.statusIndicator.className = connected 
      ? 'connection-status connected' 
      : 'connection-status disconnected';
    this.inputField.disabled = !connected;
  }

  initWebSocket() {
    // Protocol matches backend FastAPI route
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    this.ws = new WebSocket(`${protocol}//${host}/ws/chat/${this.sessionId}`);

    this.ws.onopen = () => {
      console.log('WebSocket connected');
      this.updateStatus('Connected', true);
    };

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.role === 'user') {
          this.appendMessage('user', data.content);
        } else if (data.role === 'assistant') {
          this.appendMessage('assistant', data.content);
        } else if (data.role === 'assistant_chunk') {
          this.appendChunk('assistant', data.content);
        } else if (data.role === 'assistant_done') {
          this.finalizeChunk();
        }
      } catch (e) {
        console.error('Failed to parse message:', e);
      }
    };

    this.ws.onerror = (event) => {
      console.error('WebSocket error:', event);
      this.updateStatus('Connection error', false);
    };

    this.ws.onclose = () => {
      console.log('WebSocket disconnected.');
      this.updateStatus('Reconnecting...', false);
      // Exponential backoff: 3s, 6s, 12s, etc. (cap at 30s)
      setTimeout(() => {
        if (!this.wsConnected) {
          this.initWebSocket();
        }
      }, Math.min(3000 * Math.pow(2, Math.floor(Math.random() * 4)), 30000));
    };
  }

  appendMessage(role, content) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message message-${role}`;
    msgDiv.innerText = content;
    this.messagesContainer.appendChild(msgDiv);
    this.scrollToBottom();
  }

  appendChunk(role, content) {
    if (!this.currentChunkDiv) {
      this.currentChunkDiv = document.createElement('div');
      this.currentChunkDiv.className = `message message-${role}`;
      this.messagesContainer.appendChild(this.currentChunkDiv);
    }
    this.currentChunkDiv.innerText += content;
    this.scrollToBottom();
  }

  finalizeChunk() {
    this.currentChunkDiv = null;
  }

  scrollToBottom() {
    this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
  }

  sendText(text) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.appendMessage('user', text);
      this.ws.send(text);
    } else {
      this.updateStatus('Not connected', false);
    }
  }

  stopVoice() {
    console.log("Voice stopped by user.");
    this.stopBtn.style.display = 'none';
    this.waveVisualizer.stop();
    if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
      this.mediaRecorder.stop();
    }
    fetch('/stop-all', { method: 'POST' }).catch(()=>null);
  }

  // Hook to voice trigger (desktop only)
  async triggerVoice() {
    // Check if on mobile; skip voice on mobile
    if (window.innerWidth < 768) {
      this.inputField.focus();
      return;
    }
    
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.stopBtn.style.display = 'flex';
      this.waveVisualizer.start(stream);
      
      this.mediaRecorder = new MediaRecorder(stream);
      this.mediaRecorder.start();
      
      // Stop after 5 seconds or when user clicks stop
      setTimeout(() => {
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
          this.mediaRecorder.stop();
          this.stopVoice();
        }
      }, 5000);

    } catch (err) {
      console.error("Microphone access denied", err);
    }
  }
}
