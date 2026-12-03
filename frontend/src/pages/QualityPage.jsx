import React, { useState, useEffect, useCallback } from 'react';
import { Sparkles, CheckCircle2, AlertTriangle, RefreshCw } from 'lucide-react';
import { api } from '../services/api';

const PRESETS = [
  { label: 'Cotton Calico 180', fabric_type: 'Cotton', gsm: 180, temperature: 30, humidity: 65, machine_speed: 1200 },
  { label: 'Raw Silk 95', fabric_type: 'Silk', gsm: 95, temperature: 25, humidity: 55, machine_speed: 900 },
  { label: 'Merino Serge 260', fabric_type: 'Wool', gsm: 260, temperature: 22, humidity: 70, machine_speed: 850 },
  { label: 'High Speed Stress', fabric_type: 'Polyester', gsm: 200, temperature: 43, humidity: 88, machine_speed: 1600 },
];

export default function QualityPage({ onToast }) {
  const [form, setForm] = useState({
    fabric_type: 'Cotton',
    gsm: 180,
    temperature: 30,
    humidity: 65,
    machine_speed: 1200,
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const loadHistory = useCallback(async () => {
    try {
      const data = await api.getRecentHistory();
      if (data.success) setHistory(data.quality || []);
    } catch {
      // silent
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult(null);
    try {
      const data = await api.predictQuality({
        fabric_type: form.fabric_type,
        gsm: Number(form.gsm),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        machine_speed: Number(form.machine_speed),
      });
      setResult(data);
      onToast?.({
        type: data.predicted_quality === 'Good' ? 'success' : 'warning',
        title: `Quality Prediction: ${data.predicted_quality}`,
        message: `Record #${data.id} saved to MySQL quality_predictions.`,
      });
      loadHistory();
    } catch (err) {
      onToast?.({ type: 'error', title: 'Prediction Failed', message: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
          <Sparkles className="w-4 h-4 text-[#E8913C]" />
          Random Forest Classifier (fabricmind_model.joblib)
        </div>
        <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">Fabric Quality Prediction</h1>
        <p className="text-xs text-[#9EA5A8] mt-1">
          Evaluate production parameters (fabric substrate, GSM density, ambient temperature, humidity, machine speed)
          using the existing trained Scikit-learn model and persist results to MySQL.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="text-[11px] uppercase tracking-[0.12em] text-[#9EA5A8] mb-3">Quick Parameter Presets</div>
          <div className="flex flex-wrap gap-2 mb-5">
            {PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() =>
                  setForm({
                    fabric_type: p.fabric_type,
                    gsm: p.gsm,
                    temperature: p.temperature,
                    humidity: p.humidity,
                    machine_speed: p.machine_speed,
                  })
                }
                className="px-3 py-1.5 text-[11px] rounded-md border border-[rgba(237,231,220,0.15)] text-[#9EA5A8] hover:text-[#EDE7DC] hover:border-[#E8913C] transition-colors"
              >
                {p.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                Fabric Type
              </label>
              <select
                value={form.fabric_type}
                onChange={(e) => setForm({ ...form, fabric_type: e.target.value })}
                className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3.5 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
              >
                <option value="Cotton">Cotton</option>
                <option value="Polyester">Polyester</option>
                <option value="Silk">Silk</option>
                <option value="Wool">Wool</option>
                <option value="Blended">Blended</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                  Density (GSM)
                </label>
                <input
                  type="number"
                  min="1"
                  required
                  value={form.gsm}
                  onChange={(e) => setForm({ ...form, gsm: e.target.value })}
                  className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3.5 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                  Machine Speed (m/min)
                </label>
                <input
                  type="number"
                  min="1"
                  required
                  value={form.machine_speed}
                  onChange={(e) => setForm({ ...form, machine_speed: e.target.value })}
                  className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3.5 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                  Temperature (°C)
                </label>
                <input
                  type="number"
                  required
                  value={form.temperature}
                  onChange={(e) => setForm({ ...form, temperature: e.target.value })}
                  className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3.5 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                  Humidity (% RH)
                </label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  required
                  value={form.humidity}
                  onChange={(e) => setForm({ ...form, humidity: e.target.value })}
                  className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3.5 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-lg bg-[#E8913C] text-[#0A0C0E] font-semibold text-xs uppercase tracking-wider hover:bg-[#d8802b] transition-colors disabled:opacity-50"
            >
              {loading ? 'Running Random Forest Inference...' : 'Predict Fabric Quality'}
            </button>
          </form>

          {result && (
            <div className="mt-5 border border-[rgba(237,231,220,0.18)] rounded-lg p-4 bg-[#0A0C0E]">
              <div className="text-[11px] uppercase tracking-wider text-[#6C7378]">
                Result • Record #{result.id}
              </div>
              <div className="flex items-center gap-2 mt-1">
                {result.predicted_quality === 'Good' ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                ) : (
                  <AlertTriangle className="w-5 h-5 text-[#E8913C]" />
                )}
                <span className="font-display text-xl font-bold text-[#EDE7DC]">
                  {result.predicted_quality}
                </span>
              </div>
              <p className="text-xs text-[#9EA5A8] mt-1">{result.message}</p>
            </div>
          )}
        </div>

        {/* Recent Quality Predictions Table */}
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">Recent Quality Predictions</h2>
            <button
              type="button"
              onClick={loadHistory}
              className="text-xs text-[#9EA5A8] hover:text-[#EDE7DC] inline-flex items-center gap-1"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>
          {history.length === 0 ? (
            <div className="py-12 text-center text-xs text-[#6C7378]">No predictions stored yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-[10px] uppercase tracking-wider text-[#6C7378] border-b border-[rgba(237,231,220,0.1)]">
                  <tr>
                    <th className="py-2 pr-3">ID</th>
                    <th className="py-2 pr-3">Fabric</th>
                    <th className="py-2 pr-3">GSM / Speed</th>
                    <th className="py-2">Prediction</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[rgba(237,231,220,0.06)]">
                  {history.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2.5 pr-3 text-[#EDE7DC] font-semibold">#{item.id}</td>
                      <td className="py-2.5 pr-3 text-[#9EA5A8]">{item.fabric_type}</td>
                      <td className="py-2.5 pr-3 text-[#9EA5A8]">
                        {item.gsm} GSM • {item.machine_speed} m/min
                      </td>
                      <td className="py-2.5">
                        <span
                          className={`font-semibold ${
                            item.predicted_quality === 'Good' ? 'text-emerald-400' : 'text-[#E8913C]'
                          }`}
                        >
                          {item.predicted_quality}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
