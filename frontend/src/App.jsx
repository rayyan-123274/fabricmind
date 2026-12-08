import React, { useState, useEffect, useCallback } from 'react';
import {
  Activity,
  Bot,
  Cpu,
  History,
  LayoutDashboard,
  Layers,
  Menu,
  ScanSearch,
  Settings,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import { api } from './services/api';
import ToastContainer from './components/Toast';
import OverviewPage from './pages/OverviewPage';
import QualityPage from './pages/QualityPage';
import ScannerPage from './pages/ScannerPage';
import DefectsPage from './pages/DefectsPage';
import MachineHealthPage from './pages/MachineHealthPage';
import MaintenancePage from './pages/MaintenancePage';
import InsightsPage from './pages/InsightsPage';
import AssistantPage from './pages/AssistantPage';
import HistoryPage from './pages/HistoryPage';
import SettingsPage from './pages/SettingsPage';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'quality', label: 'Fabric Quality', icon: Sparkles },
  { id: 'scanner', label: 'Fabric Scanner', icon: ScanSearch },
  { id: 'defects', label: 'Defect Detection', icon: Layers },
  { id: 'machines', label: 'Machine Health', icon: Cpu },
  { id: 'maintenance', label: 'Predictive Maintenance', icon: Wrench },
  { id: 'insights', label: 'AI Manufacturing Insights', icon: Activity },
  { id: 'assistant', label: 'AI Maintenance Assistant', icon: Bot },
  { id: 'history', label: 'Inspection History', icon: History },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function App() {
  const [activePage, setActivePage] = useState('overview');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [apiOnline, setApiOnline] = useState(false);
  const [dbConnected, setDbConnected] = useState(false);
  const [operatingMode, setOperatingMode] = useState('simulation');
  const [toasts, setToasts] = useState([]);

  const addToast = useCallback((toast) => {
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, ...toast }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  useEffect(() => {
    let cancelled = false;
    let retryTimer = null;
    const retryDelays = [4000, 8000, 12000, 15000];

    const fetchOperatingMode = () => {
      api
        .getOperatingMode()
        .then((res) => {
          if (!cancelled && res?.operating_mode) {
            setOperatingMode(res.operating_mode);
          }
        })
        .catch(() => {});
    };

    const checkHealth = (attempt = 0) => {
      api
        .getHealth()
        .then((res) => {
          if (cancelled) return;
          const healthy = res?.status === 'healthy';
          setApiOnline(healthy);
          setDbConnected(Boolean(res?.database_connected));
          if (healthy) {
            fetchOperatingMode();
          } else if (attempt < retryDelays.length) {
            retryTimer = setTimeout(() => checkHealth(attempt + 1), retryDelays[attempt]);
          }
        })
        .catch(() => {
          if (cancelled) return;
          setApiOnline(false);
          setDbConnected(false);
          if (attempt < retryDelays.length) {
            retryTimer = setTimeout(() => checkHealth(attempt + 1), retryDelays[attempt]);
          }
        });
    };

    checkHealth(0);

    return () => {
      cancelled = true;
      if (retryTimer) clearTimeout(retryTimer);
    };
  }, []);

  const renderPage = () => {
    switch (activePage) {
      case 'overview':
        return <OverviewPage onNavigate={setActivePage} onToast={addToast} operatingMode={operatingMode} />;
      case 'quality':
        return <QualityPage onToast={addToast} />;
      case 'scanner':
        return <ScannerPage onToast={addToast} />;
      case 'defects':
        return <DefectsPage onNavigate={setActivePage} onToast={addToast} />;
      case 'machines':
        return <MachineHealthPage operatingMode={operatingMode} onToast={addToast} />;
      case 'maintenance':
        return <MaintenancePage onToast={addToast} />;
      case 'insights':
        return <InsightsPage onToast={addToast} />;
      case 'assistant':
        return <AssistantPage onToast={addToast} />;
      case 'history':
        return <HistoryPage onToast={addToast} />;
      case 'settings':
        return (
          <SettingsPage
            operatingMode={operatingMode}
            onModeChange={setOperatingMode}
            onToast={addToast}
          />
        );
      default:
        return <OverviewPage onNavigate={setActivePage} onToast={addToast} operatingMode={operatingMode} />;
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0C0E] text-[#EDE7DC] flex">
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/70 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-64 shrink-0 bg-[#101317] border-r border-[rgba(237,231,220,0.13)] flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-5 border-b border-[rgba(237,231,220,0.13)] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#E8913C] text-[#0A0C0E] font-display font-extrabold flex items-center justify-center text-sm">
              F
            </div>
            <div>
              <div className="font-display font-bold text-sm tracking-tight text-[#EDE7DC]">
                FABRICMIND<span className="text-[#E8913C]">.</span>
              </div>
              <div className="text-[9px] uppercase tracking-[0.16em] text-[#6C7378]">
                Textile AI Platform
              </div>
            </div>
          </div>
          <button
            type="button"
            className="lg:hidden text-[#9EA5A8]"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setActivePage(item.id);
                  setSidebarOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  active
                    ? 'bg-[#0A0C0E] text-[#E8913C] border border-[#E8913C]/40'
                    : 'text-[#9EA5A8] hover:text-[#EDE7DC] hover:bg-[#0A0C0E]/60 border border-transparent'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-[#E8913C]' : 'text-[#6C7378]'}`} />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-[rgba(237,231,220,0.13)] text-[11px] space-y-1.5">
          <div className="flex items-center justify-between text-[#9EA5A8]">
            <span>FastAPI Backend</span>
            <span className={apiOnline ? 'text-emerald-400 font-semibold' : 'text-red-400'}>
              {apiOnline ? 'Online' : 'Offline'}
            </span>
          </div>
          <div className="flex items-center justify-between text-[#9EA5A8]">
            <span>MySQL (`fabricmind`)</span>
            <span className={dbConnected ? 'text-emerald-400 font-semibold' : 'text-red-400'}>
              {dbConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
          <div className="flex items-center justify-between text-[#9EA5A8]">
            <span>Sensor Mode</span>
            <span className="uppercase font-semibold text-[#E8913C]">{operatingMode}</span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 sticky top-0 z-20 bg-[#0A0C0E]/85 backdrop-blur-md border-b border-[rgba(237,231,220,0.13)] px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-[rgba(237,231,220,0.15)] text-[#EDE7DC]"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <span className="text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
              {NAV_ITEMS.find((i) => i.id === activePage)?.label}
            </span>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setActivePage('settings')}
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-[rgba(237,231,220,0.18)] text-[11px] font-semibold uppercase tracking-wider text-[#EDE7DC] hover:border-[#E8913C]"
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  operatingMode === 'hardware' ? 'bg-emerald-400' : 'bg-[#E8913C]'
                }`}
              />
              {operatingMode === 'hardware' ? 'ESP32 Hardware Mode' : 'Simulation Mode'}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">{renderPage()}</main>
      </div>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}
