import React, { useEffect, useState } from 'react';
import {
  Box,
  ClipboardCheck,
  Cpu,
  ExternalLink,
  Moon,
  Network,
  Sun,
} from 'lucide-react';
import { Schematic2D } from './components/Schematic2D';
import { Tower3D } from './components/Tower3D';
import { AssemblyGuide } from './components/AssemblyGuide';
import { formatUsd, formatVnd, getBuildPriceSummary } from './data/buildData';

type TabId = 'schematic' | 'tower3d' | 'guide';
type ThemeMode = 'dark' | 'light';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabId>('schematic');
  const buildPrice = getBuildPriceSummary();
  const [theme, setTheme] = useState<ThemeMode>(() => {
    try {
      const saved = localStorage.getItem('tuan-specs-theme');
      return saved === 'light' ? 'light' : 'dark';
    } catch {
      return 'dark';
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('tuan-specs-theme', theme);
    } catch {
      // ignore
    }
  }, [theme]);

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="brand">
          <div className="brand-icon" aria-hidden="true">
            <Cpu size={20} />
          </div>
          <div>
            <h1>TUAN PC Build — Interactive Schematic &amp; 3D Tower</h1>
            <p>Ryzen 7 9850X3D • MAG X870E Tomahawk • RTX 5070 Ti • RM750x SHIFT • Fractal North</p>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Primary Views">
          <button
            type="button"
            className={`nav-tab ${activeTab === 'schematic' ? 'active' : ''}`}
            onClick={() => setActiveTab('schematic')}
          >
            <Network size={15} />
            2D Wiring Schematic
          </button>
          <button
            type="button"
            className={`nav-tab ${activeTab === 'tower3d' ? 'active' : ''}`}
            onClick={() => setActiveTab('tower3d')}
          >
            <Box size={15} />
            3D Tower View
          </button>
          <button
            type="button"
            className={`nav-tab ${activeTab === 'guide' ? 'active' : ''}`}
            onClick={() => setActiveTab('guide')}
          >
            <ClipboardCheck size={15} />
            Build Checklist &amp; Specs
          </button>
        </nav>

        <div className="header-actions">
          <div
            className="build-total-pill"
            title={`Total paid across all components (saved ${formatVnd(buildPrice.totalSavedVnd)} from discounts; includes ${buildPrice.estimatedCount} estimated SSDs)`}
          >
            <span className="build-total-label">Total</span>
            <span className="build-total-vnd">{formatVnd(buildPrice.totalPaidVnd)}</span>
            <span className="build-total-usd">{formatUsd(buildPrice.totalPaidVnd)}</span>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            aria-label="Toggle dark and light theme"
          >
            {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
            {theme === 'dark' ? 'Light Minimal' : 'Dark Blueprint'}
          </button>
          <a
            className="icon-btn"
            href="https://m4tice.github.io/tuan-github-pages/"
            target="_blank"
            rel="noreferrer"
          >
            Portfolio <ExternalLink size={13} />
          </a>
        </div>
      </header>

      <main style={{ flex: 1 }}>
        {activeTab === 'schematic' && <Schematic2D />}
        {activeTab === 'tower3d' && <Tower3D theme={theme} />}
        {activeTab === 'guide' && <AssemblyGuide />}
      </main>

      <footer className="footer-bar">
        <span>
          Data-driven from <code>specs.json</code> • Always cross-check pin labels against your
          physical MSI, Corsair &amp; Fractal Design manuals before powering on.
        </span>
        <span>Built with React, TypeScript, SVG &amp; React Three Fiber</span>
      </footer>
    </div>
  );
};
