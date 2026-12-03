import React, { useEffect, useState, useCallback } from 'react';
import { Activity, Cpu, Play, Radio, RefreshCw, WifiOff } from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { api } from '../services/api';

export default function MachineHealthPage({ operatingMode, onToast }) {
  const [data, setData] = useState(null);
  const [selectedMachine, setSelectedMachine] = useState('LOOM-002');
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [autoPoll, setAutoPoll] = useState(false);

  const loadMachines = useCallback(async () => {
    try {
      const res = await api.getMachines(operatingMode);
      setData(res);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Machine Fetch Error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [operatingMode, onToast]);

  const loadHistory = useCallback(async () => {
    if (!selectedMachine) return;
    try {
      const res = await api.getMachineSensorHistory(selectedMachine, operatingMode, 25);
      setHistory(res.history || []);
    } catch {
      setHistory([]);
    }
  }, [selectedMachine, operatingMode]);

  useEffect(() => {
    loadMachines();
    loadHistory();
  }, [loadMachines, loadHistory]);

  const triggerSimulation = useCallback(async () => {
    try {
      const res = await api.simulateTick();
      await loadMachines();
      await loadHistory();
      const alerts = res.results?.filter((r) => r.maintenance?.alert_generated) || [];
      if (alerts.length > 0) {
        onToast?.({
          type: 'warning',
          title: 'Simulated Anomaly Detected',
          message: `${alerts.length} machine alert(s) logged (Simulation Mode).`,
        });
      }
    } catch (err) {
      onToast?.({ type: 'error', title: 'Simulation Error', message: err.message });
    }
  }, [loadMachines, loadHistory, onToast]);

  // Real-time polling when enabled
  useEffect(() => {
    if (!autoPoll) return;
    const timer = setInterval(() => {
      if (operatingMode === 'simulation') {
        triggerSimulation();
      } else {
        loadMachines();
        loadHistory();
      }
    }, 5000);
    return () => clearInterval(timer);
  }, [autoPoll, operatingMode, triggerSimulation, loadMachines, loadHistory]);

  const summary = data?.summary || {};
  const machines = data?.machines || [];

  return (
    <div className="space-y-6">
      {/* Header & Mode Indicator */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em]">
            <Radio className={`w-4 h-4 ${operatingMode === 'hardware' ? 'text-emerald-400' : 'text-[#E8913C]'}`} />
            <span className={operatingMode === 'hardware' ? 'text-emerald-400' : 'text-[#E8913C]'}>
              {operatingMode === 'hardware' ? 'MODE 2: REAL ESP32 HARDWARE MODE' : 'MODE 1: SIMULATION MODE'}
            </span>
          </div>
          <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">IoT Machine Health Monitoring</h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Monitors MPU6050 vibration, DS18B20 temperature, and ACS712 current with Scikit-learn Isolation Forest anomaly
            detection. Simulated and hardware readings are strictly separated.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {operatingMode === 'simulation' && (
            <button
              type="button"
              onClick={triggerSimulation}
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg bg-[#E8913C] text-[#0A0C0E] hover:bg-[#d8802b]"
            >
              <Play className="w-3.5 h-3.5" />
              Simulate Sensor Tick
            </button>
          )}
          <button
            type="button"
            onClick={() => setAutoPoll((v) => !v)}
            className={`px-3.5 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg border transition-colors ${
              autoPoll
                ? 'border-emerald-400 text-emerald-300 bg-emerald-500/10'
                : 'border-[rgba(237,231,220,0.2)] text-[#EDE7DC]'
            }`}
          >
            {autoPoll ? 'Live Polling: ON (5s)' : 'Live Polling: OFF'}
          </button>
          <button
            type="button"
            onClick={() => {
              loadMachines();
              loadHistory();
            }}
            className="p-2 rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC]"
            aria-label="Refresh machine telemetry"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Summary Row */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { label: 'Total Machines', val: summary.total_machines ?? 0, color: 'text-[#EDE7DC]' },
          { label: 'Running Machines', val: summary.running_machines ?? 0, color: 'text-[#2E6B72]' },
          { label: 'Healthy', val: summary.healthy_machines ?? 0, color: 'text-emerald-400' },
          { label: 'Warning', val: summary.warning_machines ?? 0, color: 'text-[#E8913C]' },
          { label: 'Critical', val: summary.critical_machines ?? 0, color: 'text-red-400' },
        ].map((s) => (
          <div key={s.label} className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-4">
            <div className="text-[10px] uppercase tracking-wider text-[#9EA5A8]">{s.label}</div>
            <div className={`font-display text-2xl font-bold mt-1 ${s.color}`}>{s.val}</div>
          </div>
        ))}
      </div>

      {/* Machine Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {machines.map((m) => {
          const isSelected = m.machine_id === selectedMachine;
          const badgeColor =
            m.status === 'Healthy'
              ? 'text-emerald-400 border-emerald-500/40'
              : m.status === 'Warning'
              ? 'text-[#E8913C] border-[#E8913C]/50'
              : m.status === 'Critical'
              ? 'text-red-400 border-red-500/50'
              : 'text-[#6C7378] border-[rgba(237,231,220,0.15)]';

          return (
            <div
              key={m.machine_id}
              onClick={() => setSelectedMachine(m.machine_id)}
              className={`cursor-pointer bg-[#101317] rounded-xl p-5 border transition-colors ${
                isSelected ? 'border-[#E8913C]' : 'border-[rgba(237,231,220,0.13)] hover:border-[rgba(237,231,220,0.3)]'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[#E8913C]" />
                    <span className="font-display text-base font-bold text-[#EDE7DC]">{m.machine_id}</span>
                    <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-[#0A0C0E] text-[#9EA5A8] border border-[rgba(237,231,220,0.1)]">
                      {m.data_source}
                    </span>
                  </div>
                  <div className="text-xs text-[#9EA5A8] mt-0.5">{m.name}</div>
                </div>
                <span className={`text-[11px] font-semibold uppercase px-2.5 py-1 rounded border ${badgeColor}`}>
                  {m.status}
                </span>
              </div>

              {!m.online && m.temperature === null ? (
                <div className="mt-4 py-4 px-3 rounded-lg bg-[#0A0C0E] border border-[rgba(237,231,220,0.08)] flex items-center gap-2.5 text-xs text-[#6C7378]">
                  <WifiOff className="w-4 h-4 shrink-0" />
                  <span>
                    {operatingMode === 'hardware'
                      ? 'Offline — waiting for ESP32 POST /api/machines/sensor-data telemetry.'
                      : 'No simulated readings yet. Click "Simulate Sensor Tick".'}
                  </span>
                </div>
              ) : (
                <div className="grid grid-cols-4 gap-2.5 mt-4">
                  <div className="bg-[#0A0C0E] rounded-lg p-2.5 border border-[rgba(237,231,220,0.08)]">
                    <div className="text-[10px] text-[#6C7378] uppercase">Temp</div>
                    <div className="text-sm font-bold text-[#EDE7DC]">{m.temperature} °C</div>
                  </div>
                  <div className="bg-[#0A0C0E] rounded-lg p-2.5 border border-[rgba(237,231,220,0.08)]">
                    <div className="text-[10px] text-[#6C7378] uppercase">Vibration</div>
                    <div className="text-sm font-bold text-[#EDE7DC]">{m.vibration} mm/s</div>
                  </div>
                  <div className="bg-[#0A0C0E] rounded-lg p-2.5 border border-[rgba(237,231,220,0.08)]">
                    <div className="text-[10px] text-[#6C7378] uppercase">Current</div>
                    <div className="text-sm font-bold text-[#EDE7DC]">{m.current_amp} A</div>
                  </div>
                  <div className="bg-[#0A0C0E] rounded-lg p-2.5 border border-[rgba(237,231,220,0.08)]">
                    <div className="text-[10px] text-[#6C7378] uppercase">Health</div>
                    <div className="text-sm font-bold text-[#E8913C]">{m.health_score}%</div>
                  </div>
                </div>
              )}

              <div className="mt-3 flex items-center justify-between text-[11px] text-[#6C7378]">
                <span>Last Updated: {m.last_updated || 'Never'}</span>
                {m.is_anomaly && <span className="text-[#E8913C] font-semibold">Anomaly Flagged</span>}
              </div>
            </div>
          );
        })}
      </div>

      {/* Real-time Recharts Sensor History */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-[#E8913C]" />
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">
              Sensor Telemetry Trend — {selectedMachine} ({operatingMode})
            </h2>
          </div>
          <span className="text-xs text-[#6C7378]">Last 25 readings</span>
        </div>

        {history.length === 0 ? (
          <div className="h-60 flex items-center justify-center text-xs text-[#6C7378]">
            No sensor history for {selectedMachine} in {operatingMode} mode yet.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={history}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(237,231,220,0.08)" />
                <XAxis dataKey="time_label" stroke="#9EA5A8" tick={{ fontSize: 10 }} />
                <YAxis stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0A0C0E',
                    border: '1px solid rgba(237,231,220,0.2)',
                    fontSize: '12px',
                    color: '#EDE7DC',
                  }}
                />
                <Line type="monotone" dataKey="temperature" name="Temp (°C)" stroke="#E8913C" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="vibration" name="Vibration (mm/s)" stroke="#38BDF8" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="health_score" name="Health Score" stroke="#34D399" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
