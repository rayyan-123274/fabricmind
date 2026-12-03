import React, { useEffect, useState, useCallback } from 'react';
import { Wrench, AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';
import { api } from '../services/api';

export default function MaintenancePage({ onToast }) {
  const [history, setHistory] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getMaintenanceHistory();
      setHistory(res.history || []);
      setAlerts(res.alerts || []);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Maintenance Load Error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [onToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAck = async (alertId) => {
    try {
      await api.acknowledgeAlert(alertId);
      onToast?.({ type: 'success', title: 'Alert Acknowledged', message: `Alert #${alertId} marked acknowledged.` });
      loadData();
    } catch (err) {
      onToast?.({ type: 'error', title: 'Action Failed', message: err.message });
    }
  };

  const handleResolve = async (recordId) => {
    try {
      await api.resolveMaintenance(recordId);
      onToast?.({ type: 'success', title: 'Maintenance Logged', message: `Record #${recordId} marked completed.` });
      loadData();
    } catch (err) {
      onToast?.({ type: 'error', title: 'Action Failed', message: err.message });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
            <Wrench className="w-4 h-4 text-[#E8913C]" />
            Anomaly Pattern Analysis & Maintenance Log
          </div>
          <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">AI Predictive Maintenance</h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Flags abnormal vibration, thermal drift, and load anomalies requiring inspection — with actionable operator
            recommendations. (Does not claim exact failure dates without validated failure-run historical data.)
          </p>
        </div>

        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC]"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Active Alerts */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-4">Machine Alerts</h2>
        {alerts.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#6C7378]">
            No machine alerts yet. Run a sensor simulation tick or send ESP32 telemetry above warning thresholds.
          </div>
        ) : (
          <div className="space-y-3">
            {alerts.map((a) => (
              <div
                key={a.id}
                className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <AlertTriangle
                      className={`w-4 h-4 ${a.severity === 'critical' ? 'text-red-400' : 'text-[#E8913C]'}`}
                    />
                    <span className="font-display font-bold text-sm text-[#EDE7DC]">
                      {a.machine_id} • {a.alert_type}
                    </span>
                    <span className="text-[10px] uppercase px-2 py-0.5 rounded border border-[rgba(237,231,220,0.15)] text-[#9EA5A8]">
                      {a.data_source}
                    </span>
                  </div>
                  <p className="text-xs text-[#9EA5A8]">{a.message}</p>
                  <p className="text-xs text-[#EDE7DC]">
                    <strong className="text-[#E8913C]">Recommendation:</strong> {a.recommendation}
                  </p>
                  <div className="text-[10px] text-[#6C7378]">{a.created_at}</div>
                </div>

                {a.acknowledged ? (
                  <span className="inline-flex items-center gap-1.5 text-xs text-emerald-400 shrink-0">
                    <CheckCircle2 className="w-4 h-4" /> Acknowledged
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={() => handleAck(a.id)}
                    className="px-3.5 py-2 rounded-lg border border-[#E8913C]/60 text-xs font-semibold text-[#E8913C] hover:bg-[#E8913C] hover:text-[#0A0C0E] transition-colors shrink-0"
                  >
                    Acknowledge
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Maintenance History Table */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-4">Maintenance History Log</h2>
        {history.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#6C7378]">No maintenance history records yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[10px] uppercase tracking-wider text-[#6C7378] border-b border-[rgba(237,231,220,0.1)]">
                <tr>
                  <th className="py-2.5 pr-3">ID</th>
                  <th className="py-2.5 pr-3">Machine</th>
                  <th className="py-2.5 pr-3">Issue Summary</th>
                  <th className="py-2.5 pr-3">Recommendation</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[rgba(237,231,220,0.06)]">
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="py-3 pr-3 font-semibold text-[#EDE7DC]">#{h.id}</td>
                    <td className="py-3 pr-3 font-semibold text-[#E8913C]">{h.machine_id}</td>
                    <td className="py-3 pr-3 text-[#EDE7DC]">{h.issue_summary}</td>
                    <td className="py-3 pr-3 text-[#9EA5A8] max-w-md">{h.recommendation}</td>
                    <td className="py-3 pr-3">
                      <span
                        className={`text-[11px] font-semibold ${
                          h.action_taken === 'Completed by Operator' ? 'text-emerald-400' : 'text-[#E8913C]'
                        }`}
                      >
                        {h.action_taken}
                      </span>
                    </td>
                    <td className="py-3">
                      {h.action_taken !== 'Completed by Operator' && (
                        <button
                          type="button"
                          onClick={() => handleResolve(h.id)}
                          className="px-2.5 py-1 rounded border border-[rgba(237,231,220,0.2)] text-[11px] text-[#EDE7DC] hover:border-emerald-400"
                        >
                          Mark Done
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
