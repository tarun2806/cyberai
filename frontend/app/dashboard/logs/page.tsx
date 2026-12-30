"use client"
import { useState, useEffect } from 'react'
import { useTenant } from '@/contexts/TenantContext'
import { api } from '@/lib/api'
import {
    Search,
    Download,
    FileText,
    AlertOctagon,
    AlertTriangle,
    Info,
    CheckCircle2,
    X,
    type LucideIcon
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface LogEntry {
    id: number
    timestamp: string
    type: 'info' | 'warning' | 'error' | 'success'
    category: string
    message: string
    details?: string
}

export const dynamic = 'force-dynamic'

const typeConfig: Record<LogEntry['type'], { icon: LucideIcon; chip: string; dot: string }> = {
    error: { icon: AlertOctagon, chip: 'border-red-400/25 bg-red-400/[0.08] text-red-300', dot: 'bg-red-400' },
    warning: { icon: AlertTriangle, chip: 'border-amber-400/25 bg-amber-400/[0.08] text-amber-300', dot: 'bg-amber-400' },
    success: { icon: CheckCircle2, chip: 'border-emerald-400/25 bg-emerald-400/[0.08] text-emerald-300', dot: 'bg-emerald-400' },
    info: { icon: Info, chip: 'border-accent/25 bg-accent/[0.07] text-accent', dot: 'bg-accent' },
}

const categories = ['all', 'info', 'warning', 'error'] as const

function csvEscape(value: unknown): string {
    const raw = String(value ?? '')
    const neutralized = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw
    return `"${neutralized.replace(/"/g, '""')}"`
}

export default function LogsPage() {
    const { activeTenant, tenantEpoch } = useTenant()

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

    const filteredLogs = logs.filter(log => {
        const matchesFilter = filter === 'all' || log.type === filter || log.category.toLowerCase() === filter
        const matchesSearch = log.message.toLowerCase().includes(search.toLowerCase()) ||
            log.category.toLowerCase().includes(search.toLowerCase())
        return matchesFilter && matchesSearch
    })

    const stats = [
        { label: 'Total events', value: logs.length, icon: FileText, color: 'text-accent', chip: 'border-accent/20 bg-accent/[0.06]' },
        { label: 'Errors', value: logs.filter(l => l.type === 'error').length, icon: AlertOctagon, color: 'text-red-300', chip: 'border-red-400/20 bg-red-400/[0.06]' },
        { label: 'Warnings', value: logs.filter(l => l.type === 'warning').length, icon: AlertTriangle, color: 'text-amber-300', chip: 'border-amber-400/20 bg-amber-400/[0.06]' },
        { label: 'Success', value: logs.filter(l => l.type === 'success').length, icon: CheckCircle2, color: 'text-emerald-300', chip: 'border-emerald-400/20 bg-emerald-400/[0.06]' },
    ]

    return (
        <div className="space-y-5 pb-8">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-5">
                <div>
                    <p className="eyebrow mb-2">Audit · activity</p>
                    <h1 className="text-[26px] font-bold text-white tracking-tight leading-none">
                        Logs & Activity
                    </h1>
                    <p className="text-[13px] text-ink-500 mt-2">
                        Tenant-scoped security events and system activity.
                    </p>
                </div>
                <button
                    type="button"
                    disabled={filteredLogs.length === 0}
                    onClick={() => {
                        const header = ['timestamp', 'type', 'category', 'message', 'details']
                        const rows = filteredLogs.map((l) =>
                            [l.timestamp, l.type, l.category, l.message, l.details || ''].map(csvEscape).join(',')
                        )
                        const csv = [header.join(','), ...rows].join('\n')
                        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
                        const url = URL.createObjectURL(blob)
                        const a = document.createElement('a')
                        a.href = url
                        a.download = `cyberai-logs-${activeTenant?.tenant_id || 'workspace'}.csv`
                        a.click()
                        URL.revokeObjectURL(url)
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-line bg-white/[0.03] text-[12px] font-semibold text-ink-300 hover:bg-white/[0.06] hover:text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed"
                >
                    <Download className="w-3.5 h-3.5" /> Export CSV
                </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                {stats.map((stat) => (
                    <div key={stat.label} className="panel px-4 py-4 flex items-center gap-3.5">
                        <div className={cn('w-10 h-10 rounded-lg border flex items-center justify-center shrink-0', stat.chip)}>
                            <stat.icon className={cn('w-5 h-5', stat.color)} strokeWidth={1.8} />
                        </div>
                        <div className="min-w-0">
                            <div className="kpi-value text-[22px] font-bold text-white leading-none">{stat.value}</div>
                            <div className="eyebrow mt-1.5 truncate">{stat.label}</div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Filters */}
            <div className="panel px-4 py-3.5 flex flex-wrap items-center gap-3">
                <div className="flex gap-1 p-1 rounded-lg border border-line bg-void/60">
                    {categories.map((cat) => (
                        <button
                            key={cat}
                            onClick={() => setFilter(cat)}
                            className={cn(
                                'px-3 py-1.5 rounded-md text-[12px] font-semibold capitalize transition-all',
                                filter === cat ? 'bg-accent/15 text-accent border border-accent/30' : 'text-ink-500 hover:text-ink-200 border border-transparent'
                            )}
                        >
                            {cat}
                        </button>
                    ))}
                </div>

                <div className="flex-1 min-w-[200px] relative">
                    <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-ink-600" />
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search logs…"
                        className="w-full bg-void/60 border border-line rounded-lg pl-10 pr-4 py-2 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
                    />
                </div>
            </div>

            {/* Log list */}
            <div className="panel overflow-hidden">
                <div className="grid grid-cols-[170px_110px_130px_1fr_70px] gap-4 px-5 py-3 border-b border-line-subtle bg-void/50">
                    {['Timestamp', 'Type', 'Category', 'Message', ''].map((h, i) => (
                        <span key={i} className="eyebrow">{h}</span>
                    ))}
                </div>

                <div className="divide-y divide-line-subtle">
                    {loading ? (
                        <div className="p-14 text-center">
                            <div className="inline-block animate-spin rounded-full h-8 w-8 border-2 border-accent/20 border-t-accent mb-4" />
                            <p className="text-[13px] font-mono text-ink-500">Loading SOC log history…</p>
                        </div>
                    ) : error ? (
                        <div className="p-14 text-center text-[13px] font-mono text-red-300">{error}</div>
                    ) : filteredLogs.map((log) => {
                        const cfg = typeConfig[log.type] || typeConfig.info
                        const Icon = cfg.icon
                        return (
                            <div
                                key={log.id}
                                className="grid grid-cols-[170px_110px_130px_1fr_70px] gap-4 px-5 py-3.5 items-center cursor-pointer hover:bg-white/[0.02] transition-colors"
                                onClick={() => setSelectedLog(log)}
                            >
                                <span className="font-mono text-[11px] text-ink-500 whitespace-nowrap">{log.timestamp}</span>
                                <span className={cn('inline-flex items-center gap-1.5 px-2 py-0.5 rounded border text-[10px] font-mono font-bold uppercase tracking-wider w-fit', cfg.chip)}>
                                    <Icon className="w-3 h-3" /> {log.type}
                                </span>
                                <span className="px-2 py-0.5 rounded border border-violet/25 bg-violet/[0.07] text-violet text-[11px] font-semibold w-fit">
                                    {log.category}
                                </span>
                                <span className="text-[13px] text-ink-200 truncate">{log.message}</span>
                                <button className="text-[11px] font-mono font-semibold text-ink-500 hover:text-accent transition-colors text-right">
                                    View →
                                </button>
                            </div>
                        )
                    })}
                </div>

                {!loading && !error && filteredLogs.length === 0 && (
                    <div className="p-14 text-center">
                        <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-white/[0.03] border border-line flex items-center justify-center">
                            <FileText className="w-5 h-5 text-ink-600" />
                        </div>
                        <div className="text-[14px] font-semibold text-ink-300">No logs found</div>
                        <div className="text-[12px] text-ink-600 mt-1">Adjust filters or wait for new events.</div>
                    </div>
                )}
            </div>

            {/* Detail modal */}
            {selectedLog && (
                <div
                    className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-[100] p-4"
                    onClick={() => setSelectedLog(null)}
                >
                    <div
                        className="panel w-full max-w-[480px] max-h-[80vh] overflow-y-auto scrollbar-thin p-6 animate-scale-in"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="flex items-center justify-between mb-5">
                            <h3 className="text-[16px] font-semibold text-white">Log details</h3>
                            <button
                                onClick={() => setSelectedLog(null)}
                                aria-label="Close"
                                className="w-8 h-8 rounded-lg border border-line bg-white/[0.03] text-ink-400 hover:text-white hover:bg-white/[0.06] transition-colors flex items-center justify-center"
                            >
                                <X className="w-4 h-4" />
                            </button>
                        </div>

                        <div className="space-y-3">
                            <div className="px-4 py-3 rounded-lg bg-void/60 border border-line-subtle">
                                <div className="eyebrow mb-1">Timestamp</div>
                                <div className="font-mono text-[12px] text-ink-100">{selectedLog.timestamp}</div>
                            </div>
                            <div className="grid grid-cols-2 gap-3">
                                <div className="px-4 py-3 rounded-lg bg-void/60 border border-line-subtle">
                                    <div className="eyebrow mb-1">Type</div>
                                    <span className="inline-flex items-center gap-1.5 text-[12px] font-mono font-bold uppercase tracking-wider" style={{ color: selectedLog.type === 'error' ? '#f87171' : selectedLog.type === 'warning' ? '#fbbf24' : selectedLog.type === 'success' ? '#34d399' : '#22d3ee' }}>
                                        {selectedLog.type}
                                    </span>
                                </div>
                                <div className="px-4 py-3 rounded-lg bg-void/60 border border-line-subtle">
                                    <div className="eyebrow mb-1">Category</div>
                                    <div className="text-[13px] font-semibold text-violet">{selectedLog.category}</div>
                                </div>
                            </div>
                            <div className="px-4 py-3 rounded-lg bg-void/60 border border-line-subtle">
                                <div className="eyebrow mb-1">Message</div>
                                <div className="text-[13px] text-ink-200">{selectedLog.message}</div>
                            </div>
                            {selectedLog.details && (
                                <div className="px-4 py-3 rounded-lg bg-void/60 border border-line-subtle">
                                    <div className="eyebrow mb-1">Details</div>
                                    <div className="font-mono text-[11px] text-ink-400 leading-relaxed break-all">{selectedLog.details}</div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
