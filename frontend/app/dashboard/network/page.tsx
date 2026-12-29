"use client"
import { useState, useEffect, useCallback, useRef } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { apiGet, apiPost } from '@/lib/api'
import { Activity, ShieldAlert, Wifi, Play, Square, AlertTriangle } from 'lucide-react'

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

export default function NetworkPage() {
    const { theme } = useTheme()
    const t = themes[theme]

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

    // Simulation state (explicitly isolated from Live)
    const [isSimulating, setIsSimulating] = useState(false)
    const [simPackets, setSimPackets] = useState<SimPacket[]>([])
    const [simStats, setSimStats] = useState({ total: 0, normal: 0, anomalies: 0 })

    // Manual analysis state
    const [manualInput, setManualInput] = useState('')
    const [manualResult, setManualResult] = useState<Record<string, any> | null>(null)
    const [manualError, setManualError] = useState<string | null>(null)
    const [manualLoading, setManualLoading] = useState(false)

    const endRef = useRef<HTMLDivElement>(null)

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

    const card: React.CSSProperties = {
        background: t.bgCard,
        border: `1px solid ${t.border}`,
        borderRadius: '12px',
        padding: '18px',
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
                <div>
                    <h1 style={{ fontSize: '24px', fontWeight: 700, color: t.textPrimary, display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <Activity size={24} color={t.primary} />
                        Network Monitor
                    </h1>
                    <p style={{ color: t.textMuted, fontSize: '13px', marginTop: '4px' }}>
                        Metadata-only live packet capture, flow aggregation, and behavioral anomaly detection.
                    </p>
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                    {(['live', 'manual', 'simulation'] as const).map(m => (
                        <button
                            key={m}
                            onClick={() => setMode(m)}
                            style={{
                                padding: '8px 16px',
                                borderRadius: '8px',
                                border: `1px solid ${mode === m ? t.primary : t.border}`,
                                background: mode === m ? `${t.primary}20` : t.bgCard,
                                color: mode === m ? t.primary : t.textSecondary,
                                fontWeight: 600,
                                fontSize: '13px',
                                cursor: 'pointer',
                                textTransform: 'capitalize',
                            }}
                        >
                            {m === 'live' ? 'Live Monitoring' : m === 'manual' ? 'Manual Analysis' : 'Simulation (Synthetic)'}
                        </button>
                    ))}
                </div>
            </div>

            {mode === 'live' && (
                <>
                    {/* Capture Controls & Capability Status */}
                    <div style={card}>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', alignItems: 'center', justifyContent: 'space-between' }}>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', alignItems: 'center' }}>
                                <Wifi size={18} color={captureState === 'RUNNING' ? '#10b981' : t.textMuted} />
                                <select
                                    value={selectedIface}
                                    onChange={e => setSelectedIface(e.target.value)}
                                    disabled={captureState === 'RUNNING'}
                                    style={{
                                        padding: '8px 12px',
                                        borderRadius: '8px',
                                        border: `1px solid ${t.border}`,
                                        background: t.bgInput,
                                        color: t.textPrimary,
                                        fontSize: '13px',
                                    }}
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
                                    placeholder="Optional BPF filter (e.g. tcp or udp)"
                                    style={{
                                        padding: '8px 12px',
                                        borderRadius: '8px',
                                        border: `1px solid ${t.border}`,
                                        background: t.bgInput,
                                        color: t.textPrimary,
                                        fontSize: '13px',
                                        width: '240px',
                                    }}
                                />
                                {captureState === 'RUNNING' ? (
                                    <button
                                        onClick={handleStopCapture}
                                        disabled={busy}
                                        style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#ef4444', color: 'white', fontWeight: 600, fontSize: '13px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
                                    >
                                        <Square size={14} /> Stop Capture
                                    </button>
                                ) : (
                                    <button
                                        onClick={handleStartCapture}
                                        disabled={busy || !selectedIface}
                                        style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: t.primary, color: 'white', fontWeight: 600, fontSize: '13px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px' }}
                                    >
                                        <Play size={14} /> Start Capture
                                    </button>
                                )}
                            </div>

                            <span style={{
                                padding: '5px 12px',
                                borderRadius: '999px',
                                fontSize: '11px',
                                fontWeight: 700,
                                letterSpacing: '0.05em',
                                background: captureState === 'RUNNING' ? '#10b98120' : captureState === 'PERMISSION_DENIED' || captureState === 'ERROR' ? '#ef444420' : `${t.border}80`,
                                color: captureState === 'RUNNING' ? '#10b981' : captureState === 'PERMISSION_DENIED' || captureState === 'ERROR' ? '#ef4444' : t.textSecondary,
                            }}>
                                {captureState}
                            </span>
                        </div>

                        {(captureError || (capabilities && !capabilities.can_capture && capabilities.permission_hint)) && (
                            <div style={{ marginTop: '12px', padding: '10px 14px', borderRadius: '8px', background: '#f59e0b15', border: '1px solid #f59e0b40', color: '#fbbf24', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <AlertTriangle size={16} />
                                <span>{captureError || capabilities?.permission_hint}</span>
                            </div>
                        )}
                    </div>

                    {/* Live Metrics (truthful: Detected/Flagged, never fake Blocked) */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '12px' }}>
                        {[
                            { label: 'Captured Packets', value: liveStats?.captured_packets ?? 0 },
                            { label: 'Observed Flows', value: liveStats?.observed_flows ?? 0 },
                            { label: 'Normal Flows', value: liveStats?.normal_flows ?? 0 },
                            { label: 'Flagged Anomalies', value: liveStats?.anomalies_detected ?? 0 },
                            { label: 'Capture Drops', value: liveStats?.capture_drops ?? 0 },
                            { label: 'Bytes Observed', value: (liveStats?.bytes_observed ?? 0).toLocaleString() },
                            { label: 'Packets / Sec', value: (liveStats?.packets_per_second ?? 0).toFixed(2) },
                            { label: 'Active Duration', value: `${(liveStats?.active_duration_s ?? 0).toFixed(1)}s` },
                        ].map(item => (
                            <div key={item.label} style={card}>
                                <div style={{ fontSize: '11px', color: t.textMuted, textTransform: 'uppercase' }}>{item.label}</div>
                                <div style={{ fontSize: '22px', fontWeight: 700, color: t.textPrimary, marginTop: '6px' }}>{item.value}</div>
                            </div>
                        ))}
                    </div>

                    {/* Behavioral Anomalies */}
                    {liveAnomalies.length > 0 && (
                        <div style={card}>
                            <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#ef4444', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <ShieldAlert size={16} /> Flagged Behavioral Anomalies
                            </h3>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                {liveAnomalies.map(a => (
                                    <div key={a.event_id} style={{ padding: '10px 12px', borderRadius: '8px', background: '#ef444410', border: '1px solid #ef444430', fontSize: '12px', color: t.textPrimary }}>
                                        <strong>[{a.severity}] {a.rule}</strong> — {a.explanation}
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Real Flows & Packet Metadata */}
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                        <div style={{ ...card, overflowX: 'auto' }}>
                            <h3 style={{ fontSize: '15px', fontWeight: 700, color: t.textPrimary, marginBottom: '10px' }}>Observed Flows ({liveFlows.length})</h3>
                            <table style={{ width: '100%', fontSize: '12px', borderCollapse: 'collapse', color: t.textSecondary }}>
                                <thead>
                                    <tr style={{ textAlign: 'left', borderBottom: `1px solid ${t.border}` }}>
                                        <th style={{ padding: '6px' }}>Flow</th>
                                        <th style={{ padding: '6px' }}>Proto</th>
                                        <th style={{ padding: '6px' }}>Pkts (F/B)</th>
                                        <th style={{ padding: '6px' }}>Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {liveFlows.length === 0 ? (
                                        <tr><td colSpan={4} style={{ padding: '14px', color: t.textMuted }}>No flows captured yet.</td></tr>
                                    ) : liveFlows.map(f => (
                                        <tr key={f.flow_id} style={{ borderBottom: `1px solid ${t.border}40` }}>
                                            <td style={{ padding: '6px', fontFamily: 'monospace' }}>{f.src_ip}:{f.src_port ?? '-'} → {f.dst_ip}:{f.dst_port ?? '-'}</td>
                                            <td style={{ padding: '6px' }}>{f.protocol}</td>
                                            <td style={{ padding: '6px' }}>{f.fwd_packets}/{f.bwd_packets}</td>
                                            <td style={{ padding: '6px', color: f.detection_status === 'anomaly' ? '#ef4444' : '#10b981' }}>{f.detection_status}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        <div style={{ ...card, overflowX: 'auto' }}>
                            <h3 style={{ fontSize: '15px', fontWeight: 700, color: t.textPrimary, marginBottom: '10px' }}>Recent Packet Metadata ({livePackets.length})</h3>
                            <table style={{ width: '100%', fontSize: '12px', borderCollapse: 'collapse', color: t.textSecondary }}>
                                <thead>
                                    <tr style={{ textAlign: 'left', borderBottom: `1px solid ${t.border}` }}>
                                        <th style={{ padding: '6px' }}>Source</th>
                                        <th style={{ padding: '6px' }}>Dest</th>
                                        <th style={{ padding: '6px' }}>Proto</th>
                                        <th style={{ padding: '6px' }}>Len</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {livePackets.length === 0 ? (
                                        <tr><td colSpan={4} style={{ padding: '14px', color: t.textMuted }}>No packets captured yet.</td></tr>
                                    ) : livePackets.map(p => (
                                        <tr key={p.event_id} style={{ borderBottom: `1px solid ${t.border}40` }}>
                                            <td style={{ padding: '6px', fontFamily: 'monospace' }}>{p.src_ip}:{p.src_port ?? '-'}</td>
                                            <td style={{ padding: '6px', fontFamily: 'monospace' }}>{p.dst_ip}:{p.dst_port ?? '-'}</td>
                                            <td style={{ padding: '6px' }}>{p.protocol} {p.tcp_flags}</td>
                                            <td style={{ padding: '6px' }}>{p.length}B</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                            <div ref={endRef} />
                        </div>
                    </div>
                </>
            )}

            {mode === 'simulation' && (
                <div style={card}>
                    <div style={{ marginBottom: '12px', padding: '10px 14px', borderRadius: '8px', background: '#6366f115', border: '1px solid #6366f140', color: '#818cf8', fontSize: '12px' }}>
                        <strong>Synthetic Testing Mode:</strong> Simulated traffic is isolated and never affects Live Monitoring counters or incidents.
                    </div>
                    <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginBottom: '14px' }}>
                        <button
                            onClick={() => setIsSimulating(s => !s)}
                            style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: isSimulating ? '#ef4444' : t.primary, color: 'white', fontWeight: 600, fontSize: '13px', cursor: 'pointer' }}
                        >
                            {isSimulating ? 'Stop Simulation' : 'Start Simulation'}
                        </button>
                        <span style={{ fontSize: '13px', color: t.textSecondary }}>
                            Total: {simStats.total} | Normal: {simStats.normal} | Flagged: {simStats.anomalies}
                        </span>
                    </div>
                    <div style={{ maxHeight: '300px', overflowY: 'auto', fontFamily: 'monospace', fontSize: '12px', color: t.textSecondary }}>
                        {simPackets.map(p => (
                            <div key={p.id} style={{ padding: '4px 0', borderBottom: `1px solid ${t.border}30` }}>
                                [{p.timestamp}] {p.source} → {p.destination} ({p.protocol}, {p.size}B) — {p.status}
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {mode === 'manual' && (
                <div style={card}>
                    <h3 style={{ fontSize: '16px', fontWeight: 700, color: t.textPrimary, marginBottom: '10px' }}>Manual Flow Analysis (78-Feature CICIDS Contract)</h3>
                    <textarea
                        value={manualInput}
                        onChange={e => setManualInput(e.target.value)}
                        rows={8}
                        placeholder='{"source_ip": "10.0.0.1", ...all 78 required CICIDS features...}'
                        style={{ width: '100%', padding: '12px', borderRadius: '8px', border: `1px solid ${t.border}`, background: t.bgInput, color: t.textPrimary, fontFamily: 'monospace', fontSize: '12px' }}
                    />
                    <button
                        onClick={handleManualAnalysis}
                        disabled={manualLoading}
                        style={{ marginTop: '12px', padding: '10px 20px', borderRadius: '8px', border: 'none', background: t.primary, color: 'white', fontWeight: 600, fontSize: '13px', cursor: 'pointer' }}
                    >
                        {manualLoading ? 'Analyzing...' : 'Analyze Flow'}
                    </button>
                    {manualError && <div style={{ marginTop: '10px', color: '#ef4444', fontSize: '13px' }}>{manualError}</div>}
                    {manualResult && (
                        <pre style={{ marginTop: '12px', padding: '12px', borderRadius: '8px', background: t.bgInput, color: t.textPrimary, fontSize: '12px', overflowX: 'auto' }}>
                            {JSON.stringify(manualResult, null, 2)}
                        </pre>
                    )}
                </div>
            )}
        </div>
    )
}
