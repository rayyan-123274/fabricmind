const envApiUrl = import.meta.env.VITE_API_URL;
const rawApiBaseUrl =
  envApiUrl === '/'
    ? ''
    : envApiUrl || 'https://fabricmind-backend.onrender.com';

export const API_BASE_URL = rawApiBaseUrl.replace(/\/+$/, '');


async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const response = await fetch(url, options);
  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await response.json();
  }
  if (!response.ok) {
    const msg = (data && (data.detail || data.message)) || `Request failed (${response.status})`;
    throw new Error(msg);
  }
  return data;
}

export const api = {
  getHealth: () => request('/api/health'),
  getDashboardStats: () => request('/api/dashboard/stats'),
  getOperatingMode: () => request('/api/settings/mode'),
  setOperatingMode: (operating_mode) =>
    request('/api/settings/mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ operating_mode }),
    }),

  // Fabric Quality (Random Forest)
  predictQuality: (payload) =>
    request('/api/quality/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  // Fabric Scanner & Defect Detection
  getFabricModelStatus: () => request('/api/fabric/model-status'),
  uploadFabricImage: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/api/fabric/upload', { method: 'POST', body: formData });
  },
  inspectFabric: (formData) =>
    request('/api/fabric/inspect', { method: 'POST', body: formData }),
  inspectFabricLive: (formData) =>
    request('/api/fabric/inspect-live', { method: 'POST', body: formData }),
  getFabricInspections: (limit = 30) => request(`/api/fabric/inspections?limit=${limit}`),
  getFabricInspection: (id) => request(`/api/fabric/inspections/${id}`),
  getReportDownloadUrl: (id) => `${API_BASE_URL}/api/fabric/inspections/${id}/report`,

  // IoT Machine Health
  getMachines: (mode) => request(`/api/machines${mode ? `?mode=${mode}` : ''}`),
  getMachineSensorHistory: (machineId, mode, limit = 30) =>
    request(`/api/machines/${machineId}/sensor-history?limit=${limit}${mode ? `&mode=${mode}` : ''}`),
  simulateTick: (machineId) =>
    request(`/api/machines/simulate-tick${machineId ? `?machine_id=${machineId}` : ''}`, {
      method: 'POST',
    }),
  getMachineAlerts: (mode) => request(`/api/machines/alerts${mode ? `?mode=${mode}` : ''}`),

  // Predictive Maintenance
  getMaintenanceHistory: () => request('/api/maintenance/history'),
  acknowledgeAlert: (alertId) =>
    request(`/api/maintenance/alerts/${alertId}/ack`, { method: 'POST' }),
  resolveMaintenance: (recordId) =>
    request(`/api/maintenance/history/${recordId}/resolve`, { method: 'POST' }),

  // AI Manufacturing Insights
  getInsights: () => request('/api/insights'),
  correlateInsights: () => request('/api/insights/correlate', { method: 'POST' }),

  // AI Maintenance Assistant (RAG)
  queryAssistant: (question, telemetry_context = null) =>
    request('/api/assistant/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, telemetry_context }),
    }),
  getAssistantDocs: () => request('/api/assistant/docs'),

  // Legacy/Worker Lookup History
  getRecentHistory: (machineNumber = '') =>
    request(`/api/history/recent${machineNumber ? `?machine_number=${encodeURIComponent(machineNumber)}` : ''}`),
};
