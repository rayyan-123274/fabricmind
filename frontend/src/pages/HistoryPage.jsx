import React, { useEffect, useState, useCallback } from 'react';
import { History, Download, RefreshCw, Search } from 'lucide-react';
import { api, API_BASE_URL } from '../services/api';

export default function HistoryPage({ onToast }) {
  const [inspections, setInspections] = useState([]);
  const [legacyHistory, setLegacyHistory] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedInsp, setSelectedInsp] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [inspRes, legRes] = await Promise.all([
        api.getFabricInspections(40),
        api.getRecentHistory(search),
      ]);
      setInspections(inspRes.inspections || []);
      setLegacyHistory(legRes.defects || []);
    } catch (err) {
      onToast?.({ type: 'error', title: 'History Load Error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [search, onToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const filteredInspections = inspections.filter((i) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      String(i.inspection_id).includes(q) ||
      (i.machine_id || '').toLowerCase().includes(q) ||
      (i.batch_id || '').toLowerCase().includes(q) ||
      (i.fabric_type || '').toLowerCase().includes(q) ||
      (i.inspection_status || '').toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div>
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
            <History className="w-4 h-4 text-[#E8913C]" />
            MySQL Persistent Archive
          </div>
          <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">Inspection History</h1>
          <p className="text-xs text-[#9EA5A8] mt-1">
            Search all fabric inspections and defect events by Machine ID, Batch ID, or Timestamp, and download full JSON
            reports.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-[#6C7378] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search machine, batch, status..."
              className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg pl-8 pr-3 py-2 text-xs text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
            />
          </div>
          <button
            type="button"
            onClick={loadAll}
            className="p-2 rounded-lg border border-[rgba(237,231,220,0.2)] text-[#EDE7DC]"
            aria-label="Refresh history"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Selected Side-by-Side Viewer */}
      {selectedInsp && (
        <div className="bg-[#101317] border border-[#E8913C]/60 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold text-[#EDE7DC]">
              Inspection #{selectedInsp.inspection_id} • {selectedInsp.machine_id || 'N/A'} ({selectedInsp.created_at})
            </h2>
            <button
              type="button"
              onClick={() => setSelectedInsp(null)}
              className="text-xs text-[#9EA5A8] hover:text-[#EDE7DC]"
            >
              Close Preview
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-[#0A0C0E] rounded-lg p-2 border border-[rgba(237,231,220,0.1)]">
              <div className="text-[10px] uppercase text-[#6C7378] mb-1">Original Image</div>
              <img
                src={`${API_BASE_URL}${selectedInsp.original_image_url}`}
                alt="Original"
                className="max-h-64 mx-auto object-contain"
              />
            </div>
            <div className="bg-[#0A0C0E] rounded-lg p-2 border border-[rgba(237,231,220,0.1)]">
              <div className="text-[10px] uppercase text-[#E8913C] mb-1">Segmented Defect Overlay</div>
              <img
                src={`${API_BASE_URL}${selectedInsp.processed_image_url}`}
                alt="Processed"
                className="max-h-64 mx-auto object-contain"
              />
            </div>
          </div>
          {selectedInsp.defects && selectedInsp.defects.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 pt-2">
              {selectedInsp.defects.map((d, idx) => (
                <div
                  key={d.id || idx}
                  className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-md px-3 py-2 text-xs flex items-center justify-between gap-2"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="w-2.5 h-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: d.color_hex || '#E8913C' }}
                    />
                    <div className="truncate">
                      <div className="font-semibold text-[#EDE7DC] truncate">#{idx + 1} {d.category}</div>
                      <div className="text-[10px] text-[#6C7378]">
                        ({d.bbox_x}, {d.bbox_y}) • {d.bbox_w}×{d.bbox_h}px
                      </div>
                    </div>
                  </div>
                  <span className="text-[#E8913C] font-semibold shrink-0">{d.confidence}%</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Fabric Inspections Table */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-4">Fabric Scanner Reports</h2>
        {filteredInspections.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#6C7378]">
            No matching records in `fabric_inspections`.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[10px] uppercase tracking-wider text-[#6C7378] border-b border-[rgba(237,231,220,0.1)]">
                <tr>
                  <th className="py-2.5 pr-3">ID</th>
                  <th className="py-2.5 pr-3">Machine / Batch</th>
                  <th className="py-2.5 pr-3">Fabric</th>
                  <th className="py-2.5 pr-3">Defects</th>
                  <th className="py-2.5 pr-3">Quality</th>
                  <th className="py-2.5 pr-3">Timestamp</th>
                  <th className="py-2.5">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[rgba(237,231,220,0.06)]">
                {filteredInspections.map((i) => (
                  <tr key={i.inspection_id}>
                    <td className="py-3 pr-3 font-semibold text-[#EDE7DC]">#{i.inspection_id}</td>
                    <td className="py-3 pr-3 text-[#EDE7DC]">
                      {i.machine_id || '—'} • <span className="text-[#9EA5A8]">{i.batch_id || '—'}</span>
                    </td>
                    <td className="py-3 pr-3 text-[#9EA5A8]">{i.fabric_type}</td>
                    <td className="py-3 pr-3 text-[#E8913C] font-semibold">{i.defect_count}</td>
                    <td className="py-3 pr-3 text-[#EDE7DC]">{i.quality_score}% ({i.inspection_status})</td>
                    <td className="py-3 pr-3 text-[#6C7378]">{i.created_at}</td>
                    <td className="py-3 flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedInsp(i)}
                        className="px-2.5 py-1 rounded border border-[rgba(237,231,220,0.2)] text-[11px] text-[#EDE7DC] hover:border-[#E8913C]"
                      >
                        View
                      </button>
                      <a
                        href={api.getReportDownloadUrl(i.inspection_id)}
                        download={`fabricmind_inspection_${i.inspection_id}.json`}
                        className="p-1.5 rounded border border-[rgba(237,231,220,0.2)] text-[#9EA5A8] hover:text-[#EDE7DC]"
                        title="Download Report"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Preserved Legacy defect_predictions Table */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-1">
          Legacy Defect Events (`defect_predictions`)
        </h2>
        <p className="text-[11px] text-[#6C7378] mb-4">Preserved historical events searchable by machine number.</p>
        {legacyHistory.length === 0 ? (
          <div className="py-6 text-center text-xs text-[#6C7378]">No matching records.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-[10px] uppercase tracking-wider text-[#6C7378] border-b border-[rgba(237,231,220,0.1)]">
                <tr>
                  <th className="py-2 pr-3">ID</th>
                  <th className="py-2 pr-3">Machine</th>
                  <th className="py-2 pr-3">Image</th>
                  <th className="py-2 pr-3">Defect</th>
                  <th className="py-2 pr-3">Confidence</th>
                  <th className="py-2">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[rgba(237,231,220,0.06)]">
                {legacyHistory.map((d) => (
                  <tr key={d.id}>
                    <td className="py-2.5 pr-3 text-[#EDE7DC]">#{d.id}</td>
                    <td className="py-2.5 pr-3 text-[#E8913C]">{d.machine_number || 'LOOM-001'}</td>
                    <td className="py-2.5 pr-3 text-[#9EA5A8]">{d.image_name}</td>
                    <td className="py-2.5 pr-3 text-[#EDE7DC]">{d.predicted_defect}</td>
                    <td className="py-2.5 pr-3 text-[#9EA5A8]">{d.confidence}%</td>
                    <td className="py-2.5 text-[#6C7378]">{d.created_at}</td>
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
