import React, { useState, useEffect, useCallback, createContext, useContext } from 'react';
import { Crosshair, Wifi, WifiOff, CheckCircle, AlertCircle, Info, AlertTriangle, X, Play, RefreshCw, LogOut, Loader2 } from 'lucide-react';
import axios from 'axios';
import Dashboard from './components/Dashboard';
import Setup from './components/Setup';
import './App.css';

const API = 'http://localhost:8000/api';

/* ─── Toast Context ─── */
const ToastContext = createContext();
export function useToast() { return useContext(ToastContext); }

function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((message, type = 'info', duration = 3500) => {
    const id = Date.now() + Math.random();
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts(prev => prev.map(t => t.id === id ? { ...t, exiting: true } : t));
      setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), 300);
    }, duration);
  }, []);

  const icons = {
    success: <CheckCircle size={16} />,
    error: <AlertCircle size={16} />,
    info: <Info size={16} />,
    warning: <AlertTriangle size={16} />,
  };

  return (
    <ToastContext.Provider value={addToast}>
      {children}
      <div className="toast-container">
        {toasts.map(t => (
          <div key={t.id} className={`toast toast-${t.type} ${t.exiting ? 'toast-exit' : ''}`}>
            {icons[t.type]}
            <span>{t.message}</span>
            <button className="toast-close" onClick={() => setToasts(prev => prev.filter(x => x.id !== t.id))}>
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

/* ─── Main App ─── */
function MainApp() {
  const [connected, setConnected] = useState(true);
  const [pipeline, setPipeline] = useState({ stage: 'idle' });
  const toast = useToast();

  useEffect(() => {
    const check = () => {
      axios.get(`${API}/pipeline/status`, { timeout: 3000 })
        .then(res => { setConnected(true); setPipeline(res.data); })
        .catch(() => setConnected(false));
    };
    check();
    const iv = setInterval(check, 8000);
    return () => clearInterval(iv);
  }, []);

  const isRunning = !['idle', 'complete'].includes(pipeline.stage);
  const stageLabel = { starting: 'Starting...', collecting: 'Collecting...', scoring: 'Scoring...', complete: 'Run Pipeline ' };

  const startPipeline = async () => {
    try {
      await axios.post(`${API}/scan`);
      setPipeline({ stage: 'starting' });
      toast('Pipeline started — scanning groups...', 'info');
    } catch { toast('Failed to start pipeline', 'error'); }
  };

  const handleLogout = async () => {
    if (!window.confirm('Disconnect this Telegram account? You will need to restart the server.')) return;
    try { await axios.post(`${API}/logout`); window.location.reload(); } catch { }
  };

  return (
    <div className="app-root">
      {/* ─── Top bar ─── */}
      <header className="top-bar">
        <div className="top-left">
          <div className="brand-mark"><Crosshair size={17} /></div>
          <span className="brand-name">TeleScout</span>
          <div className={`status-dot ${connected ? 'on' : 'off'}`}>
            {connected ? <Wifi size={11} /> : <WifiOff size={11} />}
          </div>
        </div>

        <div className="top-actions">
          <button className={`top-btn run ${isRunning ? 'running' : ''}`} onClick={startPipeline} disabled={isRunning}>
            {isRunning ? <Loader2 size={14} className="spinning" /> : <Play size={14} />}
            <span>{stageLabel[pipeline.stage] || 'Run Pipeline'}</span>
          </button>
          <button className="top-btn" onClick={() => {
            window.dispatchEvent(new CustomEvent('refreshData'));
            toast('Syncing latest data from database...', 'info');
          }} title="Refresh Data">
            <RefreshCw size={14} />
          </button>
          <button className="top-btn logout" onClick={handleLogout} title="Sign Out">
            <LogOut size={14} />
          </button>
        </div>
      </header>

      {/* ─── Content ─── */}
      <main className="main-content">
        <Dashboard pipeline={pipeline} setPipeline={setPipeline} />
      </main>
    </div>
  );
}

/* ─── Root ─── */
function App() {
  const [configured, setConfigured] = useState(null);

  useEffect(() => {
    axios.get(`${API}/setup`)
      .then(res => setConfigured(res.data.configured))
      .catch(() => setConfigured(false));
  }, []);

  if (configured === null) {
    return (
      <div className="boot-screen">
        <Crosshair size={28} className="boot-icon" />
        <div className="spinner" />
      </div>
    );
  }

  if (!configured) {
    return <ToastProvider><Setup onComplete={() => setConfigured(true)} /></ToastProvider>;
  }

  return <ToastProvider><MainApp /></ToastProvider>;
}

export default App;
