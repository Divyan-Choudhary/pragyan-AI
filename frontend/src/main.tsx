import React from 'react';
import ReactDOM from 'react-dom/client';
import AppShell from './components/AppShell.tsx';
import './style.css';

const rootElement = document.getElementById('app');
if (!rootElement) {
  throw new Error('Root element not found');
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <AppShell />
  </React.StrictMode>
);
