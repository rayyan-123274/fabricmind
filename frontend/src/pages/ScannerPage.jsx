import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Camera,
  CameraOff,
  Download,
  FileImage,
  Info,
  ScanSearch,
  Trash2,
  Upload,
} from 'lucide-react';
import { api, API_BASE_URL } from '../services/api';

const MAX_SIZE_BYTES = 10 * 1024 * 1024;
const ALLOWED_TYPES = ['image/jpeg', 'image/jpg', 'image/png'];

export default function ScannerPage({ onToast }) {
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [modelStatus, setModelStatus] = useState(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState('');

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');

  const [machineId, setMachineId] = useState('LOOM-002');
  const [batchId, setBatchId] = useState('BATCH-2026-B2');
  const [fabricType, setFabricType] = useState('Cotton');

  const [scanning, setScanning] = useState(false);
  const [report, setReport] = useState(null);

  useEffect(() => {
    api.getFabricModelStatus().then(setModelStatus).catch(() => {});
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setIsCameraActive(false);
  }, []);

  const startCamera = async () => {
    setCameraError('');
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Webcam API is not available in this browser.');
      }
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      setIsCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      }, 60);
    } catch (err) {
      const msg = err.message || 'Camera permission denied or no webcam found.';
      setCameraError(msg);
      onToast?.({ type: 'warning', title: 'Camera Unavailable', message: msg });
    }
  };

  const captureFromCamera = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `webcam_${machineId}_${Date.now()}.png`, { type: 'image/png' });
        setSelectedFile(file);
        setPreviewUrl(URL.createObjectURL(file));
        setReport(null);
        stopCamera();
        onToast?.({ type: 'success', title: 'Image Captured', message: 'Ready for defect scanning.' });
      },
      'image/png'
    );
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!ALLOWED_TYPES.includes(file.type.toLowerCase())) {
      onToast?.({
        type: 'error',
        title: 'Invalid File Type',
        message: 'Only JPG, JPEG, and PNG fabric images are allowed.',
      });
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      onToast?.({
        type: 'error',
        title: 'File Too Large',
        message: 'Maximum allowed image size is 10 MB.',
      });
      return;
    }

    stopCamera();
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setReport(null);
  };

  const clearImage = () => {
    setSelectedFile(null);
    setPreviewUrl('');
    setReport(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const runInspection = async () => {
    if (!selectedFile) {
      onToast?.({
        type: 'warning',
        title: 'No Fabric Image',
        message: 'Capture a webcam photo or upload a JPG/PNG image first.',
      });
      return;
    }

    setScanning(true);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('machine_id', machineId);
      formData.append('batch_id', batchId);
      formData.append('fabric_type', fabricType);

      const res = await api.inspectFabric(formData);
      setReport(res.report);
      onToast?.({
        type: res.report.defect_count > 0 ? 'warning' : 'success',
        title: `Inspection #${res.report.inspection_id} Saved`,
        message: `Detected ${res.report.defect_count} defect(s) • Quality Score: ${res.report.quality_score}%`,
      });
    } catch (err) {
      onToast?.({ type: 'error', title: 'Inspection Failed', message: err.message });
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Honest Model Mode Notice */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
              <ScanSearch className="w-4 h-4 text-[#E8913C]" />
              Computer Vision Defect Localization
            </div>
            <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">AI Fabric Scanner</h1>
            <p className="text-xs text-[#9EA5A8] mt-1">
              Scan cloth via laptop webcam or upload JPG/JPEG/PNG images to detect holes, stains, tears, broken threads,
              weaving defects, and uneven patterns.
            </p>
          </div>
          {modelStatus && (
            <div className="px-3.5 py-2 rounded-lg border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] text-xs">
              <div className="text-[10px] uppercase tracking-wider text-[#6C7378]">CV Pipeline Mode</div>
              <div className={`font-semibold ${modelStatus.weights_installed ? 'text-emerald-400' : 'text-[#E8913C]'}`}>
                {modelStatus.weights_installed ? 'Custom YOLOv8 Weights Active' : 'Demonstration Mode (OpenCV CV)'}
              </div>
            </div>
          )}
        </div>

        {modelStatus && !modelStatus.weights_installed && (
          <div className="mt-4 flex items-start gap-2.5 bg-[#0A0C0E] border border-[#E8913C]/40 rounded-lg p-3 text-xs text-[#9EA5A8]">
            <Info className="w-4 h-4 text-[#E8913C] shrink-0 mt-0.5" />
            <div>{modelStatus.note}</div>
          </div>
        )}
      </div>

      {/* Controls & Capture Area */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 space-y-4">
          <h2 className="font-display text-base font-bold text-[#EDE7DC]">1. Source & Batch Metadata</h2>

          <div>
            <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1">Machine ID</label>
            <select
              value={machineId}
              onChange={(e) => setMachineId(e.target.value)}
              className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3 py-2 text-xs text-[#EDE7DC]"
            >
              <option value="LOOM-001">LOOM-001 (Air-Jet)</option>
              <option value="LOOM-002">LOOM-002 (Rapier)</option>
              <option value="LOOM-003">LOOM-003 (Jacquard)</option>
              <option value="LOOM-004">LOOM-004 (Projectile)</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1">Production Batch</label>
            <select
              value={batchId}
              onChange={(e) => setBatchId(e.target.value)}
              className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3 py-2 text-xs text-[#EDE7DC]"
            >
              <option value="BATCH-2026-A1">BATCH-2026-A1</option>
              <option value="BATCH-2026-B2">BATCH-2026-B2</option>
              <option value="BATCH-2026-C3">BATCH-2026-C3</option>
              <option value="BATCH-2026-D4">BATCH-2026-D4</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1">Fabric Type</label>
            <select
              value={fabricType}
              onChange={(e) => setFabricType(e.target.value)}
              className="w-full bg-[#0A0C0E] border border-[rgba(237,231,220,0.15)] rounded-lg px-3 py-2 text-xs text-[#EDE7DC]"
            >
              <option value="Cotton">Cotton</option>
              <option value="Polyester">Polyester</option>
              <option value="Silk">Silk</option>
              <option value="Wool">Wool</option>
              <option value="Blended">Blended</option>
            </select>
          </div>

          <div className="pt-2 border-t border-[rgba(237,231,220,0.1)] space-y-2.5">
            <input
              ref={fileInputRef}
              type="file"
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              onChange={handleFileChange}
              className="hidden"
            />

            <div className="grid grid-cols-2 gap-2.5">
              {!isCameraActive ? (
                <button
                  type="button"
                  onClick={startCamera}
                  className="inline-flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg border border-[rgba(237,231,220,0.2)] text-xs font-semibold text-[#EDE7DC] hover:border-[#E8913C] transition-colors"
                >
                  <Camera className="w-4 h-4 text-[#E8913C]" />
                  Start Camera
                </button>
              ) : (
                <button
                  type="button"
                  onClick={stopCamera}
                  className="inline-flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg border border-red-400/50 text-xs font-semibold text-red-300 hover:bg-red-500/10"
                >
                  <CameraOff className="w-4 h-4" />
                  Stop Camera
                </button>
              )}

              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg border border-[rgba(237,231,220,0.2)] text-xs font-semibold text-[#EDE7DC] hover:border-[#2E6B72] transition-colors"
              >
                <Upload className="w-4 h-4 text-[#2E6B72]" />
                Upload Image
              </button>
            </div>

            {isCameraActive && (
              <button
                type="button"
                onClick={captureFromCamera}
                className="w-full py-2.5 rounded-lg bg-[#2E6B72] text-[#EDE7DC] text-xs font-semibold uppercase tracking-wider hover:opacity-90"
              >
                Capture Fabric Photo
              </button>
            )}

            {selectedFile && (
              <button
                type="button"
                onClick={clearImage}
                className="w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-lg border border-[rgba(237,231,220,0.12)] text-xs text-[#9EA5A8] hover:text-red-300"
              >
                <Trash2 className="w-3.5 h-3.5" /> Remove / Replace Image
              </button>
            )}

            <button
              type="button"
              disabled={!selectedFile || scanning}
              onClick={runInspection}
              className="w-full py-3 rounded-lg bg-[#E8913C] text-[#0A0C0E] font-bold text-xs uppercase tracking-wider hover:bg-[#d8802b] transition-colors disabled:opacity-40"
            >
              {scanning ? 'Analyzing Fabric Surface...' : 'Scan & Generate Report'}
            </button>

            {cameraError && <p className="text-[11px] text-[#E8913C]">{cameraError}</p>}
          </div>
        </div>

        {/* Original vs Processed Side-by-Side Viewer */}
        <div className="lg:col-span-2 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 flex flex-col justify-between">
          <div>
            <h2 className="font-display text-base font-bold text-[#EDE7DC] mb-3">
              2. Original & Processed Inspection View
            </h2>

            {isCameraActive ? (
              <div className="relative rounded-lg overflow-hidden border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] aspect-video">
                <video ref={videoRef} autoPlay playsInline muted className="w-full h-full object-cover" />
                <div className="absolute top-3 left-3 bg-[#0A0C0E]/80 px-2.5 py-1 rounded text-[11px] text-[#E8913C] font-semibold">
                  LIVE CAMERA PREVIEW
                </div>
              </div>
            ) : report ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">Original Image</div>
                  <div className="rounded-lg overflow-hidden border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] aspect-video flex items-center justify-center">
                    <img
                      src={`${API_BASE_URL}${report.original_image_url}`}
                      alt="Original fabric"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                </div>
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#E8913C] mb-1.5">
                    Processed (Bounding Boxes)
                  </div>
                  <div className="rounded-lg overflow-hidden border border-[#E8913C]/40 bg-[#0A0C0E] aspect-video flex items-center justify-center">
                    <img
                      src={`${API_BASE_URL}${report.processed_image_url}`}
                      alt="Processed defect overlay"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                </div>
              </div>
            ) : previewUrl ? (
              <div className="rounded-lg overflow-hidden border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] aspect-video flex items-center justify-center">
                <img src={previewUrl} alt="Selected fabric preview" className="max-h-full max-w-full object-contain" />
              </div>
            ) : (
              <div className="rounded-lg border border-dashed border-[rgba(237,231,220,0.18)] bg-[#0A0C0E] aspect-video flex flex-col items-center justify-center text-[#6C7378] gap-2">
                <FileImage className="w-8 h-8 opacity-60" />
                <span className="text-xs">Start webcam or upload a JPG / PNG fabric image to begin inspection</span>
              </div>
            )}
          </div>

          {/* Generated Inspection Report */}
          {report && (
            <div className="mt-5 border-t border-[rgba(237,231,220,0.13)] pt-4 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#9EA5A8]">
                    Inspection Report #{report.inspection_id} • {report.created_at}
                  </div>
                  <div className="font-display text-lg font-bold text-[#EDE7DC]">
                    Status:{' '}
                    <span
                      className={
                        report.inspection_status === 'Pass'
                          ? 'text-emerald-400'
                          : report.inspection_status === 'Fail'
                          ? 'text-red-400'
                          : 'text-[#E8913C]'
                      }
                    >
                      {report.inspection_status}
                    </span>{' '}
                    • Quality Score: {report.quality_score}%
                  </div>
                </div>

                <a
                  href={api.getReportDownloadUrl(report.inspection_id)}
                  download={`fabricmind_inspection_${report.inspection_id}.json`}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-[rgba(237,231,220,0.2)] text-xs font-semibold text-[#EDE7DC] hover:border-[#E8913C]"
                >
                  <Download className="w-4 h-4 text-[#E8913C]" />
                  Download Report
                </a>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                  <div className="text-[10px] text-[#6C7378] uppercase">Defects Found</div>
                  <div className="font-display text-lg font-bold text-[#E8913C]">{report.defect_count}</div>
                </div>
                <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                  <div className="text-[10px] text-[#6C7378] uppercase">Fabric Type</div>
                  <div className="font-semibold text-[#EDE7DC] mt-1">{report.fabric_type}</div>
                </div>
                <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                  <div className="text-[10px] text-[#6C7378] uppercase">Machine / Batch</div>
                  <div className="font-semibold text-[#EDE7DC] mt-1">
                    {report.machine_id || '—'} / {report.batch_id || '—'}
                  </div>
                </div>
                <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                  <div className="text-[10px] text-[#6C7378] uppercase">Detection Mode</div>
                  <div className="font-semibold text-[#EDE7DC] mt-1 truncate" title={report.model_version}>
                    {report.weights_installed ? 'YOLOv8 Custom' : 'OpenCV Demo'}
                  </div>
                </div>
              </div>

              {report.defects && report.defects.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[11px] uppercase tracking-wider text-[#9EA5A8]">Detected Defect Regions</div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {report.defects.map((d, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-md px-3 py-2 text-xs"
                      >
                        <span className="font-semibold text-[#EDE7DC]">{d.category}</span>
                        <span className="text-[#E8913C] font-semibold">{d.confidence}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
