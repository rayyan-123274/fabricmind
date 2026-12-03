import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle, X } from 'lucide-react';

export default function ToastContainer({ toasts, onDismiss }) {
  if (!toasts || toasts.length === 0) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      {toasts.map((t) => {
        const Icon =
          t.type === 'error' ? XCircle : t.type === 'warning' ? AlertTriangle : CheckCircle2;
        const borderClass =
          t.type === 'error'
            ? 'border-red-500/50 text-red-200'
            : t.type === 'warning'
            ? 'border-[#E8913C]/60 text-[#EDE7DC]'
            : 'border-[#2E6B72]/70 text-[#EDE7DC]';

        return (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-3 bg-[#101317]/95 backdrop-blur-md border ${borderClass} px-4 py-3 rounded-lg shadow-xl transition-all`}
          >
            <Icon
              className={`w-5 h-5 shrink-0 mt-0.5 ${
                t.type === 'error'
                  ? 'text-red-400'
                  : t.type === 'warning'
                  ? 'text-[#E8913C]'
                  : 'text-emerald-400'
              }`}
            />
            <div className="flex-1 text-xs leading-relaxed">
              {t.title && <div className="font-semibold text-[#EDE7DC] mb-0.5">{t.title}</div>}
              <div className="text-[#9EA5A8]">{t.message}</div>
            </div>
            <button
              type="button"
              onClick={() => onDismiss(t.id)}
              className="text-[#6C7378] hover:text-[#EDE7DC] transition-colors"
              aria-label="Dismiss notification"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
