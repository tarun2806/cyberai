"use client"
import { useState, useEffect, useCallback } from 'react'
import { apiGet, apiPost } from '@/lib/api'
import { Activity, ShieldAlert, Wifi, Play, Square, AlertTriangle, FlaskConical, TerminalSquare } from 'lucide-react'
import { cn } from '@/lib/utils'

interface InterfaceInfo {
    name: string
    kind: string
    is_up: boolean
    addresses: string[]
}

interface CaptureCapabilities {
    os: string
    backend: string
    scapy_available: boolean
    has_capture_permission: boolean
    can_capture: boolean
    permission_hint: string | null
    payload_capture: boolean
    ml_from_metadata_only: boolean
    behavioral_detection: boolean
}

interface LivePacket {
    event_id: string
    timestamp: number
    interface: string
    src_ip: string
    dst_ip: string
    src_port: number | null
    dst_port: number | null
    protocol: string
    length: number
    tcp_flags: string
    direction: string
    flow_id: string
}

interface FlowSummary {
    flow_id: string
    src_ip: string
    dst_ip: string
    src_port: number | null
    dst_port: number | null
    protocol: string
    duration_s: number
    fwd_packets: number
    bwd_packets: number
    fwd_bytes: number
    bwd_bytes: number
    detection_status: string
    detection_source: string
    explanation: string | null
}

interface BehavioralAnomaly {
    event_id: string
    timestamp: number
    rule: string
    severity: string
    src_ip: string
    dst_ip: string | null
    protocol: string
    threat_score: number
    explanation: string
}

interface CaptureStats {
    captured_packets: number
    observed_flows: number
    normal_flows: number
    anomalies_detected: number
    capture_drops: number
    bytes_observed: number
    packets_per_second: number
    active_duration_s: number
    interface: string | null
    state: string
}

interface NetworkModelV2Meta {
    model_version: string
    feature_count: number
    ensemble_auc: number
    ensemble_pr_auc: number
    operating_points?: {
        fpr_2pct?: { thr: number; prec: number; rec: number; f1: number; fpr: number }
    }
    train_samples?: number
    test_samples?: number
}

interface SimPacket {
    id: number
    timestamp: string
    source: string
    destination: string
    protocol: string
    size: number
    status: 'normal' | 'anomaly'
}

export const dynamic = 'force-dynamic'

const fieldClass = "px-3 py-2 rounded-lg border border-line bg-white/[0.03] text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all font-mono"

const captureStateStyle = (state: string) => {
    if (state === 'RUNNING') return 'text-emerald-300 border-emerald-400/25 bg-emerald-400/[0.07]'
    if (state === 'PERMISSION_DENIED' || state === 'ERROR') return 'text-red-300 border-red-400/25 bg-red-400/[0.07]'
    return 'text-ink-400 border-line bg-white/[0.03]'
}

