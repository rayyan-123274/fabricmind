import React, { useEffect, useState } from 'react';
import { Settings, Cpu, Radio, ShieldCheck, Info } from 'lucide-react';
import { api } from '../services/api';

export default function SettingsPage({ operatingMode, onModeChange, onToast }) {
  const [modelStatus, setModelStatus] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getFabricModelStatus().then(setModelStatus).catch(() => {});
  }, []);

  const switchMode = async (mode) => {
    setSaving(true);
    try {
      await api.setOperatingMode(mode);
      onModeChange(mode);
      onToast?.({
        type: 'success',
        title: `Switched to ${mode === 'hardware' ? 'Real Hardware Mode' : 'Simulation Mode'}`,
        message:
          mode === 'hardware'
            ? 'Listening for ESP32 POST /api/machines/sensor-data.'
            : 'Simulated sensor generator enabled without mixing real hardware logs.',
      });
    } catch (err) {
      onToast?.({ type: 'error', title: 'Mode Update Failed', message: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
          <Settings className="w-4 h-4 text-[#E8913C]" />
          Platform Configuration & Operating Mode
        </div>
        <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">System Settings</h1>
        <p className="text-xs text-[#9EA5A8] mt-1">
          Switch between Hardware Simulation Mode and Real ESP32 Hardware Mode, inspect YOLO model installation status,
          and review ESP32 communication instructions.
        </p>
      </div>

      {/* Mode Switcher */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-4">
        <h2 className="font-display text-base font-bold text-[#EDE7DC]">1. Sensor Data Operating Mode</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <button
            type="button"
            disabled={saving}
            onClick={() => switchMode('simulation')}
            className={`text-left p-4 rounded-xl border transition-all ${
              operatingMode === 'simulation'
                ? 'border-[#E8913C] bg-[#0A0C0E]'
                : 'border-[rgba(237,231,220,0.12)] bg-[#0A0C0E]/50 hover:border-[rgba(237,231,220,0.3)]'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-display font-bold text-sm text-[#EDE7DC]">MODE 1: SIMULATION MODE</span>
              {operatingMode === 'simulation' && (
                <span className="text-[10px] uppercase font-bold text-[#E8913C]">Active</span>
              )}
            </div>
            <p className="text-xs text-[#9EA5A8] leading-relaxed">
              Generates realistic sample temperature, vibration, and electrical current readings when physical ESP32
              hardware is unavailable. All simulated data is tagged <code>simulated</code>.
            </p>
          </button>

          <button
            type="button"
            disabled={saving}
            onClick={() => switchMode('hardware')}
            className={`text-left p-4 rounded-xl border transition-all ${
              operatingMode === 'hardware'
                ? 'border-emerald-400 bg-[#0A0C0E]'
                : 'border-[rgba(237,231,220,0.12)] bg-[#0A0C0E]/50 hover:border-[rgba(237,231,220,0.3)]'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-display font-bold text-sm text-[#EDE7DC]">MODE 2: REAL HARDWARE MODE</span>
              {operatingMode === 'hardware' && (
                <span className="text-[10px] uppercase font-bold text-emerald-400">Active</span>
              )}
            </div>
            <p className="text-xs text-[#9EA5A8] leading-relaxed">
              Displays only live physical readings received from ESP32 nodes via{' '}
              <code>POST /api/machines/sensor-data</code>. Machines without recent ESP32 pings show as Offline.
            </p>
          </button>
        </div>
      </div>

      {/* YOLO Weights Status */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-[#E8913C]" />
          <h2 className="font-display text-base font-bold text-[#EDE7DC]">2. Custom YOLO Textile Model Weights</h2>
        </div>
        {modelStatus ? (
          <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-4 text-xs space-y-2">
            <div>
              Status:{' '}
              <strong className={modelStatus.weights_installed ? 'text-emerald-400' : 'text-[#E8913C]'}>
                {modelStatus.model_version}
              </strong>
            </div>
            <p className="text-[#9EA5A8]">{modelStatus.note}</p>
            <div className="text-[#6C7378]">
              Expected weights location: <code>backend/ml_models/fabric_defect_yolov8.pt</code>
            </div>
          </div>
        ) : (
          <div className="text-xs text-[#6C7378]">Loading model status...</div>
        )}
      </div>

      {/* ESP32 Hardware Integration Summary */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Radio className="w-4 h-4 text-[#2E6B72]" />
          <h2 className="font-display text-base font-bold text-[#EDE7DC]">3. ESP32 Hardware Endpoint Guide</h2>
        </div>
        <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-4 text-xs space-y-2 text-[#9EA5A8]">
          <div className="flex items-center gap-2 text-[#EDE7DC]">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>
              Endpoint: <code>POST /api/machines/sensor-data</code> (requires <code>X-API-Key</code> header from{' '}
              <code>backend/.env</code>)
            </span>
          </div>
          <div className="flex items-start gap-2">
            <Info className="w-4 h-4 text-[#E8913C] shrink-0 mt-0.5" />
            <span>
              Wi-Fi credentials and API secrets stay strictly in <code>hardware/esp32/fabricmind_esp32.ino</code> and{' '}
              <code>backend/.env</code> — never in frontend JavaScript.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
