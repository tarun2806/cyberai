"use client"
import { useState, useEffect } from 'react'
import { useTheme, themes } from '@/contexts/ThemeContext'
import { useTenant } from '@/contexts/TenantContext'
import { api } from '@/lib/api'

interface LogEntry {
    id: number
    timestamp: string
    type: 'info' | 'warning' | 'error' | 'success'
    category: string
    message: string
    details?: string
}

export const dynamic = 'force-dynamic'

export default function LogsPage() {
    const { theme } = useTheme()
    const { activeTenant, tenantEpoch } = useTenant()
    const t = themes[theme]

    const [logs, setLogs] = useState<LogEntry[]>([])
    const [filter, setFilter] = useState<string>('all')
    const [search, setSearch] = useState('')
    const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        let cancelled = false
        setLogs([])
        setSelectedLog(null)
        setError(null)

        if (!activeTenant?.tenant_id) {
            setLoading(false)
            return
        }

        async function fetchLogs(tenantId: string) {
            setLoading(true)
            try {
                const res = await api.getTenantEvents(tenantId, 100, 0) as { items?: any[] }
                if (cancelled) return
                const mappedLogs: LogEntry[] = (res?.items || []).map((item: any, idx: number) => {
                    const category = item.threat_type || 'Network'
                    const severity = String(item.severity || 'low').toLowerCase()
                    const type = severity === 'critical' || severity === 'high' ? 'error' : severity === 'medium' ? 'warning' : 'info'
                    return {
                        id: item.id || idx,
                        timestamp: item.timestamp ? String(item.timestamp).replace('T', ' ').substring(0, 19) : '',
                        type: type as LogEntry['type'],
                        category,
                        message: `${category} detection (${item.severity || 'LOW'})`,
                        details: `Score: ${item.threat_score ?? 'N/A'} | Source: ${item.source_ip || 'N/A'} | Incident: ${item.incident_id || 'Unlinked'}`,
                    }
                })
                setLogs(mappedLogs)
                setError(null)
            } catch (err: any) {
                if (cancelled) return
                console.error('Logs fetch error:', err)
                setLogs([])
                setError(err.message || 'Failed to load tenant logs')
            } finally {
                if (!cancelled) setLoading(false)
            }
        }
        fetchLogs(activeTenant.tenant_id)
        return () => {
            cancelled = true
        }
    }, [activeTenant?.tenant_id, tenantEpoch])

    const cardStyle = {
        background: t.bgCard,
        borderRadius: '20px',
        border: `1px solid ${t.border}`,
        padding: '24px'
    }

    const getTypeColor = (type: string) => {
        switch (type) {
            case 'error': return t.danger
            case 'warning': return t.warning
            case 'success': return t.success
            default: return t.primary
        }
    }

    const getTypeIcon = (type: string) => {
        switch (type) {
            case 'error': return '❌'
            case 'warning': return '⚠️'
            case 'success': return '✅'
            default: return 'ℹ️'
        }
    }

    const filteredLogs = logs.filter(log => {
        const matchesFilter = filter === 'all' || log.type === filter || log.category.toLowerCase() === filter
        const matchesSearch = log.message.toLowerCase().includes(search.toLowerCase()) ||
            log.category.toLowerCase().includes(search.toLowerCase())
        return matchesFilter && matchesSearch
    })

    const categories = ['all', 'info', 'warning', 'error', 'success']

    return (
        <div style={{ minHeight: '100%' }}>
            {/* Header */}
            <div style={{ marginBottom: '32px' }}>
                <h1 style={{
                    fontSize: '32px',
                    fontWeight: 800,
                    margin: 0,
                    backgroundImage: `linear-gradient(135deg, ${t.textPrimary}, ${t.primary})`,
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent',
                    backgroundClip: 'text'
                }}>
                    📋 Logs & Activity
                </h1>
                <p style={{ color: t.textMuted, marginTop: '8px', fontSize: '15px' }}>
                    System logs, security events, and activity history
                </p>
            </div>

            {/* Stats */}
            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(4, 1fr)',
                gap: '16px',
                marginBottom: '24px'
            }}>
                {[
                    { label: 'Total Events', value: logs.length, icon: '📊', color: t.primary },
                    { label: 'Errors', value: logs.filter(l => l.type === 'error').length, icon: '❌', color: t.danger },
                    { label: 'Warnings', value: logs.filter(l => l.type === 'warning').length, icon: '⚠️', color: t.warning },
                    { label: 'Success', value: logs.filter(l => l.type === 'success').length, icon: '✅', color: t.success }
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

            {/* Filters & Search */}
            <div style={{
                ...cardStyle,
                display: 'flex',
                alignItems: 'center',
                gap: '16px',
                marginBottom: '24px',
                padding: '16px 24px'
            }}>
                <div style={{
                    display: 'flex',
                    background: t.bgInput,
                    borderRadius: '10px',
                    padding: '4px'
                }}>
                    {categories.map((cat) => (
                        <button
                            key={cat}
                            onClick={() => setFilter(cat)}
                            style={{
                                padding: '8px 16px',
                                borderRadius: '8px',
                                border: 'none',
                                background: filter === cat ? `${t.primary}20` : 'transparent',
                                color: filter === cat ? t.primary : t.textMuted,
                                fontSize: '13px',
                                fontWeight: 600,
                                cursor: 'pointer',
                                textTransform: 'capitalize'
                            }}
                        >
                            {cat}
                        </button>
                    ))}
                </div>

                <div style={{ flex: 1 }} />

                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    padding: '10px 16px',
                    background: t.bgInput,
                    borderRadius: '10px',
                    border: `1px solid ${t.border}`,
                    width: '300px'
                }}>
                    <span style={{ color: t.textMuted }}>🔍</span>
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search logs..."
                        style={{
                            flex: 1,
                            background: 'transparent',
                            border: 'none',
                            color: t.textPrimary,
                            fontSize: '14px',
                            outline: 'none'
                        }}
                    />
                </div>

                <button style={{
                    padding: '10px 20px',
                    borderRadius: '10px',
                    border: 'none',
                    background: `${t.primary}15`,
                    color: t.primary,
                    fontSize: '13px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px'
                }}>
                    📥 Export
                </button>
            </div>

            {/* Logs Table */}
            <div style={cardStyle}>
                <div style={{
                    display: 'grid',
                    gridTemplateColumns: '180px 100px 120px 1fr 80px',
                    gap: '16px',
                    padding: '12px 20px',
                    background: t.bgInput,
                    borderRadius: '12px',
                    marginBottom: '12px',
                    fontSize: '12px',
                    fontWeight: 700,
                    color: t.textMuted,
                    textTransform: 'uppercase'
                }}>
                    <span>Timestamp</span>
                    <span>Type</span>
                    <span>Category</span>
                    <span>Message</span>
                    <span>Action</span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {loading ? (
                        <div style={{ textAlign: 'center', padding: '60px 20px', color: t.textMuted }}>
                            Loading SOC log history...
                        </div>
                    ) : error ? (
                        <div style={{ textAlign: 'center', padding: '60px 20px', color: t.danger }}>
                            {error}
                        </div>
                    ) : filteredLogs.map((log) => (
                        <div
                            key={log.id}
                            style={{
                                display: 'grid',
                                gridTemplateColumns: '180px 100px 120px 1fr 80px',
                                gap: '16px',
                                padding: '16px 20px',
                                background: t.bgInput,
                                borderRadius: '12px',
                                alignItems: 'center',
                                border: `1px solid ${t.border}`,
                                cursor: 'pointer',
                                transition: 'all 0.2s'
                            }}
                            onClick={() => setSelectedLog(log)}
                        >
                            <span style={{ fontFamily: 'monospace', fontSize: '13px', color: t.textSecondary }}>
                                {log.timestamp}
                            </span>
                            <span style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '6px',
                                padding: '4px 10px',
                                borderRadius: '6px',
                                background: `${getTypeColor(log.type)}15`,
                                color: getTypeColor(log.type),
                                fontSize: '11px',
                                fontWeight: 700,
                                textTransform: 'uppercase'
                            }}>
                                {getTypeIcon(log.type)} {log.type}
                            </span>
                            <span style={{
                                padding: '4px 10px',
                                borderRadius: '6px',
                                background: `${t.secondary}15`,
                                color: t.secondary,
                                fontSize: '12px',
                                fontWeight: 600
                            }}>
                                {log.category}
                            </span>
                            <span style={{ color: t.textPrimary, fontSize: '14px' }}>
                                {log.message}
                            </span>
                            <button style={{
                                padding: '6px 12px',
                                borderRadius: '6px',
                                border: `1px solid ${t.border}`,
                                background: 'transparent',
                                color: t.textMuted,
                                fontSize: '12px',
                                cursor: 'pointer'
                            }}>
                                View
                            </button>
                        </div>
                    ))}
                </div>

                {filteredLogs.length === 0 && (
                    <div style={{
                        textAlign: 'center',
                        padding: '60px 20px',
                        color: t.textMuted
                    }}>
                        <div style={{ fontSize: '48px', marginBottom: '16px' }}>📭</div>
                        <div style={{ fontSize: '16px' }}>No logs found</div>
                    </div>
                )}
            </div>

            {/* Log Detail Modal */}
            {selectedLog && (
                <div
                    style={{
                        position: 'fixed',
                        inset: 0,
                        background: 'rgba(0, 0, 0, 0.6)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        zIndex: 1000
                    }}
                    onClick={() => setSelectedLog(null)}
                >
                    <div
                        style={{
                            ...cardStyle,
                            width: '500px',
                            maxHeight: '80vh',
                            overflowY: 'auto'
                        }}
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                            <h3 style={{ color: t.textPrimary, fontSize: '18px', fontWeight: 700, margin: 0 }}>
                                Log Details
                            </h3>
                            <button
                                onClick={() => setSelectedLog(null)}
                                style={{
                                    width: '32px',
                                    height: '32px',
                                    borderRadius: '8px',
                                    border: `1px solid ${t.border}`,
                                    background: t.bgInput,
                                    color: t.textPrimary,
                                    fontSize: '16px',
                                    cursor: 'pointer'
                                }}
                            >
                                ✕
                            </button>
                        </div>

                        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                            <div style={{ padding: '12px 16px', background: t.bgInput, borderRadius: '10px' }}>
                                <div style={{ fontSize: '12px', color: t.textMuted, marginBottom: '4px' }}>Timestamp</div>
                                <div style={{ color: t.textPrimary, fontFamily: 'monospace' }}>{selectedLog.timestamp}</div>
                            </div>
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                                <div style={{ padding: '12px 16px', background: t.bgInput, borderRadius: '10px' }}>
                                    <div style={{ fontSize: '12px', color: t.textMuted, marginBottom: '4px' }}>Type</div>
                                    <span style={{
                                        display: 'inline-flex',
                                        alignItems: 'center',
                                        gap: '6px',
                                        color: getTypeColor(selectedLog.type),
                                        fontWeight: 600
                                    }}>
                                        {getTypeIcon(selectedLog.type)} {selectedLog.type.toUpperCase()}
                                    </span>
                                </div>
                                <div style={{ padding: '12px 16px', background: t.bgInput, borderRadius: '10px' }}>
                                    <div style={{ fontSize: '12px', color: t.textMuted, marginBottom: '4px' }}>Category</div>
                                    <div style={{ color: t.secondary, fontWeight: 600 }}>{selectedLog.category}</div>
                                </div>
                            </div>
                            <div style={{ padding: '12px 16px', background: t.bgInput, borderRadius: '10px' }}>
                                <div style={{ fontSize: '12px', color: t.textMuted, marginBottom: '4px' }}>Message</div>
                                <div style={{ color: t.textPrimary }}>{selectedLog.message}</div>
                            </div>
                            {selectedLog.details && (
                                <div style={{ padding: '12px 16px', background: t.bgInput, borderRadius: '10px' }}>
                                    <div style={{ fontSize: '12px', color: t.textMuted, marginBottom: '4px' }}>Details</div>
                                    <div style={{ color: t.textSecondary, fontFamily: 'monospace', fontSize: '13px' }}>
                                        {selectedLog.details}
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
