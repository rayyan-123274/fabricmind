import React, { useEffect, useState, useCallback } from 'react';
import { Layers, RefreshCw, ScanSearch } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { api, API_BASE_URL } from '../services/api';

export default function DefectsPage({ onNavigate, onToast }) {
  const [inspections, setInspections] = useState([]);
  const [defectSummary, setDefectSummary] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [inspRes, dashRes] = await Promise.all([
        api.getFabricInspections(20),
        api.getDashboardStats(),
      ]);
      setInspections(inspRes.inspections || []);
      setDefectSummary(dashRes.defect_stats || []);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Defect Analytics Error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [onToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
            <Layers className="w-4 h-4 text-[#E8913C]" />
            Defect Classification Analytics
          </div>
          <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">Defect Detection Analytics</h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Breakdown of Holes, Stains, Tears, Broken Threads, Weaving Defects, and Uneven Patterns logged in MySQL.
          </p>
        </div>

        <div className="flex gap-2.5">
          <button
            type="button"
            onClick={loadData}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC]"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => onNavigate('scanner')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-lg bg-[#E8913C] text-[#0A0C0E]"
          >
            <ScanSearch className="w-3.5 h-3.5" />
            New Scan
          </button>
        </div>
      </div>

      {/* Bar Chart */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-4">Defects by Category</h2>
        {defectSummary.length === 0 ? (
          <div className="py-16 text-center text-xs text-[#6C7378]">
            No defect detections recorded yet. Use the Fabric Scanner to inspect a fabric sample.
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={defectSummary}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(237,231,220,0.08)" />
                <XAxis dataKey="category" stroke="#9EA5A8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#9EA5A8" tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0A0C0E',
                    border: '1px solid rgba(237,231,220,0.2)',
                    fontSize: '12px',
                    color: '#EDE7DC',
                  }}
                />
                <Bar dataKey="count" name="Occurrences" fill="#E8913C" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Recent Processed Thumbnails */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-4">Processed Defect Overlays</h2>
        {inspections.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#6C7378]">No processed overlays available.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {inspections.slice(0, 6).map((insp) => (
              <div
                key={insp.inspection_id}
                className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.12)] rounded-lg overflow-hidden"
              >
                <div className="aspect-video bg-black flex items-center justify-center">
                  {insp.processed_image_url && (
                    <img
                      src={`${API_BASE_URL}${insp.processed_image_url}`}
                      alt={`Inspection ${insp.inspection_id}`}
                      className="max-h-full max-w-full object-contain"
                    />
                  )}
                </div>
                <div className="p-3 text-xs space-y-1">
                  <div className="flex justify-between font-semibold text-[#EDE7DC]">
                    <span>#{insp.inspection_id} • {insp.machine_id || 'Unassigned'}</span>
                    <span className="text-[#E8913C]">{insp.defect_count} defects</span>
                  </div>
                  <div className="text-[11px] text-[#6C7378]">
                    Quality: {insp.quality_score}% • {insp.created_at}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
