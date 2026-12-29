import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Activity,
  Camera,
  CameraOff,
  Download,
  FileImage,
  Info,
  Pause,
  Play,
  ScanSearch,
  Trash2,
  Upload,
} from 'lucide-react';
import { api, API_BASE_URL } from '../services/api';

const MAX_SIZE_BYTES = 10 * 1024 * 1024;
const ALLOWED_TYPES = ['image/jpeg', 'image/jpg', 'image/png'];

const FALLBACK_COLORS = {
  'Fabric Stains': '#F58A26',
  'Broken Threads': '#2DC6F5',
  'Missing Threads': '#A573EB',
  'Small Holes': '#F54B4B',
  'Large Holes': '#D22020',
  'Fabric Tears': '#E632B4',
  'Surface Damage': '#78C82D',
  'Colour Defects': '#1EB9D2',
};

function drawLiveOverlay(canvas, defects, frameWidth, frameHeight) {
  if (!canvas || !frameWidth || !frameHeight) return;
  if (canvas.width !== frameWidth || canvas.height !== frameHeight) {
    canvas.width = frameWidth;
    canvas.height = frameHeight;
  }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, frameWidth, frameHeight);
  if (!defects || defects.length === 0) return;

  const placedLabels = [];
  ctx.font = '600 13px sans-serif';

  defects.forEach((det, idx) => {
    const color = det.color_hex || FALLBACK_COLORS[det.category] || '#E8913C';
    const pts = det.contour;

    // 1. Filled semi-transparent pixel-level polygon mask + crisp boundary
    ctx.save();
    ctx.beginPath();
    if (pts && pts.length >= 3) {
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i += 1) {
        ctx.lineTo(pts[i][0], pts[i][1]);
      }
      ctx.closePath();
    } else if (det.bbox) {
      ctx.rect(det.bbox.x, det.bbox.y, det.bbox.w, det.bbox.h);
    }
    ctx.fillStyle = `${color}52`;
    ctx.fill();
    ctx.lineWidth = 2.2;
    ctx.strokeStyle = color;
    ctx.stroke();
    ctx.restore();

    // 2. Centroid crosshair
    const cx = det.centroid?.x ?? Math.round((det.bbox?.x || 0) + (det.bbox?.w || 0) / 2);
    const cy = det.centroid?.y ?? Math.round((det.bbox?.y || 0) + (det.bbox?.h || 0) / 2);
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(cx - 5, cy);
    ctx.lineTo(cx + 5, cy);
    ctx.moveTo(cx, cy - 5);
    ctx.lineTo(cx, cy + 5);
    ctx.stroke();

    // 3. Edge-clamped label pill
    const b = det.bbox || { x: cx, y: cy, w: 20, h: 20 };
    const label = `#${idx + 1} ${det.category} ${Math.round(det.confidence)}%`;
    const metrics = ctx.measureText(label);
    const lw = Math.ceil(metrics.width) + 12;
    const lh = 20;
    const lx = Math.max(4, Math.min(b.x, frameWidth - lw - 4));
    let ly = b.y - lh - 4;
    if (ly < 4) {
      ly = Math.min(frameHeight - lh - 4, b.y + b.h + 4);
    }
    for (const prev of placedLabels) {
      if (!(lx + lw < prev.x1 || lx > prev.x2 || ly + lh < prev.y1 || ly > prev.y2)) {
        const alt = prev.y2 + 3;
        ly = alt + lh < frameHeight - 4 ? alt : Math.max(4, prev.y1 - lh - 3);
      }
    }
    placedLabels.push({ x1: lx, y1: ly, x2: lx + lw, y2: ly + lh });

    ctx.fillStyle = color;
    ctx.fillRect(lx, ly, lw, lh);
    ctx.strokeStyle = '#0A0C0E';
    ctx.lineWidth = 1;
    ctx.strokeRect(lx, ly, lw, lh);
    ctx.fillStyle = '#0A0C0E';
    ctx.fillText(label, lx + 6, ly + 14);
  });
}

