import React, { useState, useEffect } from 'react';
import WorkspacePanel from './WorkspacePanel.tsx';
import PragyanPanel from './PragyanPanel.tsx';
import MobileApp from './MobileApp.tsx';

export default function AppShell() {
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    // Check if it's mobile based on user agent or screen size
    const checkMobile = () => {
      const isMobileUA = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
      const isMobileSize = window.innerWidth < 768;
      setIsMobile(isMobileUA || isMobileSize);
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  if (isMobile) {
    return <MobileApp />;
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>Production Builder</h1>
          <p>Create sandboxed applications with reliability, diagnostics, and lifecycle controls.</p>
        </div>
      </header>
      <main className="main-grid">
        <WorkspacePanel />
        <PragyanPanel />
      </main>
    </div>
  );
}
