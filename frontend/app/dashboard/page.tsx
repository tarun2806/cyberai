"use client"
import { useState, useEffect } from 'react'
import Link from 'next/link'
import { PieChart, Pie, Cell, ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import {
    ShieldAlert,
    Lock,
    Search,
    Users,
    ArrowUpRight,
    ArrowDownRight,
    Radio,
    Bug,
    Activity,
    AlertTriangle,
    type LucideIcon
} from 'lucide-react'
import { motion } from 'framer-motion'
import { ForensicBadge } from '@/components/ForensicBadge'
import { api } from '@/lib/api'
import { useAuth } from '@/contexts/AuthContext'
import { useTenant } from '@/contexts/TenantContext'
import { useSocket } from '@/contexts/SocketContext'
import { cn } from '@/lib/utils'

interface HealthSummary {
  status?: string
  database?: string
  redis?: string
  models_loaded?: number
  firebase?: { configured?: boolean }
}

interface DashboardStats {
  threats_count: number
  quarantined_count: number
  scans_today: number
  users_protected: number
  pie_data?: Array<{ name: string, value: number, color: string }>
  trend_data?: Array<{ date: string, threats: number, recommended: number }>
}

type Accent = 'cyan' | 'violet' | 'emerald' | 'red' | 'orange' | 'amber'

const accentMap: Record<Accent, { icon: string; glow: string; chip: string }> = {
    cyan:    { icon: 'text-accent',        glow: 'bg-accent/10',        chip: 'border-accent/20 bg-accent/[0.07] text-accent' },
    violet:  { icon: 'text-violet',        glow: 'bg-violet/10',        chip: 'border-violet/20 bg-violet/[0.07] text-violet' },
    emerald: { icon: 'text-emerald-300',   glow: 'bg-emerald-400/10',   chip: 'border-emerald-400/20 bg-emerald-400/[0.07] text-emerald-300' },
    red:     { icon: 'text-red-300',       glow: 'bg-red-400/10',       chip: 'border-red-400/20 bg-red-400/[0.07] text-red-300' },
    orange:  { icon: 'text-orange-300',    glow: 'bg-orange-400/10',    chip: 'border-orange-400/20 bg-orange-400/[0.07] text-orange-300' },
    amber:   { icon: 'text-amber-300',     glow: 'bg-amber-400/10',     chip: 'border-amber-400/20 bg-amber-400/[0.07] text-amber-300' },
}

interface StatCardProps {
    title: string
    value: number | string
    icon: LucideIcon
    color: Accent
    change?: string
    delta?: 'up' | 'down'
    delay: number
}

const StatCard = ({ title, value, icon: Icon, color, change, delta = 'up', delay }: StatCardProps) => {
    const a = accentMap[color]
    return (
        <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
            className="panel panel-hover p-5 relative overflow-hidden group"
        >
            <div className={cn('absolute -right-8 -top-8 w-28 h-28 rounded-full blur-2xl opacity-60 transition-opacity group-hover:opacity-100', a.glow)} />

            <div className="flex items-start justify-between mb-5">
                <div className={cn('w-10 h-10 rounded-lg border flex items-center justify-center', a.chip)}>
                    <Icon className={cn('w-5 h-5', a.icon)} strokeWidth={1.8} />
                </div>
                {change && (
                    <div className={cn(
                        'flex items-center gap-1 text-[11px] font-mono font-semibold px-2 py-1 rounded-md border',
                        delta === 'up'
                            ? 'text-emerald-300 bg-emerald-400/[0.07] border-emerald-400/20'
                            : 'text-red-300 bg-red-400/[0.07] border-red-400/20'
                    )}>
                        {delta === 'up' ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
                        {change}
                    </div>
                )}
            </div>

            <div className="relative">
                <div className="kpi-value text-[32px] leading-none font-bold text-white mb-1.5">{value}</div>
                <p className="text-[13px] text-ink-400 font-medium">{title}</p>
            </div>
        </motion.div>
    )
}

const chartTooltipStyle = {
    backgroundColor: '#10151f',
    border: '1px solid rgba(148,163,184,0.16)',
    borderRadius: '10px',
    fontSize: '12px',
    fontFamily: 'JetBrains Mono, monospace',
    boxShadow: '0 16px 40px rgba(0,0,0,0.6)',
}

export const dynamic = 'force-dynamic'

function normalizeExplanation(explanation: unknown): string[] {
    if (Array.isArray(explanation)) return explanation.map(String).filter(Boolean)
    if (typeof explanation === 'string' && explanation.trim()) return [explanation.trim()]
    if (explanation && typeof explanation === 'object') {
        const reason = (explanation as Record<string, unknown>).reason
        if (typeof reason === 'string' && reason.trim()) return [reason.trim()]
    }
    return []
}

function formatEventTime(ts: unknown): string {
    if (!ts) return '—'
    const d = new Date(String(ts))
    if (Number.isNaN(d.getTime())) return '—'
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export default function Dashboard() {
  const { user, loading: authLoading } = useAuth()
  const { activeTenant, tenantEpoch, loading: tenantLoading } = useTenant()
  const [mounted, setMounted] = useState(false)
  const [stats, setStats] = useState<DashboardStats>({
    threats_count: 0,
    quarantined_count: 0,
    scans_today: 0,
    users_protected: 0
  })
  const [threats, setThreats] = useState<any[]>([])
  const [health, setHealth] = useState<HealthSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setMounted(true)
  }, [])

  useEffect(() => {
    let cancelled = false
    api.get<HealthSummary>('/api/health')
      .then((h) => { if (!cancelled) setHealth(h) })
      .catch(() => { if (!cancelled) setHealth(null) })
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    if (authLoading || tenantLoading) {
      setLoading(true)
      return
    }
    if (!user || !activeTenant?.tenant_id) {
      setThreats([])
      setStats({ threats_count: 0, quarantined_count: 0, scans_today: 0, users_protected: 0 })
      setError(null)
      setLoading(false)
      return
    }

    let cancelled = false
    setLoading(true)
    setThreats([])
    setError(null)

    async function fetchData() {
        try {
            const [statsData, historyData] = await Promise.all([
                api.get<DashboardStats>('/api/agent/status'),
                api.get<any[]>('/api/history?limit=5')
            ])
            if (cancelled) return
            setStats(statsData)
            setThreats(historyData || [])
            setError(null)
        } catch (err: any) {
            if (cancelled) return
            console.error("Dashboard fetch error:", err)
            setError(err.message || "Failed to load dashboard data")
        } finally {
            if (!cancelled) setLoading(false)
        }
    }
    fetchData()
    return () => {
      cancelled = true
    }
  }, [authLoading, tenantLoading, user, activeTenant?.tenant_id, tenantEpoch])

  const { isConnected, lastEvent } = useSocket()

  useEffect(() => {
      if (lastEvent) {
          setThreats(prev => {
              if (prev.some(t => t.id === lastEvent.id)) return prev;
              return [lastEvent, ...prev].slice(0, 50);
          })
      }
  }, [lastEvent])

  const pieData = stats.pie_data && stats.pie_data.length > 0 ? stats.pie_data : []
  const trendData = stats.trend_data && stats.trend_data.length > 0 ? stats.trend_data : []

  const severityStyle = (severity: string) => {
      switch (severity) {
          case 'critical': return { dot: 'bg-red-400', chip: 'text-red-300 border-red-400/20 bg-red-400/[0.07]' }
          case 'high': return { dot: 'bg-orange-400', chip: 'text-orange-300 border-orange-400/20 bg-orange-400/[0.07]' }
          case 'medium': return { dot: 'bg-amber-400', chip: 'text-amber-300 border-amber-400/20 bg-amber-400/[0.07]' }
          default: return { dot: 'bg-emerald-400', chip: 'text-emerald-300 border-emerald-400/20 bg-emerald-400/[0.07]' }
      }
  }

  return (
    <div className="space-y-6 pb-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-5">
            <div>
                <p className="eyebrow mb-2">Operations overview</p>
                <h1 className="text-[28px] font-bold text-white tracking-tight leading-none">
                    Mission Control
                </h1>
                <p className="text-[13px] text-ink-500 mt-2">Real-time threat intelligence across your estate</p>
            </div>

            <div className="flex items-center gap-3">
                <ForensicBadge />
                <div className="flex items-center gap-2.5 px-3.5 py-2 rounded-lg border border-line bg-white/[0.03] backdrop-blur-sm">
                    {isConnected ? (
                        <>
                            <span className="status-dot bg-emerald-400 text-emerald-400" />
                            <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-emerald-300">Stream live</span>
                        </>
                    ) : (
                        <>
                            <span className="status-dot bg-red-400 text-red-400" />
                            <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-red-300">Stream down</span>
                        </>
                    )}
                </div>
            </div>
        </div>

        {/* KPI grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard title="Threat events" value={stats.threats_count.toLocaleString()} icon={ShieldAlert} color="red" delay={0} />
            <StatCard title="Containment actions" value={stats.quarantined_count.toLocaleString()} icon={Lock} color="orange" delta="down" delay={0.06} />
            <StatCard title="Analyses today" value={stats.scans_today.toLocaleString()} icon={Search} color="cyan" delay={0.12} />
            <StatCard title="Protected operators" value={stats.users_protected.toLocaleString()} icon={Users} color="emerald" delay={0.18} />
        </div>

        {/* Service availability strip (backed by GET /api/health) */}
        <div className="panel px-4 py-3 flex flex-wrap items-center gap-x-6 gap-y-2 text-[11px] font-mono">
            <span className="eyebrow">Services</span>
            {[
                { label: 'API', val: health?.status || 'UNKNOWN', ok: health?.status === 'healthy' },
                { label: 'Database', val: health?.database || 'UNKNOWN', ok: health?.database === 'healthy' },
                { label: 'Redis', val: health?.redis || 'UNKNOWN', ok: health?.redis === 'healthy' },
                { label: 'Firebase', val: health?.firebase?.configured ? 'configured' : 'unavailable', ok: Boolean(health?.firebase?.configured) },
                { label: 'Models', val: typeof health?.models_loaded === 'number' ? `${health.models_loaded} loaded` : 'UNKNOWN', ok: (health?.models_loaded ?? 0) > 0 },
            ].map((svc) => (
                <div key={svc.label} className="flex items-center gap-2">
                    <span className={cn('w-1.5 h-1.5 rounded-full', svc.ok ? 'bg-emerald-400' : 'bg-amber-400')} />
                    <span className="text-ink-500">{svc.label}</span>
                    <span className={cn('uppercase tracking-wider font-semibold', svc.ok ? 'text-emerald-300' : 'text-amber-300')}>
                        {svc.val}
                    </span>
                </div>
            ))}
        </div>

        {/* Quick actions strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {[
                { href: '/dashboard/phishing', label: 'Phishing Scan', sub: 'URL & MIME email', icon: ShieldAlert, tone: 'text-accent border-accent/20 bg-accent/[0.05]' },
                { href: '/dashboard/malware', label: 'Malware Scan', sub: 'PE & static non-PE', icon: Bug, tone: 'text-amber-300 border-amber-400/20 bg-amber-400/[0.05]' },
                { href: '/dashboard/network', label: 'Network Monitor', sub: '78-feature flow ML', icon: Activity, tone: 'text-violet border-violet/20 bg-violet/[0.05]' },
                { href: '/dashboard/incidents', label: 'Incidents', sub: 'Correlated cases', icon: AlertTriangle, tone: 'text-red-300 border-red-400/20 bg-red-400/[0.05]' },
            ].map((item) => (
                <Link
                    key={item.href}
                    href={item.href}
                    className="panel panel-hover p-3.5 flex items-center gap-3 group"
                >
                    <div className={cn('w-9 h-9 rounded-lg border flex items-center justify-center shrink-0', item.tone)}>
                        <item.icon className="w-4 h-4" strokeWidth={1.9} />
                    </div>
                    <div className="min-w-0 flex-1">
                        <div className="text-[13px] font-semibold text-ink-100 group-hover:text-white truncate">{item.label}</div>
                        <div className="text-[11px] text-ink-500 truncate">{item.sub}</div>
                    </div>
                    <ArrowUpRight className="w-3.5 h-3.5 text-ink-600 group-hover:text-accent shrink-0 transition-colors" />
                </Link>
            ))}
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.24, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                className="lg:col-span-2 panel p-5 relative overflow-hidden"
            >
                <div className="flex items-center justify-between mb-5">
                    <div>
                        <p className="eyebrow mb-1">Telemetry</p>
                        <h3 className="text-[15px] font-semibold text-white">Threat detection trends</h3>
                    </div>
                    <div className="flex items-center gap-4">
                        <span className="flex items-center gap-1.5 text-[11px] font-mono text-violet">
                            <span className="w-2 h-0.5 rounded bg-violet inline-block" /> Threats
                        </span>
                        <span className="flex items-center gap-1.5 text-[11px] font-mono text-accent">
                            <span className="w-2 h-0.5 rounded bg-accent inline-block" /> Contained
                        </span>
                    </div>
                </div>

                <div className="h-[280px] w-full min-w-0">
                    {mounted && trendData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                            <AreaChart data={trendData} margin={{ top: 4, right: 4, bottom: 0, left: -18 }}>
                                <defs>
                                    <linearGradient id="gThreats" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#818cf8" stopOpacity={0.28} />
                                        <stop offset="100%" stopColor="#818cf8" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="gContained" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.28} />
                                        <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 6" stroke="rgba(148,163,184,0.08)" vertical={false} />
                                <XAxis
                                    dataKey="date"
                                    stroke="#5d6a7e"
                                    axisLine={false}
                                    tickLine={false}
                                    fontSize={11}
                                    fontFamily="JetBrains Mono, monospace"
                                    dy={8}
                                />
                                <YAxis
                                    stroke="#5d6a7e"
                                    axisLine={false}
                                    tickLine={false}
                                    fontSize={11}
                                    fontFamily="JetBrains Mono, monospace"
                                />
                                <Tooltip contentStyle={chartTooltipStyle} itemStyle={{ color: '#a3adbd' }} cursor={{ stroke: 'rgba(148,163,184,0.2)' }} />
                                <Area type="monotone" dataKey="threats" stroke="#818cf8" strokeWidth={2} fillOpacity={1} fill="url(#gThreats)" />
                                <Area type="monotone" dataKey="recommended" stroke="#22d3ee" strokeWidth={2} fillOpacity={1} fill="url(#gContained)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="h-full flex items-center justify-center">
                            <span className="text-[13px] font-mono text-ink-600">Awaiting telemetry…</span>
                        </div>
                    )}
                </div>
            </motion.div>

            {/* Attack vectors donut */}
            <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                className="panel p-5 flex flex-col"
            >
                <div className="mb-4">
                    <p className="eyebrow mb-1">Distribution</p>
                    <h3 className="text-[15px] font-semibold text-white">Attack vectors</h3>
                </div>
                <div className="flex-1 min-h-[190px] min-w-0 relative">
                    {mounted && pieData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                            <PieChart>
                                <Pie
                                    data={pieData}
                                    innerRadius={52}
                                    outerRadius={72}
                                    paddingAngle={4}
                                    dataKey="value"
                                    stroke="none"
                                    cornerRadius={4}
                                >
                                    {pieData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} fillOpacity={0.85} />
                                    ))}
                                </Pie>
                                <Tooltip contentStyle={chartTooltipStyle} itemStyle={{ color: '#a3adbd' }} />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="absolute inset-0 flex items-center justify-center">
                            <span className="text-[13px] font-mono text-ink-600">No data</span>
                        </div>
                    )}
                    {pieData.length > 0 && (
                        <div className="absolute inset-0 flex items-center justify-center flex-col pointer-events-none">
                            <span className="kpi-value text-[26px] font-bold text-white">{stats.threats_count.toLocaleString()}</span>
                            <span className="eyebrow mt-1">Events</span>
                        </div>
                    )}
                </div>

                <div className="mt-5 space-y-2.5">
                    {pieData.map((item, i) => (
                        <div key={i} className="flex items-center gap-2.5">
                            <span className="w-2 h-2 rounded-[3px] shrink-0" style={{ backgroundColor: item.color }} />
                            <span className="text-[12px] text-ink-300 truncate">{item.name}</span>
                            <span className="flex-1 border-b border-dashed border-line" />
                            <span className="kpi-value text-[12px] font-semibold text-ink-100">{item.value}%</span>
                        </div>
                    ))}
                    {pieData.length === 0 && (
                        <p className="text-[12px] text-ink-600 text-center py-4">Vector distribution will appear once telemetry accumulates.</p>
                    )}
                </div>
            </motion.div>
        </div>

        {/* Threat feed */}
        <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.36, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
            className="panel overflow-hidden"
        >
            <div className="px-5 py-4 border-b border-line-subtle flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                    <Radio className="w-4 h-4 text-red-300" />
                    <h3 className="text-[15px] font-semibold text-white">Live threat feed</h3>
                    {isConnected && <span className="status-dot bg-red-400 text-red-400" />}
                </div>
                <Link href="/dashboard/logs" className="text-[11px] font-mono font-semibold uppercase tracking-wider text-accent hover:text-accent-strong transition-colors">
                    View full log →
                </Link>
            </div>

            <div className="divide-y divide-line-subtle">
                {loading ? (
                    <div className="p-8 space-y-3">
                        {[0, 1, 2].map(i => <div key={i} className="skeleton h-12 w-full" />)}
                    </div>
                ) : error ? (
                    <div className="p-8 text-center text-[13px] font-mono text-red-300">{error}</div>
                ) : threats.length === 0 ? (
                    <div className="p-10 text-center">
                        <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-emerald-400/10 border border-emerald-400/20 flex items-center justify-center">
                            <ShieldAlert className="w-5 h-5 text-emerald-300" />
                        </div>
                        <p className="text-[13px] font-medium text-ink-300">No threat events detected</p>
                        <p className="text-[12px] text-ink-500 mt-1">The perimeter is holding. New detections will stream here in real time.</p>
                    </div>
                ) : threats.map((threat, i) => {
                    const explanations = normalizeExplanation(threat?.explanation)
                    const rawType = String(threat?.threat_type || threat?.signal_type || threat?.detection_domain || '').trim()
                    const type = rawType ? rawType.replace(/_/g, ' ') : 'Unclassified'
                    const title = threat?.action || 'Anomaly detected'
                    const desc = explanations.length > 0 ? explanations.join('  ·  ') : 'No explanation recorded'
                    const severity = String(threat?.severity || 'low').toLowerCase()
                    const sev = severityStyle(severity)
                    const time = formatEventTime(threat?.timestamp)
                    return (
                        <div key={threat?.id || i} className="px-5 py-3.5 hover:bg-white/[0.02] transition-colors flex items-center gap-4 group">
                            <span className={cn('w-2 h-2 rounded-full shrink-0', sev.dot)} />
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                                    <span className={cn('inline-flex items-center px-2 py-0.5 rounded border text-[10px] font-mono font-semibold uppercase tracking-wider', sev.chip)}>
                                        {severity}
                                    </span>
                                    <span className="text-[11px] font-mono text-ink-500 uppercase tracking-wider">{type}</span>
                                </div>
                                <h4 className="text-[13px] font-semibold text-ink-100 truncate group-hover:text-accent transition-colors">{title}</h4>
                                <p className="text-[12px] text-ink-500 truncate mt-0.5">{desc}</p>
                            </div>
                            <span className="kpi-value text-[11px] text-ink-600 shrink-0">{time}</span>
                        </div>
                    );
                })}
            </div>
        </motion.div>
    </div>
  )
}
