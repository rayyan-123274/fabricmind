import React, { useEffect, useState, useCallback } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Factory,
  Layers,
  RefreshCw,
  ScanSearch,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from 'recharts';
import { api } from '../services/api';

export default function OverviewPage({ onNavigate, onToast, operatingMode }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Dashboard Load Failed', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [onToast]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard, operatingMode]);

  if (loading && !stats) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-24 rounded-xl bg-[#101317] border border-[rgba(237,231,220,0.1)]" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="h-28 rounded-xl bg-[#101317] border border-[rgba(237,231,220,0.1)]" />
          ))}
        </div>
      </div>
    );
  }

  const kpis = stats?.kpis || {};
  const kpiCards = [
    {
      label: 'Total Production',
      value: `${(kpis.total_production || 0).toLocaleString()} m`,
      icon: Factory,
      accent: 'text-[#EDE7DC]',
      sub: 'Active MySQL batches',
    },
    {
      label: 'Total Machines',
      value: kpis.total_machines ?? 0,
      icon: Cpu,
      accent: 'text-[#EDE7DC]',
      sub: 'Registered looms',
    },
    {
      label: 'Healthy Machines',
      value: kpis.healthy_machines ?? 0,
      icon: CheckCircle2,
      accent: 'text-emerald-400',
      sub: 'Normal operating range',
    },
    {
      label: 'Machines Under Warning',
      value: kpis.warning_machines ?? 0,
      icon: AlertTriangle,
      accent: 'text-[#E8913C]',
      sub: 'Inspection advised',
    },
    {
      label: 'Critical Machines',
      value: kpis.critical_machines ?? 0,
      icon: ShieldAlert,
      accent: 'text-red-400',
      sub: 'Immediate attention',
    },
    {
      label: 'Total Fabric Inspections',
      value: kpis.total_inspections ?? 0,
      icon: ScanSearch,
      accent: 'text-[#EDE7DC]',
      sub: 'CV & YOLO scans saved',
    },
    {
      label: 'Defects Detected',
      value: kpis.defects_detected ?? 0,
      icon: Layers,
      accent: 'text-[#E8913C]',
      sub: 'Across all batches',
    },
    {
      label: 'Production Quality %',
      value: `${kpis.production_quality_pct ?? 0}%`,
      icon: Activity,
      accent: 'text-[#2E6B72]',
      sub: 'DB quality composite',
    },
  ];

  const prodSeries = stats?.production_series || [];
  const healthSeries = stats?.machine_health_series || [];
  const defectStats = stats?.defect_stats || [];
  const recentInspections = stats?.recent_inspections || [];
  const recentAlerts = stats?.recent_alerts || [];
  const recentInsights = stats?.recent_insights || [];

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
            <span className="w-2 h-2 rounded-full bg-[#E8913C]" />
            Real-Time Manufacturing Telemetry
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-[#EDE7DC] mt-1">
            Operations Overview
          </h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Live metrics aggregated directly from MySQL (<code className="text-[#E8913C]">fabricmind</code>). Mode:{' '}
            <span className="uppercase font-semibold text-[#EDE7DC]">{stats?.operating_mode || operatingMode}</span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={loadDashboard}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC] hover:border-[#E8913C] transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh Data
          </button>
          <button
            type="button"
            onClick={() => onNavigate('scanner')}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg bg-[#E8913C] text-[#0A0C0E] hover:bg-[#d8802b] transition-colors"
          >
            <ScanSearch className="w-3.5 h-3.5" />
            Scan Fabric
          </button>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-4 hover:border-[rgba(237,231,220,0.28)] transition-colors"
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] uppercase tracking-[0.12em] text-[#9EA5A8]">{card.label}</span>
                <Icon className={`w-4 h-4 ${card.accent}`} />
              </div>
              <div className={`font-display text-2xl font-bold mt-2 ${card.accent}`}>{card.value}</div>
              <div className="text-[11px] text-[#6C7378] mt-1">{card.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Charts Row: Production Analytics & Machine Health */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-display text-base font-bold text-[#EDE7DC]">Production Analytics (Meters)</h2>
              <p className="text-xs text-[#6C7378]">Produced vs Target volume by batch</p>
            </div>
            <span className="text-[10px] uppercase tracking-widest text-[#9EA5A8]">MySQL Batches</span>
          </div>

          {prodSeries.length === 0 ? (
            <div className="h-60 flex items-center justify-center text-xs text-[#6C7378]">
              No production batches available.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={prodSeries} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(237,231,220,0.08)" />
                  <XAxis dataKey="machine" stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0A0C0E',
                      border: '1px solid rgba(237,231,220,0.2)',
                      fontSize: '12px',
                      color: '#EDE7DC',
                    }}
                  />
                  <Bar dataKey="produced" name="Produced (m)" fill="#E8913C" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="target" name="Target (m)" fill="#2E6B72" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-display text-base font-bold text-[#EDE7DC]">Machine Health Scores (0–100)</h2>
              <p className="text-xs text-[#6C7378]">Isolation Forest & threshold composite scores</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('machines')}
              className="text-[11px] uppercase tracking-wider text-[#E8913C] hover:underline"
            >
              Live Monitor →
            </button>
          </div>

          {healthSeries.length === 0 ? (
            <div className="h-60 flex items-center justify-center text-xs text-[#6C7378]">
              No machine health data recorded yet.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={healthSeries} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(237,231,220,0.08)" />
                  <XAxis dataKey="machine_id" stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0A0C0E',
                      border: '1px solid rgba(237,231,220,0.2)',
                      fontSize: '12px',
                      color: '#EDE7DC',
                    }}
                  />
                  <Bar dataKey="health_score" name="Health Score" radius={[4, 4, 0, 0]}>
                    {healthSeries.map((entry, idx) => (
                      <Cell
                        key={idx}
                        fill={
                          entry.status === 'Critical'
                            ? '#EF4444'
                            : entry.status === 'Warning'
                            ? '#E8913C'
                            : '#2E6B72'
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Defect Statistics & AI Manufacturing Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">Fabric Defect Statistics</h2>
            <button
              type="button"
              onClick={() => onNavigate('defects')}
              className="text-[11px] uppercase tracking-wider text-[#E8913C] hover:underline"
            >
              Details →
            </button>
          </div>
          {defectStats.length === 0 ? (
            <div className="py-12 text-center text-xs text-[#6C7378]">
              No fabric defects logged yet. Scan an image in Fabric Scanner to populate statistics.
            </div>
          ) : (
            <div className="space-y-3">
              {defectStats.map((d) => (
                <div
                  key={d.category}
                  className="flex items-center justify-between border border-[rgba(237,231,220,0.08)] rounded-lg px-3.5 py-2.5 bg-[#0A0C0E]"
                >
                  <div>
                    <div className="text-xs font-semibold text-[#EDE7DC]">{d.category}</div>
                    <div className="text-[11px] text-[#6C7378]">Avg confidence: {d.avg_confidence}%</div>
                  </div>
                  <span className="font-display text-lg font-bold text-[#E8913C]">{d.count}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-2 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-[#E8913C]" />
              <h2 className="font-display text-base font-bold text-[#EDE7DC]">AI Manufacturing Insights</h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('insights')}
              className="text-[11px] uppercase tracking-wider text-[#E8913C] hover:underline"
            >
              View All Insights →
            </button>
          </div>

          {recentInsights.length === 0 ? (
            <div className="py-12 text-center text-xs text-[#6C7378]">
              No cross-module correlations recorded yet. Run sensor simulation and inspect a fabric sample on the same machine to generate AI Manufacturing Insights.
            </div>
          ) : (
            <div className="space-y-3">
              {recentInsights.map((ins) => (
                <div
                  key={ins.id}
                  className="border border-[rgba(237,231,220,0.1)] rounded-lg p-3.5 bg-[#0A0C0E]"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-xs font-semibold text-[#E8913C]">
                      {ins.machine_id} • {ins.defect_category}
                    </span>
                    <span className="text-[10px] uppercase tracking-wider text-[#9EA5A8]">
                      {ins.correlation_strength}
                    </span>
                  </div>
                  <p className="text-xs text-[#EDE7DC] leading-relaxed">{ins.relationship_summary}</p>
                  <p className="text-[11px] text-[#9EA5A8] mt-1.5">
                    <strong className="text-[#EDE7DC]">Recommendation:</strong> {ins.ai_recommendation}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Recent Inspection History & Recent Machine Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">Recent Inspection History</h2>
            <button
              type="button"
              onClick={() => onNavigate('history')}
              className="text-[11px] uppercase tracking-wider text-[#E8913C] hover:underline"
            >
              Full History →
            </button>
          </div>
          {recentInspections.length === 0 ? (
            <div className="py-10 text-center text-xs text-[#6C7378]">
              No fabric inspections recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-[10px] uppercase tracking-wider text-[#6C7378] border-b border-[rgba(237,231,220,0.1)]">
                  <tr>
                    <th className="py-2 pr-3">ID</th>
                    <th className="py-2 pr-3">Machine</th>
                    <th className="py-2 pr-3">Defects</th>
                    <th className="py-2 pr-3">Quality</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[rgba(237,231,220,0.06)]">
                  {recentInspections.map((r) => (
                    <tr key={r.inspection_id}>
                      <td className="py-2.5 pr-3 font-semibold text-[#EDE7DC]">#{r.inspection_id}</td>
                      <td className="py-2.5 pr-3 text-[#9EA5A8]">{r.machine_id || '—'}</td>
                      <td className="py-2.5 pr-3 text-[#EDE7DC]">{r.defect_count}</td>
                      <td className="py-2.5 pr-3 text-[#EDE7DC]">{r.quality_score}%</td>
                      <td className="py-2.5">
                        <span
                          className={`text-[11px] font-semibold ${
                            r.inspection_status === 'Pass'
                              ? 'text-emerald-400'
                              : r.inspection_status === 'Fail'
                              ? 'text-red-400'
                              : 'text-[#E8913C]'
                          }`}
                        >
                          {r.inspection_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">Recent Machine Alerts</h2>
            <button
              type="button"
              onClick={() => onNavigate('maintenance')}
              className="text-[11px] uppercase tracking-wider text-[#E8913C] hover:underline"
            >
              Maintenance →
            </button>
          </div>
          {recentAlerts.length === 0 ? (
            <div className="py-10 text-center text-xs text-[#6C7378]">
              No active machine alerts recorded.
            </div>
          ) : (
            <div className="space-y-2.5">
              {recentAlerts.map((a) => (
                <div
                  key={a.id}
                  className="border border-[rgba(237,231,220,0.08)] rounded-lg p-3 bg-[#0A0C0E]"
                >
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-semibold text-[#EDE7DC]">
                      {a.machine_id} — {a.alert_type}
                    </span>
                    <span
                      className={`text-[10px] uppercase font-bold ${
                        a.severity === 'critical' ? 'text-red-400' : 'text-[#E8913C]'
                      }`}
                    >
                      {a.severity} • {a.data_source}
                    </span>
                  </div>
                  <p className="text-[11px] text-[#9EA5A8]">{a.recommendation}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