export default function NetworkPage() {
    const [mode, setMode] = useState<'live' | 'manual' | 'simulation'>('live')

    // Live capture state
    const [interfaces, setInterfaces] = useState<InterfaceInfo[]>([])
    const [selectedIface, setSelectedIface] = useState<string>('')
    const [bpfFilter, setBpfFilter] = useState<string>('')
    const [capabilities, setCapabilities] = useState<CaptureCapabilities | null>(null)
    const [captureState, setCaptureState] = useState<string>('STOPPED')
    const [captureError, setCaptureError] = useState<string | null>(null)
    const [liveStats, setLiveStats] = useState<CaptureStats | null>(null)
    const [livePackets, setLivePackets] = useState<LivePacket[]>([])
    const [liveFlows, setLiveFlows] = useState<FlowSummary[]>([])
    const [liveAnomalies, setLiveAnomalies] = useState<BehavioralAnomaly[]>([])
    const [busy, setBusy] = useState(false)
    const [modelV2, setModelV2] = useState<NetworkModelV2Meta | null>(null)

    // Simulation state (explicitly isolated from Live)
    const [isSimulating, setIsSimulating] = useState(false)
    const [simPackets, setSimPackets] = useState<SimPacket[]>([])
    const [simStats, setSimStats] = useState({ total: 0, normal: 0, anomalies: 0 })

    // Manual analysis state
    const [manualInput, setManualInput] = useState('')
    const [manualResult, setManualResult] = useState<Record<string, any> | null>(null)
    const [manualError, setManualError] = useState<string | null>(null)
    const [manualLoading, setManualLoading] = useState(false)

    const refreshLiveMeta = useCallback(async () => {
        try {
            const [ifResp, capResp, stResp] = await Promise.all([
                apiGet<{ interfaces: InterfaceInfo[] }>('/api/network/capture/interfaces'),
                apiGet<CaptureCapabilities>('/api/network/capture/capabilities'),
                apiGet<{ state: string; error: string | null; interface: string | null }>('/api/network/capture/status'),
            ])
            const list = ifResp?.interfaces || []
            setInterfaces(list)
            setSelectedIface(prev => prev || list[0]?.name || '')
            setCapabilities(capResp)
            setCaptureState(stResp?.state || 'STOPPED')
            setCaptureError(stResp?.error || null)
            apiGet<NetworkModelV2Meta>('/api/network/model-v2/metadata')
                .then(setModelV2)
                .catch(() => setModelV2(null))
        } catch (err: any) {
            setCaptureError(err?.message || 'Unable to reach capture API')
        }
    }, [])

    const refreshLiveTelemetry = useCallback(async () => {
        try {
            const [st, pk, fl, an] = await Promise.all([
                apiGet<CaptureStats>('/api/network/capture/stats'),
                apiGet<{ packets: LivePacket[] }>('/api/network/capture/packets?limit=50'),
                apiGet<{ flows: FlowSummary[] }>('/api/network/capture/flows?limit=25'),
                apiGet<{ anomalies: BehavioralAnomaly[] }>('/api/network/capture/anomalies?limit=25'),
            ])
            setLiveStats(st)
            setCaptureState(st.state)
            setLivePackets(pk.packets || [])
            setLiveFlows(fl.flows || [])
            setLiveAnomalies(an.anomalies || [])
        } catch (err: any) {
            setCaptureError(err?.message || 'Live telemetry poll failed')
        }
    }, [])

    useEffect(() => {
        if (mode !== 'live') return
        refreshLiveMeta()
        refreshLiveTelemetry()
        const timer = setInterval(refreshLiveTelemetry, 2000)
        return () => clearInterval(timer)
    }, [mode, refreshLiveMeta, refreshLiveTelemetry])

    // Explicit synthetic simulation (never touches live counters)
    useEffect(() => {
        if (mode !== 'simulation' || !isSimulating) return
        const protocols = ['TCP', 'UDP', 'HTTP', 'HTTPS', 'DNS']
        const interval = setInterval(() => {
            const isAnomaly = Math.random() > 0.8
            const pkt: SimPacket = {
                id: Date.now() + Math.floor(Math.random() * 1000),
                timestamp: new Date().toLocaleTimeString(),
                source: `192.168.1.${Math.floor(Math.random() * 250) + 1}`,
                destination: `203.0.113.${Math.floor(Math.random() * 250) + 1}`,
                protocol: protocols[Math.floor(Math.random() * protocols.length)],
                size: Math.floor(Math.random() * 1400) + 64,
                status: isAnomaly ? 'anomaly' : 'normal',
            }
            setSimPackets(prev => [pkt, ...prev.slice(0, 49)])
            setSimStats(prev => ({
                total: prev.total + 1,
                normal: prev.normal + (isAnomaly ? 0 : 1),
                anomalies: prev.anomalies + (isAnomaly ? 1 : 0),
            }))
        }, 700)
        return () => clearInterval(interval)
    }, [mode, isSimulating])

    const handleStartCapture = async () => {
        if (!selectedIface) return
        setBusy(true)
        setCaptureError(null)
        try {
            const res = await apiPost<{ state: string; error: string | null }>('/api/network/capture/start', {
                interface: selectedIface,
                bpf_filter: bpfFilter,
            })
            setCaptureState(res.state)
            setCaptureError(res.error || null)
            await refreshLiveTelemetry()
        } catch (err: any) {
            setCaptureError(err?.message || 'Failed to start packet capture')
        } finally {
            setBusy(false)
        }
    }

    const handleStopCapture = async () => {
        setBusy(true)
        try {
            const res = await apiPost<{ state: string; error: string | null }>('/api/network/capture/stop', {})
            setCaptureState(res.state)
            setCaptureError(res.error || null)
            await refreshLiveTelemetry()
        } catch (err: any) {
            setCaptureError(err?.message || 'Failed to stop packet capture')
        } finally {
            setBusy(false)
        }
    }

    const handleManualAnalysis = async () => {
        if (!manualInput.trim()) return
        setManualError(null)
        setManualResult(null)
        try {
            const parsed = JSON.parse(manualInput)
            setManualLoading(true)
            const result = await apiPost<Record<string, any>>('/api/network/analyze', {
                source: 'manual',
                payload: parsed,
            })
            setManualResult(result)
        } catch (e: any) {
            setManualError(e?.message || 'Invalid JSON or feature contract violation')
        } finally {
            setManualLoading(false)
        }
    }

    const modes = [
        { id: 'live' as const, label: 'Live monitoring', icon: Activity },
        { id: 'manual' as const, label: 'Manual analysis', icon: TerminalSquare },
        { id: 'simulation' as const, label: 'Simulation', icon: FlaskConical },
    ]

    return (
        <div className="space-y-5 pb-8">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-5">
                <div>
                    <p className="eyebrow mb-2">Telemetry · network</p>
                    <h1 className="text-[26px] font-bold text-white tracking-tight leading-none flex items-center gap-3">
                        <span className="w-10 h-10 rounded-xl bg-accent/[0.08] border border-accent/20 flex items-center justify-center">
                            <Activity className="w-5 h-5 text-accent" strokeWidth={1.8} />
                        </span>
                        Network Monitor
                    </h1>
                    <p className="text-[13px] text-ink-500 mt-2.5">
                        Metadata-only packet capture, flow aggregation, and behavioural anomaly detection.
                    </p>
                </div>

                <div className="flex gap-1.5 p-1 rounded-xl border border-line bg-white/[0.02]">
                    {modes.map(m => (
                        <button
                            key={m.id}
                            onClick={() => setMode(m.id)}
                            className={cn(
                                'inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-[12px] font-semibold transition-all',
                                mode === m.id
                                    ? 'bg-accent/15 text-accent border border-accent/30'
                                    : 'text-ink-500 hover:text-ink-200 border border-transparent'
                            )}
                        >
                            <m.icon className="w-3.5 h-3.5" />
                            {m.label}
                        </button>
                    ))}
                </div>
            </div>

            {mode === 'live' && (
                <>
                    {modelV2 && (
                        <div className="panel px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 border-emerald-400/15 bg-emerald-400/[0.03]">
                            <div className="flex flex-wrap items-center gap-3 text-[12px]">
                                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-400/10 text-emerald-300 border border-emerald-400/25">
                                    v2 LCO Ensemble
                                </span>
                                <span className="font-mono text-ink-200">{modelV2.model_version}</span>
                                <span className="text-ink-500">· {modelV2.feature_count}-feature schema</span>
                                <span className="text-ink-400">
                                    Holdout AUC <strong className="text-white">{modelV2.ensemble_auc.toFixed(4)}</strong>
                                </span>
                                <span className="text-ink-400">
                                    PR-AUC <strong className="text-white">{modelV2.ensemble_pr_auc.toFixed(4)}</strong>
                                </span>
                                {modelV2.operating_points?.fpr_2pct && (
                                    <span className="text-ink-500">
                                        @FPR≤2% (thr {modelV2.operating_points.fpr_2pct.thr.toFixed(2)}): Prec {(modelV2.operating_points.fpr_2pct.prec * 100).toFixed(1)}% · Rec {(modelV2.operating_points.fpr_2pct.rec * 100).toFixed(1)}%
                                    </span>
                                )}
                            </div>
                            <span className="text-[11px] text-ink-500">
                                Offline-verified candidate on /api/network/analyze-v2 (separate from legacy 78-feature /analyze)
                            </span>
                        </div>
                    )}
                    {/* Capture controls */}
                    <div className="panel p-5">
                        <div className="flex flex-wrap gap-3 items-center justify-between">
                            <div className="flex flex-wrap gap-2.5 items-center">
                                <Wifi size={17} className={captureState === 'RUNNING' ? 'text-emerald-400' : 'text-ink-500'} />
                                <select
                                    value={selectedIface}
                                    onChange={e => setSelectedIface(e.target.value)}
                                    disabled={captureState === 'RUNNING'}
                                    className={cn(fieldClass, 'max-w-[260px]')}
                                >
                                    {interfaces.length === 0 && <option value="">No interfaces found</option>}
                                    {interfaces.map(i => (
                                        <option key={i.name} value={i.name}>
                                            {i.name} ({i.kind}){i.addresses[0] ? ` — ${i.addresses[0]}` : ''}
                                        </option>
                                    ))}
                                </select>
                                <input
                                    type="text"
                                    value={bpfFilter}
                                    onChange={e => setBpfFilter(e.target.value)}
                                    disabled={captureState === 'RUNNING'}
                                    placeholder="Optional BPF filter (tcp, udp…)"
                                    className={cn(fieldClass, 'w-[220px]')}
                                />
                                {captureState === 'RUNNING' ? (
                                    <button
                                        onClick={handleStopCapture}
                                        disabled={busy}
                                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-red-400/15 border border-red-400/30 text-red-300 font-semibold text-[12px] hover:bg-red-400/25 transition-colors disabled:opacity-50"
                                    >
                                        <Square size={13} /> Stop capture
                                    </button>
                                ) : (
                                    <button
                                        onClick={handleStartCapture}
                                        disabled={busy || !selectedIface}
                                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-accent text-void font-bold text-[12px] hover:bg-accent-strong transition-all disabled:opacity-50 shadow-[0_0_16px_rgba(34,211,238,0.15)]"
                                    >
                                        <Play size={13} /> Start capture
                                    </button>
                                )}
                            </div>

                            <span className={cn('px-3 py-1 rounded-full border text-[10px] font-mono font-bold uppercase tracking-wider', captureStateStyle(captureState))}>
                                {captureState}
                            </span>
                        </div>

                        {(captureError || (capabilities && !capabilities.can_capture && capabilities.permission_hint)) && (
                            <div className="mt-3.5 px-3.5 py-2.5 rounded-lg bg-amber-400/[0.06] border border-amber-400/25 text-amber-300 text-[12px] flex items-center gap-2">
                                <AlertTriangle size={15} className="shrink-0" />
                                <span>{captureError || capabilities?.permission_hint}</span>
                            </div>
                        )}
                    </div>

                    {/* Metrics */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-8 gap-3">
                        {[
                            { label: 'Captured packets', value: liveStats?.captured_packets ?? 0, mono: true },
                            { label: 'Observed flows', value: liveStats?.observed_flows ?? 0, mono: true },
                            { label: 'Normal flows', value: liveStats?.normal_flows ?? 0, mono: true },
                            { label: 'Flagged anomalies', value: liveStats?.anomalies_detected ?? 0, mono: true, alert: true },
                            { label: 'Capture drops', value: liveStats?.capture_drops ?? 0, mono: true },
                            { label: 'Bytes observed', value: (liveStats?.bytes_observed ?? 0).toLocaleString(), mono: true },
                            { label: 'Packets / sec', value: (liveStats?.packets_per_second ?? 0).toFixed(2), mono: true },
                            { label: 'Active duration', value: `${(liveStats?.active_duration_s ?? 0).toFixed(1)}s`, mono: true },
                        ].map(item => (
                            <div key={item.label} className="panel px-4 py-3.5">
                                <div className="eyebrow mb-1.5 truncate">{item.label}</div>
                                <div className={cn('kpi-value text-[20px] font-bold leading-none', item.alert ? 'text-red-300' : 'text-ink-100')}>
                                    {item.value}
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Anomalies */}
                    {liveAnomalies.length > 0 && (
                        <div className="panel p-5">
                            <h3 className="text-[14px] font-semibold text-red-300 mb-3 flex items-center gap-2">
                                <ShieldAlert size={16} /> Flagged behavioural anomalies
                            </h3>
                            <div className="space-y-2">
                                {liveAnomalies.map(a => (
                                    <div key={a.event_id} className="px-3.5 py-2.5 rounded-lg bg-red-400/[0.05] border border-red-400/20 text-[12px] text-ink-200">
                                        <span className="font-mono font-bold text-red-300">[{a.severity}] {a.rule}</span>
                                        <span className="text-ink-400"> — {a.explanation}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Flows + packets */}
                    <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
                        <div className="panel overflow-hidden">
                            <div className="px-5 py-3.5 border-b border-line-subtle flex items-center justify-between">
                                <h3 className="text-[14px] font-semibold text-white">Observed flows</h3>
                                <span className="kpi-value text-[11px] font-bold text-accent">{liveFlows.length}</span>
                            </div>
                            <div className="overflow-x-auto">
                                <table className="w-full text-[12px] border-collapse">
                                    <thead>
                                        <tr className="border-b border-line-subtle">
                                            {['Flow', 'Proto', 'Pkts F/B', 'Status'].map(h => (
                                                <th key={h} className="px-4 py-2.5 eyebrow text-left whitespace-nowrap">{h}</th>
                                            ))}
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {liveFlows.length === 0 ? (
                                            <tr><td colSpan={4} className="px-4 py-6 text-center text-ink-600 font-mono text-[12px]">No flows captured yet.</td></tr>
                                        ) : liveFlows.map(f => (
                                            <tr key={f.flow_id} className="border-b border-line-subtle/50 last:border-0 hover:bg-white/[0.02]">
                                                <td className="px-4 py-2.5 font-mono text-ink-300 whitespace-nowrap">{f.src_ip}:{f.src_port ?? '-'} → {f.dst_ip}:{f.dst_port ?? '-'}</td>
                                                <td className="px-4 py-2.5 text-ink-400">{f.protocol}</td>
                                                <td className="px-4 py-2.5 kpi-value text-ink-300">{f.fwd_packets}/{f.bwd_packets}</td>
                                                <td className={cn('px-4 py-2.5 font-mono font-semibold', f.detection_status === 'anomaly' ? 'text-red-300' : 'text-emerald-300')}>{f.detection_status}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>

                        <div className="panel overflow-hidden">
                            <div className="px-5 py-3.5 border-b border-line-subtle flex items-center justify-between">
                                <h3 className="text-[14px] font-semibold text-white">Recent packet metadata</h3>
                                <span className="kpi-value text-[11px] font-bold text-accent">{livePackets.length}</span>
                            </div>
                            <div className="overflow-x-auto max-h-[420px] overflow-y-auto scrollbar-thin">
                                <table className="w-full text-[12px] border-collapse">
                                    <thead className="sticky top-0 bg-panel">
                                        <tr className="border-b border-line-subtle">
                                            {['Source', 'Destination', 'Proto', 'Len'].map(h => (
                                                <th key={h} className="px-4 py-2.5 eyebrow text-left whitespace-nowrap">{h}</th>
                                            ))}
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {livePackets.length === 0 ? (
                                            <tr><td colSpan={4} className="px-4 py-6 text-center text-ink-600 font-mono text-[12px]">No packets captured yet.</td></tr>
                                        ) : livePackets.map(p => (
                                            <tr key={p.event_id} className="border-b border-line-subtle/50 last:border-0 hover:bg-white/[0.02]">
                                                <td className="px-4 py-2 font-mono text-ink-300 whitespace-nowrap">{p.src_ip}:{p.src_port ?? '-'}</td>
                                                <td className="px-4 py-2 font-mono text-ink-300 whitespace-nowrap">{p.dst_ip}:{p.dst_port ?? '-'}</td>
                                                <td className="px-4 py-2 text-ink-400">{p.protocol} {p.tcp_flags}</td>
                                                <td className="px-4 py-2 kpi-value text-ink-300">{p.length}B</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </>
            )}

            {mode === 'simulation' && (
                <div className="panel p-5">
                    <div className="mb-4 px-3.5 py-2.5 rounded-lg bg-violet/[0.06] border border-violet/25 text-violet text-[12px] flex items-center gap-2">
                        <FlaskConical size={15} className="shrink-0" />
                        <span><strong>Synthetic testing mode:</strong> simulated traffic is isolated and never affects live counters or incidents.</span>
                    </div>
                    <div className="flex gap-3 items-center mb-4 flex-wrap">
                        <button
                            onClick={() => setIsSimulating(s => !s)}
                            className={cn(
                                'px-4 py-2 rounded-lg font-semibold text-[12px] transition-all',
                                isSimulating
                                    ? 'bg-red-400/15 border border-red-400/30 text-red-300 hover:bg-red-400/25'
                                    : 'bg-accent text-void hover:bg-accent-strong shadow-[0_0_16px_rgba(34,211,238,0.15)]'
                            )}
                        >
                            {isSimulating ? 'Stop simulation' : 'Start simulation'}
                        </button>
                        <span className="text-[12px] font-mono text-ink-400">
                            Total <span className="kpi-value text-ink-100 font-bold">{simStats.total}</span>
                            {' · '}Normal <span className="kpi-value text-emerald-300 font-bold">{simStats.normal}</span>
                            {' · '}Flagged <span className="kpi-value text-red-300 font-bold">{simStats.anomalies}</span>
                        </span>
                    </div>
                    <div className="max-h-[320px] overflow-y-auto scrollbar-thin rounded-lg bg-void/60 border border-line-subtle p-3 font-mono text-[11px] text-ink-400">
                        {simPackets.length === 0 && <div className="text-ink-700 py-4 text-center">No synthetic traffic yet.</div>}
                        {simPackets.map(p => (
                            <div key={p.id} className={cn('py-1.5 border-b border-line-subtle/40 last:border-0', p.status === 'anomaly' ? 'text-red-300' : 'text-ink-400')}>
                                [{p.timestamp}] {p.source} → {p.destination} ({p.protocol}, {p.size}B) — <span className="font-semibold">{p.status}</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {mode === 'manual' && (
                <div className="panel p-5">
                    <h3 className="text-[15px] font-semibold text-white mb-1">Manual flow analysis</h3>
                    <p className="text-[12px] text-ink-500 mb-4 font-mono">78-feature CICIDS contract</p>
                    <textarea
                        value={manualInput}
                        onChange={e => setManualInput(e.target.value)}
                        rows={8}
                        placeholder='{"source_ip": "10.0.0.1", ...all 78 required CICIDS features...}'
                        className={cn(fieldClass, 'w-full leading-relaxed resize-y')}
                    />
                    <button
                        onClick={handleManualAnalysis}
                        disabled={manualLoading}
                        className="mt-3 px-5 py-2.5 rounded-lg bg-accent text-void font-bold text-[12px] hover:bg-accent-strong transition-all disabled:opacity-50 shadow-[0_0_16px_rgba(34,211,238,0.15)]"
                    >
                        {manualLoading ? 'Analysing…' : 'Analyse flow'}
                    </button>
                    {manualError && <div className="mt-3 text-[12px] text-red-300">{manualError}</div>}
                    {manualResult && (
                        <pre className="mt-4 p-4 rounded-lg bg-void/70 border border-line-subtle text-[11px] font-mono text-ink-300 overflow-x-auto leading-relaxed">
                            {JSON.stringify(manualResult, null, 2)}
                        </pre>
                    )}
                </div>
            )}
        </div>
    )
}
