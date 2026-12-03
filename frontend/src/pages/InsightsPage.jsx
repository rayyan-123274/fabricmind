import React, { useEffect, useState, useCallback } from 'react';
import { Sparkles, RefreshCw, Link2 } from 'lucide-react';
import { api } from '../services/api';

export default function InsightsPage({ onToast }) {
  const [insights, setInsights] = useState([]);
  const [loading, setLoading] = useState(true);
  const [correlating, setCorrelating] = useState(false);

  const loadInsights = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getInsights();
      setInsights(res.insights || []);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Insights Error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [onToast]);

  useEffect(() => {
    loadInsights();
  }, [loadInsights]);

  const runCorrelation = async () => {
    setCorrelating(true);
    try {
      const res = await api.correlateInsights();
      onToast?.({
        type: 'success',
        title: 'Correlation Analysis Complete',
        message: `Evaluated ${res.generated_count} machine-defect association(s).`,
      });
      loadInsights();
    } catch (err) {
      onToast?.({ type: 'error', title: 'Correlation Failed', message: err.message });
    } finally {
      setCorrelating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
            <Sparkles className="w-4 h-4 text-[#E8913C]" />
            Machine Health × Fabric Quality Correlation
          </div>
          <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">AI Manufacturing Insights</h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Connects Machine ID, Production Batch, Fabric Defect Categories, and Sensor Anomalies to surface temporal
            associations — without claiming unproven causation.
          </p>
        </div>

        <div className="flex gap-2.5">
          <button
            type="button"
            onClick={loadInsights}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC]"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            type="button"
            disabled={correlating}
            onClick={runCorrelation}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider rounded-lg bg-[#E8913C] text-[#0A0C0E] hover:bg-[#d8802b] disabled:opacity-50"
          >
            <Link2 className="w-3.5 h-3.5" />
            {correlating ? 'Correlating...' : 'Run Correlation Scan'}
          </button>
        </div>
      </div>

      {insights.length === 0 ? (
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-12 text-center space-y-2">
          <Sparkles className="w-7 h-7 text-[#E8913C] mx-auto opacity-70" />
          <div className="text-sm font-semibold text-[#EDE7DC]">No Manufacturing Insights Generated Yet</div>
          <p className="text-xs text-[#6C7378] max-w-lg mx-auto">
            To generate an insight, record abnormal sensor readings on a machine (e.g., LOOM-002 via Machine Health
            Simulation) and inspect a fabric sample assigned to the same machine in Fabric Scanner, then click{' '}
            <strong className="text-[#EDE7DC]">Run Correlation Scan</strong>.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {insights.map((ins) => (
            <div
              key={ins.id}
              className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[rgba(237,231,220,0.1)] pb-3">
                <div className="flex items-center gap-2.5">
                  <span className="px-2.5 py-1 rounded bg-[#0A0C0E] border border-[#E8913C]/50 text-xs font-bold text-[#E8913C]">
                    {ins.machine_id}
                  </span>
                  <span className="text-xs text-[#9EA5A8]">Batch: {ins.batch_id || 'Active Run'}</span>
                </div>
                <span className="text-[11px] uppercase tracking-wider font-semibold text-[#2E6B72]">
                  {ins.correlation_strength}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="bg-[#0A0C0E] rounded-lg p-3.5 border border-[rgba(237,231,220,0.08)]">
                  <div className="text-[10px] uppercase tracking-wider text-[#6C7378] mb-1">Defect Category</div>
                  <div className="font-semibold text-[#EDE7DC]">{ins.defect_category}</div>
                </div>
                <div className="bg-[#0A0C0E] rounded-lg p-3.5 border border-[rgba(237,231,220,0.08)]">
                  <div className="text-[10px] uppercase tracking-wider text-[#6C7378] mb-1">Machine Condition</div>
                  <div className="font-semibold text-[#E8913C]">{ins.machine_condition}</div>
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <div>
                  <span className="text-[10px] uppercase tracking-wider text-[#9EA5A8]">Possible Relationship</span>
                  <p className="text-[#EDE7DC] leading-relaxed mt-0.5">{ins.relationship_summary}</p>
                </div>
                <div>
                  <span className="text-[10px] uppercase tracking-wider text-[#E8913C]">AI Recommendation</span>
                  <p className="text-[#9EA5A8] leading-relaxed mt-0.5">{ins.ai_recommendation}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