export default function ScannerPage({ onToast }) {
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const liveOverlayRef = useRef(null);
  const captureCanvasRef = useRef(null);
  const streamRef = useRef(null);
  const liveLoopRef = useRef(false);

  const [modelStatus, setModelStatus] = useState(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [isLiveScanning, setIsLiveScanning] = useState(false);
  const [liveResult, setLiveResult] = useState(null);
  const [cameraError, setCameraError] = useState('');

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');

  const [machineId, setMachineId] = useState('LOOM-002');
  const [batchId, setBatchId] = useState('BATCH-2026-B2');
  const [fabricType, setFabricType] = useState('Cotton');

  const [scanning, setScanning] = useState(false);
  const [report, setReport] = useState(null);
  const [showEnhanced, setShowEnhanced] = useState(true);

  useEffect(() => {
    api.getFabricModelStatus().then(setModelStatus).catch(() => {});
    return () => {
      liveLoopRef.current = false;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  const stopLiveScan = useCallback(() => {
    liveLoopRef.current = false;
    setIsLiveScanning(false);
    if (liveOverlayRef.current) {
      const ctx = liveOverlayRef.current.getContext('2d');
      ctx?.clearRect(0, 0, liveOverlayRef.current.width, liveOverlayRef.current.height);
    }
  }, []);

  const stopCamera = useCallback(() => {
    stopLiveScan();
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setIsCameraActive(false);
    setLiveResult(null);
  }, [stopLiveScan]);

  const startCamera = async () => {
    setCameraError('');
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Webcam API is not available in this browser.');
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: 'environment',
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      streamRef.current = stream;
      setIsCameraActive(true);
      setLiveResult(null);
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      }, 60);
    } catch (err) {
      const msg = err.message || 'Camera permission denied or no webcam found.';
      setCameraError(msg);
      onToast?.({ type: 'warning', title: 'Camera Unavailable', message: msg });
    }
  };

  const runLiveFrameLoop = useCallback(async () => {
    while (liveLoopRef.current) {
      const video = videoRef.current;
      if (!video || video.readyState < 2 || !video.videoWidth) {
        await new Promise((r) => setTimeout(r, 120));
        continue;
      }

      if (!captureCanvasRef.current) {
        captureCanvasRef.current = document.createElement('canvas');
      }
      const cap = captureCanvasRef.current;
      cap.width = video.videoWidth;
      cap.height = video.videoHeight;
      const ctx = cap.getContext('2d');
      ctx.drawImage(video, 0, 0, cap.width, cap.height);

      const blob = await new Promise((resolve) => cap.toBlob(resolve, 'image/jpeg', 0.85));
      if (!blob || !liveLoopRef.current) break;

      try {
        const fd = new FormData();
        fd.append('file', blob, 'live_frame.jpg');
        fd.append('fabric_type', fabricType);
        const res = await api.inspectFabricLive(fd);
        if (!liveLoopRef.current) break;
        setLiveResult(res);
        drawLiveOverlay(liveOverlayRef.current, res.defects || [], cap.width, cap.height);
      } catch {
        // Keep scanning without spamming UI errors during transient frame drops
      }

      await new Promise((r) => setTimeout(r, 140));
    }
  }, [fabricType]);

  const toggleLiveScan = () => {
    if (isLiveScanning) {
      stopLiveScan();
      return;
    }
    if (!isCameraActive) return;
    liveLoopRef.current = true;
    setIsLiveScanning(true);
    runLiveFrameLoop();
  };

  const captureFromCamera = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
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
        onToast?.({ type: 'success', title: 'High-Res Photo Captured', message: 'Ready for inspection report.' });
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

  const activeDefects = isCameraActive ? liveResult?.defects || [] : report?.defects || [];

  return (
    <div className="space-y-6">
      {/* Header & Model Mode Notice */}
      <div className="bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs uppercase tracking-[0.14em] text-[#9EA5A8]">
              <ScanSearch className="w-4 h-4 text-[#E8913C]" />
              Pixel-Level Defect Segmentation & Localization
            </div>
            <h1 className="font-display text-2xl font-bold text-[#EDE7DC] mt-1">AI Fabric Scanner</h1>
            <p className="text-xs text-[#9EA5A8] mt-1">
              Scan fabric continuously via live camera or upload high-resolution images to localize stains, broken or
              missing threads, small/large holes, tears, surface damage, and colour defects.
            </p>
          </div>
          {modelStatus && (
            <div className="px-3.5 py-2 rounded-lg border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] text-xs">
              <div className="text-[10px] uppercase tracking-wider text-[#6C7378]">CV Pipeline Mode</div>
              <div className={`font-semibold ${modelStatus.weights_installed ? 'text-emerald-400' : 'text-[#E8913C]'}`}>
                {modelStatus.weights_installed ? modelStatus.model_version : 'Pixel-Level OpenCV Engine'}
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
              <option value="Denim">Denim</option>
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
              <div className="space-y-2">
                <button
                  type="button"
                  onClick={toggleLiveScan}
                  className={`w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider transition-colors ${
                    isLiveScanning
                      ? 'bg-red-500/20 border border-red-400/60 text-red-300 hover:bg-red-500/30'
                      : 'bg-emerald-500/20 border border-emerald-400/60 text-emerald-300 hover:bg-emerald-500/30'
                  }`}
                >
                  {isLiveScanning ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {isLiveScanning ? 'Pause Live Scan' : 'Start Live Continuous Scan'}
                </button>
                <button
                  type="button"
                  onClick={captureFromCamera}
                  className="w-full py-2.5 rounded-lg bg-[#2E6B72] text-[#EDE7DC] text-xs font-semibold uppercase tracking-wider hover:opacity-90"
                >
                  Capture High-Res Frame
                </button>
              </div>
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
              {scanning ? 'Segmenting Fabric Surface...' : 'Scan & Generate Report'}
            </button>

            {cameraError && <p className="text-[11px] text-[#E8913C]">{cameraError}</p>}
          </div>
        </div>

        {/* Original, Processed & Segmented Inspection View */}
        <div className="lg:col-span-2 bg-[#101317] border border-[rgba(237,231,220,0.13)] rounded-xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h2 className="font-display text-base font-bold text-[#EDE7DC]">
                2. Original, Processed & Defect Segmentation View
              </h2>
              {report?.enhanced_image_url && (
                <button
                  type="button"
                  onClick={() => setShowEnhanced((v) => !v)}
                  className="text-[11px] px-2.5 py-1 rounded border border-[rgba(237,231,220,0.18)] text-[#9EA5A8] hover:text-[#EDE7DC]"
                >
                  {showEnhanced ? 'Hide Preprocessed View' : 'Show Preprocessed View'}
                </button>
              )}
            </div>

            {isCameraActive ? (
              <div className="space-y-3">
                <div className="relative rounded-lg overflow-hidden border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] aspect-video flex items-center justify-center">
                  <video ref={videoRef} autoPlay playsInline muted className="w-full h-full object-contain" />
                  <canvas
                    ref={liveOverlayRef}
                    className="absolute inset-0 w-full h-full object-contain pointer-events-none"
                  />
                  <div className="absolute top-3 left-3 flex items-center gap-2 bg-[#0A0C0E]/85 px-2.5 py-1 rounded text-[11px] font-semibold">
                    <Activity className={`w-3.5 h-3.5 ${isLiveScanning ? 'text-emerald-400 animate-pulse' : 'text-[#E8913C]'}`} />
                    <span className={isLiveScanning ? 'text-emerald-300' : 'text-[#E8913C]'}>
                      {isLiveScanning ? 'LIVE SEGMENTATION ACTIVE' : 'LIVE CAMERA PREVIEW'}
                    </span>
                  </div>
                  {isLiveScanning && liveResult && (
                    <div className="absolute top-3 right-3 bg-[#0A0C0E]/85 px-2.5 py-1 rounded text-[11px] text-[#EDE7DC]">
                      <span className="text-[#E8913C] font-bold">{liveResult.defect_count}</span> defects •{' '}
                      <span>{liveResult.quality_score}%</span> •{' '}
                      <span className="text-[#9EA5A8]">{liveResult.processing_ms} ms</span>
                    </div>
                  )}
                </div>

                {isLiveScanning && liveResult && (
                  <div className="grid grid-cols-3 gap-2.5 text-xs">
                    <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-2.5">
                      <div className="text-[10px] text-[#6C7378] uppercase">Live Defects</div>
                      <div className="font-display text-base font-bold text-[#E8913C]">{liveResult.defect_count}</div>
                    </div>
                    <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-2.5">
                      <div className="text-[10px] text-[#6C7378] uppercase">Status / Quality</div>
                      <div className="font-semibold text-[#EDE7DC] mt-0.5">
                        {liveResult.inspection_status} ({liveResult.quality_score}%)
                      </div>
                    </div>
                    <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-2.5">
                      <div className="text-[10px] text-[#6C7378] uppercase">Resolution / Time</div>
                      <div className="font-semibold text-[#EDE7DC] mt-0.5">
                        {liveResult.image_width}×{liveResult.image_height} ({liveResult.processing_ms} ms)
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : report ? (
              <div className={`grid grid-cols-1 ${showEnhanced && report.enhanced_image_url ? 'md:grid-cols-3' : 'md:grid-cols-2'} gap-4`}>
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#9EA5A8] mb-1.5">Original Camera Image</div>
                  <div className="rounded-lg overflow-hidden border border-[rgba(237,231,220,0.15)] bg-[#0A0C0E] aspect-video flex items-center justify-center">
                    <img
                      src={`${API_BASE_URL}${report.original_image_url}`}
                      alt="Original fabric"
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>
                </div>
                {showEnhanced && report.enhanced_image_url && (
                  <div>
                    <div className="text-[11px] uppercase tracking-wider text-[#2DC6F5] mb-1.5">
                      Processed (CLAHE + Denoised)
                    </div>
                    <div className="rounded-lg overflow-hidden border border-[#2DC6F5]/30 bg-[#0A0C0E] aspect-video flex items-center justify-center">
                      <img
                        src={`${API_BASE_URL}${report.enhanced_image_url}`}
                        alt="Preprocessed fabric"
                        className="max-h-full max-w-full object-contain"
                      />
                    </div>
                  </div>
                )}
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#E8913C] mb-1.5">
                    Pixel Defect Masks & Contours
                  </div>
                  <div className="rounded-lg overflow-hidden border border-[#E8913C]/40 bg-[#0A0C0E] aspect-video flex items-center justify-center">
                    <img
                      src={`${API_BASE_URL}${report.processed_image_url}`}
                      alt="Segmented defect overlay"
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
                <span className="text-xs">Start webcam for live scanning or upload a JPG / PNG fabric image</span>
              </div>
            )}
          </div>

          {/* Live or Saved Defect Coordinates & Report Summary */}
          {(report || (isCameraActive && isLiveScanning && liveResult)) && (
            <div className="mt-5 border-t border-[rgba(237,231,220,0.13)] pt-4 space-y-4">
              {report && !isCameraActive && (
                <>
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
                      <div className="text-[10px] text-[#6C7378] uppercase">Fabric / Size</div>
                      <div className="font-semibold text-[#EDE7DC] mt-1">
                        {report.fabric_type} • {report.image_width}×{report.image_height}
                      </div>
                    </div>
                    <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                      <div className="text-[10px] text-[#6C7378] uppercase">Machine / Batch</div>
                      <div className="font-semibold text-[#EDE7DC] mt-1">
                        {report.machine_id || '—'} / {report.batch_id || '—'}
                      </div>
                    </div>
                    <div className="bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-lg p-3">
                      <div className="text-[10px] text-[#6C7378] uppercase">Engine / Time</div>
                      <div className="font-semibold text-[#EDE7DC] mt-1 truncate" title={report.model_version}>
                        {report.weights_installed ? 'YOLOv8-Seg' : 'OpenCV Seg'} • {report.processing_ms || '—'} ms
                      </div>
                    </div>
                  </div>
                </>
              )}

              {activeDefects.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[11px] uppercase tracking-wider text-[#9EA5A8]">
                    Detected Defect Locations ({activeDefects.length})
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-60 overflow-y-auto pr-1">
                    {activeDefects.map((d, idx) => {
                      const dotColor = d.color_hex || FALLBACK_COLORS[d.category] || '#E8913C';
                      const b = d.bbox || {};
                      const c = d.centroid || {};
                      return (
                        <div
                          key={idx}
                          className="flex items-center justify-between gap-2 bg-[#0A0C0E] border border-[rgba(237,231,220,0.1)] rounded-md px-3 py-2 text-xs"
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            <span
                              className="w-2.5 h-2.5 rounded-full shrink-0"
                              style={{ backgroundColor: dotColor }}
                            />
                            <div className="min-w-0">
                              <div className="font-semibold text-[#EDE7DC] truncate">
                                #{idx + 1} {d.category}
                              </div>
                              <div className="text-[10px] text-[#9EA5A8]">
                                Pos: ({b.x ?? 0}, {b.y ?? 0}) • {b.w ?? 0}×{b.h ?? 0}px
                                {c.x != null ? ` • Center: (${c.x}, ${c.y})` : ''}
                                {d.area_px ? ` • ${d.area_px} px²` : ''}
                              </div>
                            </div>
                          </div>
                          <span className="text-[#E8913C] font-semibold shrink-0">{d.confidence}%</span>
                        </div>
                      );
                    })}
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
