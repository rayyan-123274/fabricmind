import React, { useState } from 'react';
import { Bot, Send, BookOpen, ShieldAlert, Wrench } from 'lucide-react';
import { api } from '../services/api';

const QUICK_TOPICS = [
  'High vibration anomaly (> 4.5 mm/s RMS) on main bearing shaft ERR-VIB-401',
  'Main drive motor thermal overheat protocol ERR-THM-204',
  'Electronic Let-off warp tension spike recovery ERR-WRP-102',
  'Central lubrication pressure loss ERR-LUB-505',
  'Areal density GSM and electronic take-up pick calibration',
];

export default function AssistantPage({ onToast }) {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(null);

  const runQuery = async (customQ) => {
    const q = (customQ ?? question).trim();
    if (!q) return;
    if (customQ) setQuestion(customQ);
    setLoading(true);
    try {
      const data = await api.queryAssistant(q);
      setResponse(data);
    } catch (err) {
      onToast?.({ type: 'error', title: 'Assistant Error', message: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
          <Bot className="w-4 h-4 text-[#E8913C]" />
          Local Knowledge-Based RAG System (Zero Paid AI APIs)
        </div>
        <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">AI Maintenance Assistant</h1>
        <p className="text-xs text-[#9EA5A8] mt-1">
          Retrieves step-by-step operator repair runbooks, error code manuals, required tools, preventive maintenance
          guides, and recent machine maintenance history directly from local documentation & MySQL.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-3">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#9EA5A8]">
            <BookOpen className="w-4 h-4 text-[#E8913C]" />
            Loom Manuals & Error Codes
          </div>
          <div className="space-y-2">
            {QUICK_TOPICS.map((topic) => (
              <button
                key={topic}
                type="button"
                onClick={() => runQuery(topic)}
                className="w-full text-left p-3 rounded-lg bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] hover:border-[#E8913C] text-xs text-[#EDE7DC] transition-colors"
              >
                {topic}
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              runQuery();
            }}
            className="flex gap-2.5"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about vibration anomalies, ERR-VIB-401, overheating, warp tension..."
              className="flex-1 bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-4 py-2.5 text-sm text-[#EDE7DC] focus:outline-none focus:border-[#E8913C]"
            />
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#E8913C] text-[#0A0C0E] font-semibold text-xs uppercase tracking-wider hover:bg-[#d8802b] disabled:opacity-50"
            >
              <Send className="w-3.5 h-3.5" />
              {loading ? 'Searching...' : 'Ask'}
            </button>
          </form>

          {!response ? (
            <div className="py-16 text-center text-xs text-[#6C7378]">
              Select a loom manual topic on the left or enter a troubleshooting question above.
            </div>
          ) : (
            <div className="space-y-4 bg-[#0A0C0E] border border-[rgba(237,231,220,0.12)] rounded-xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[rgba(237,231,220,0.1)] pb-3">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded border border-[#E8913C] text-[#E8913C] text-xs font-bold">
                    {response.error_code}
                  </span>
                  <span className="text-[11px] uppercase tracking-wider text-[#9EA5A8]">{response.doc_type}</span>
                </div>
                <span className="text-xs text-[#9EA5A8]">
                  Match Relevance: <strong className="text-[#E8913C]">{response.relevance_score}%</strong>
                </span>
              </div>

              <div>
                <h2 className="font-display text-lg font-bold text-[#EDE7DC]">{response.title}</h2>
                <p className="text-xs text-[#9EA5A8] mt-1">{response.summary}</p>
              </div>

              {response.steps && (
                <div className="space-y-2 pt-2">
                  <div className="text-[11px] uppercase tracking-wider font-semibold text-[#E8913C]">
                    Step-by-Step Troubleshooting & Repair
                  </div>
                  {response.steps.map((step, i) => (
                    <div
                      key={i}
                      className="flex items-start gap-2.5 text-xs text-[#EDE7DC] border-b border-[rgba(237,231,220,0.06)] pb-2"
                    >
                      <span className="font-bold text-[#E8913C]">[{i + 1}]</span>
                      <span className="leading-relaxed">{step}</span>
                    </div>
                  ))}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 text-xs">
                {response.tools_required && (
                  <div className="bg-[#101317] p-3 rounded-lg border border-[rgba(237,231,220,0.08)]">
                    <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                      <Wrench className="w-3.5 h-3.5 text-[#2E6B72]" /> Required Tools
                    </div>
                    <ul className="space-y-1 text-[#EDE7DC]">
                      {response.tools_required.map((t, idx) => (
                        <li key={idx}>• {t}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="bg-[#101317] p-3 rounded-lg border border-[rgba(237,231,220,0.08)]">
                  <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">
                    <ShieldAlert className="w-3.5 h-3.5 text-[#E8913C]" /> Safety & Parts
                  </div>
                  <p className="text-[#E8913C] font-semibold mb-1.5">{response.safety_protocol}</p>
                  <p className="text-[#9EA5A8]">{response.parts_spec}</p>
                </div>
              </div>

              {response.recent_maintenance_history && response.recent_maintenance_history.length > 0 && (
                <div className="pt-2 border-t border-[rgba(237,231,220,0.1)]">
                  <div className="text-[10px] uppercase tracking-wider text-[#9EA5A8] mb-2">
                    Recent Plant Maintenance History (MySQL)
                  </div>
                  <div className="space-y-1.5">
                    {response.recent_maintenance_history.map((mh) => (
                      <div key={mh.id} className="text-[11px] text-[#9EA5A8] flex justify-between">
                        <span>
                          <strong className="text-[#EDE7DC]">{mh.machine_id}</strong>: {mh.issue_summary}
                        </span>
                        <span>{mh.created_at}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="text-[11px] text-[#6C7378] pt-1">Source: {response.source}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
