"use client"
import { useState, useEffect, useRef } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { apiPost } from '@/lib/api'
import { Activity } from 'lucide-react'

interface NetworkPacket {
    id: number
    timestamp: string
    source: string
    destination: string
    protocol: string
    size: number
    status: 'normal' | 'anomaly' | 'blocked'
}

export const dynamic = 'force-dynamic'

export default function NetworkPage() {
    const { theme } = useTheme()
    const t = themes[theme]

    const [mode, setMode] = useState<'live' | 'manual' | 'simulation'>('simulation')
    const [isMonitoring, setIsMonitoring] = useState(false)
    const [packets, setPackets] = useState<NetworkPacket[]>([])
    const [stats, setStats] = useState({ total: 0, normal: 0, anomalies: 0, blocked: 0 })
    const [manualInput, setManualInput] = useState('')
    const packetsEndRef = useRef<HTMLDivElement>(null)

    useEffect(() => {
        if (!isMonitoring || mode !== 'simulation') return

        const protocols = ['TCP', 'UDP', 'HTTP', 'HTTPS', 'DNS', 'FTP']
        const statuses: ('normal' | 'anomaly' | 'blocked')[] = ['normal', 'normal', 'normal', 'normal', 'anomaly', 'blocked']

        const interval = setInterval(() => {
            const newPacket: NetworkPacket = {
                id: Date.now(),
                timestamp: new Date().toLocaleTimeString(),
                source: `192.168.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}`,
                destination: `${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}`,
                protocol: protocols[Math.floor(Math.random() * protocols.length)],
                size: Math.floor(Math.random() * 5000) + 100,
                status: statuses[Math.floor(Math.random() * statuses.length)]
            }

            setPackets(prev => [...prev.slice(-50), newPacket])
            setStats(prev => ({
                total: prev.total + 1,
                normal: prev.normal + (newPacket.status === 'normal' ? 1 : 0),
                anomalies: prev.anomalies + (newPacket.status === 'anomaly' ? 1 : 0),
                blocked: prev.blocked + (newPacket.status === 'blocked' ? 1 : 0)
            }))
        }, 500)

        return () => clearInterval(interval)
    }, [isMonitoring])

    useEffect(() => {
        packetsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [packets])

    const [loading, setLoading] = useState(false)

    const handleManualAnalysis = async () => {
        if (!manualInput.trim()) return

        try {
            const parsedPayload = JSON.parse(manualInput)
            setLoading(true)
            const result = await apiPost<any>('/api/network/analyze', {
                source: 'manual',
                payload: parsedPayload
            })
            
            const isAnomaly = result.threat_score > 70
            const isBlocked = result.action === 'BLOCK' || result.action === 'ISOLATE'
            const status: 'normal' | 'anomaly' | 'blocked' = isBlocked ? 'blocked' : isAnomaly ? 'anomaly' : 'normal'

            const newPacket: NetworkPacket = {
                id: Date.now(),
                timestamp: new Date().toLocaleTimeString(),
                source: parsedPayload.source_ip || parsedPayload.source || 'Manual Input',
                destination: parsedPayload.destination_ip || parsedPayload.destination || 'Analysis Engine',
                protocol: parsedPayload.protocol || 'CUSTOM',
                size: manualInput.length,
                status: status
            }

            setPackets([newPacket])
            setStats({
                total: 1,
                normal: status === 'normal' ? 1 : 0,
                anomalies: status === 'anomaly' ? 1 : 0,
                blocked: status === 'blocked' ? 1 : 0
            })
        } catch (e: any) {
            alert(e.message || 'Invalid JSON format or analysis failed')
        } finally {
            setLoading(false)
        }
    }

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '20px',
        border: `1px solid ${t.border}`,
        padding: '24px'
    }

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'anomaly': return t.danger
            case 'blocked': return t.warning
            default: return t.success
        }
    }

    return (
        <div style={{ minHeight: '100%' }}>
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px' }}>
                <div>
                    <h1 style={{
                        fontSize: '32px',
                        fontWeight: 800,
                        margin: 0,
                        backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.accent})`,
                        WebkitBackgroundClip: 'text',
                        WebkitTextFillColor: 'transparent',
                        backgroundClip: 'text',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px'
                    }}>
                        🌐 Network Monitor
                    </h1>
                    <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                        Real-time traffic analysis and anomaly detection
                    </p>
                </div>

                {/* Mode Toggle */}
                <div style={{
                    display: 'flex',
                    background: t.bgInput,
                    borderRadius: '12px',
                    padding: '4px'
                }}>
                    {['live', 'simulation', 'manual'].map(m => (
                        <button
                            key={m}
                            onClick={() => { setMode(m as 'live' | 'simulation' | 'manual'); setPackets([]); setStats({ total: 0, normal: 0, anomalies: 0, blocked: 0 }) }}
                            style={{
                                padding: '10px 20px',
                                borderRadius: '10px',
                                border: 'none',
                                background: mode === m ? `linear-gradient(135deg, ${t.primary}30, ${t.secondary}20)` : 'transparent',
                                color: mode === m ? t.primary : t.textMuted,
                                fontSize: '14px',
                                fontWeight: 600,
                                cursor: 'pointer'
                            }}
                        >
                            {m === 'live' ? '📡 Live' : m === 'simulation' ? '🧪 Simulation' : '📝 Manual'}
                        </button>
                    ))}
                </div>
            </div>

            {/* Stats Row */}
            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(4, 1fr)',
                gap: '16px',
                marginBottom: '24px'
            }}>
                {[
                    { label: 'Total Packets', value: stats.total, icon: '📦', color: t.primary },
                    { label: 'Normal Traffic', value: stats.normal, icon: '✅', color: t.success },
                    { label: 'Anomalies', value: stats.anomalies, icon: '⚠️', color: t.danger },
                    { label: 'Blocked', value: stats.blocked, icon: '🛡️', color: t.warning }
                ].map((stat, i) => (
                    <div key={i} style={{
                        ...cardStyle,
                        padding: '20px',
                        borderLeft: `4px solid ${stat.color}`
                    }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                                <div style={{ fontSize: '28px', fontWeight: 800, color: t.textPrimary }}>{stat.value}</div>
                                <div style={{ fontSize: '13px', color: t.textMuted }}>{stat.label}</div>
                            </div>
                            <div style={{ fontSize: '28px' }}>{stat.icon}</div>
                        </div>
                    </div>
                ))}
            </div>

            {mode === 'live' && (
                <div className="bg-slate-900/50 backdrop-blur-md rounded-2xl border border-slate-800 p-12 text-center flex flex-col items-center justify-center min-h-[400px]">
                    <div className="w-16 h-16 rounded-full bg-slate-800/50 flex items-center justify-center mb-6">
                        <Activity className="w-8 h-8 text-slate-500" />
                    </div>
                    <h3 className="text-xl font-bold text-white mb-2">Live monitoring unavailable</h3>
                    <p className="text-slate-400 max-w-md">
                        No live network source configured. To view network analysis, use the Manual Analysis tool or switch to Simulation mode.
                    </p>
                </div>
            )}

            {(mode === 'simulation') && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: '24px' }}>
                    <div style={cardStyle}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                            <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, margin: 0 }}>
                                📊 {mode === 'simulation' ? 'Simulation' : 'Live'} Packet Stream
                            </h3>
                            <button
                                onClick={() => setIsMonitoring(!isMonitoring)}
                                style={{
                                    padding: '10px 20px',
                                    borderRadius: '10px',
                                    border: 'none',
                                    background: isMonitoring
                                        ? `${t.danger}20`
                                        : `linear-gradient(135deg, ${t.success}, ${t.primary})`,
                                    color: isMonitoring ? t.danger : 'white',
                                    fontSize: '14px',
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '8px'
                                }}
                            >
                                {isMonitoring ? (
                                    <>
                                        <span style={{
                                            width: '8px',
                                            height: '8px',
                                            borderRadius: '50%',
                                            background: t.danger,
                                            animation: 'pulse 1s infinite'
                                        }} />
                                        Stop {mode === 'simulation' ? 'Simulation' : 'Monitoring'}
                                    </>
                                ) : `▶ Start ${mode === 'simulation' ? 'Simulation' : 'Monitoring'}`}
                            </button>
                        </div>

                        <div style={{
                            background: '#0d1117',
                            borderRadius: '12px',
                            overflow: 'hidden'
                        }}>
                            <div style={{
                                display: 'grid',
                                gridTemplateColumns: '80px 140px 140px 80px 80px 90px',
                                gap: '8px',
                                padding: '12px 16px',
                                background: 'rgba(255,255,255,0.05)',
                                borderBottom: '1px solid rgba(255,255,255,0.1)',
                                fontSize: '11px',
                                fontWeight: 700,
                                color: 'rgba(255,255,255,0.5)',
                                textTransform: 'uppercase'
                            }}>
                                <span>Time</span>
                                <span>Source</span>
                                <span>Destination</span>
                                <span>Protocol</span>
                                <span>Size</span>
                                <span>Status</span>
                            </div>

                            <div style={{ height: '400px', overflowY: 'auto' }}>
                                {packets.length === 0 ? (
                                    <div style={{
                                        padding: '60px 20px',
                                        textAlign: 'center',
                                        color: 'rgba(255,255,255,0.3)',
                                        fontSize: '14px'
                                    }}>
                                        {isMonitoring ? 'Waiting for packets...' : 'Click "Start Monitoring" to begin'}
                                    </div>
                                ) : (
                                    packets.map((packet) => (
                                        <div
                                            key={packet.id}
                                            style={{
                                                display: 'grid',
                                                gridTemplateColumns: '80px 140px 140px 80px 80px 90px',
                                                gap: '8px',
                                                padding: '10px 16px',
                                                borderBottom: '1px solid rgba(255,255,255,0.05)',
                                                fontSize: '12px',
                                                color: 'rgba(255,255,255,0.8)',
                                                background: packet.status === 'anomaly'
                                                    ? 'rgba(255, 0, 80, 0.1)'
                                                    : packet.status === 'blocked'
                                                        ? 'rgba(255, 200, 0, 0.1)'
                                                        : 'transparent',
                                                transition: 'background 0.2s'
                                            }}
                                        >
                                            <span style={{ fontFamily: 'monospace' }}>{packet.timestamp}</span>
                                            <span style={{ fontFamily: 'monospace' }}>{packet.source}</span>
                                            <span style={{ fontFamily: 'monospace' }}>{packet.destination}</span>
                                            <span style={{
                                                padding: '2px 8px',
                                                background: 'rgba(0,242,255,0.2)',
                                                borderRadius: '4px',
                                                color: '#00f2ff',
                                                fontSize: '11px',
                                                fontWeight: 600,
                                                textAlign: 'center'
                                            }}>
                                                {packet.protocol}
                                            </span>
                                            <span>{packet.size} B</span>
                                            <span style={{
                                                padding: '2px 8px',
                                                borderRadius: '4px',
                                                background: `${getStatusColor(packet.status)}20`,
                                                color: getStatusColor(packet.status),
                                                fontSize: '11px',
                                                fontWeight: 700,
                                                textTransform: 'uppercase',
                                                textAlign: 'center'
                                            }}>
                                                {packet.status}
                                            </span>
                                        </div>
                                    ))
                                )}
                                <div ref={packetsEndRef} />
                            </div>
                        </div>
                    </div>

                    {/* Sidebar */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                        {/* Network Visualization */}
                        <div style={cardStyle}>
                            <h4 style={{ color: t.textPrimary, fontSize: '16px', fontWeight: 700, marginBottom: '16px' }}>
                                🕸️ Traffic Flow
                            </h4>
                            <div style={{
                                height: '200px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{
                                    width: '60px',
                                    height: '60px',
                                    borderRadius: '50%',
                                    background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '24px',
                                    boxShadow: isMonitoring ? `0 0 30px ${t.primary}` : 'none',
                                    animation: isMonitoring ? 'pulse 2s infinite' : 'none'
                                }}>
                                    🛡️
                                </div>

                                {isMonitoring && [...Array(6)].map((_, i) => (
                                    <div key={i} style={{
                                        position: 'absolute',
                                        width: '8px',
                                        height: '8px',
                                        borderRadius: '50%',
                                        background: i % 3 === 0 ? t.danger : t.success,
                                        animation: `orbit ${2 + i * 0.5}s linear infinite`,
                                        transformOrigin: 'center',
                                        left: '50%',
                                        top: '50%'
                                    }} />
                                ))}
                            </div>
                        </div>

                        {/* Legend */}
                        <div style={cardStyle}>
                            <h4 style={{ color: t.textPrimary, fontSize: '16px', fontWeight: 700, marginBottom: '12px' }}>
                                📋 Status Legend
                            </h4>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                                {[
                                    { status: 'Normal', color: t.success, desc: 'Safe traffic' },
                                    { status: 'Anomaly', color: t.danger, desc: 'Suspicious pattern detected' },
                                    { status: 'Blocked', color: t.warning, desc: 'Firewall blocked' }
                                ].map((item, i) => (
                                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                        <div style={{
                                            width: '12px',
                                            height: '12px',
                                            borderRadius: '3px',
                                            background: item.color
                                        }} />
                                        <div>
                                            <div style={{ fontSize: '13px', fontWeight: 600, color: t.textPrimary }}>{item.status}</div>
                                            <div style={{ fontSize: '11px', color: t.textMuted }}>{item.desc}</div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {mode === 'manual' && (
                // Manual Mode
                <div style={cardStyle}>
                    <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, marginBottom: '20px' }}>
                        📝 Manual Packet Analysis
                    </h3>
                    <p style={{ color: t.textMuted, fontSize: '14px', marginBottom: '16px' }}>
                        Enter a JSON payload to analyze for anomalies
                    </p>
                    <textarea
                        value={manualInput}
                        onChange={(e) => setManualInput(e.target.value)}
                        placeholder='{"source_ip": "192.168.1.100", "dest_ip": "10.0.0.1", "port": 443, "protocol": "TCP", "payload": "..."}'
                        style={{
                            width: '100%',
                            height: '200px',
                            padding: '16px',
                            background: t.bgInput,
                            border: `1px solid ${t.border}`,
                            borderRadius: '12px',
                            color: t.textPrimary,
                            fontSize: '14px',
                            fontFamily: 'monospace',
                            resize: 'none',
                            outline: 'none'
                        }}
                    />
                    <button
                        onClick={handleManualAnalysis}
                        style={{
                            marginTop: '16px',
                            padding: '14px 28px',
                            borderRadius: '12px',
                            border: 'none',
                            background: `linear-gradient(135deg, ${t.primary}, ${t.secondary})`,
                            color: 'white',
                            fontSize: '15px',
                            fontWeight: 700,
                            cursor: 'pointer'
                        }}
                    >
                        🔍 Analyze Packet
                    </button>
                </div>
            )}

            <style jsx global>{`
                @keyframes pulse {
                    0%, 100% { opacity: 1; transform: scale(1); }
                    50% { opacity: 0.7; transform: scale(1.05); }
                }
                @keyframes orbit {
                    from { transform: rotate(0deg) translateX(60px) rotate(0deg); }
                    to { transform: rotate(360deg) translateX(60px) rotate(-360deg); }
                }
            `}</style>
        </div>
    )
}
