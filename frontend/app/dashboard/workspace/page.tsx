"use client"

import React, { useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { Building2, ShieldAlert, Activity, FileCheck2, Zap, RefreshCw, type LucideIcon } from 'lucide-react'
import { useTenant } from '@/contexts/TenantContext'
import { useSocket } from '@/contexts/SocketContext'
import { api } from '@/lib/api'
import { cn } from '@/lib/utils'

interface IncidentItem {
    incident_id: string
    severity: string
    status: string
    primary_threat_type?: string
    aggregate_score?: number
}

interface EventItem {
    id: number
    severity?: string
    threat_type?: string
    threat_score?: number
    timestamp?: string | null
}

interface AuditItem {
    id: number
    action: string
    resource?: string
    success: boolean
    timestamp?: string | null
}

const severityChip = (sev: string) => {
    switch (sev?.toUpperCase()) {
        case 'CRITICAL': return 'text-red-300 border-red-400/25 bg-red-400/[0.08]'
        case 'HIGH': return 'text-orange-300 border-orange-400/25 bg-orange-400/[0.08]'
        case 'MEDIUM': return 'text-amber-300 border-amber-400/25 bg-amber-400/[0.08]'
        default: return 'text-emerald-300 border-emerald-400/25 bg-emerald-400/[0.08]'
    }
}

export default function TenantWorkspacePage() {
    const { activeTenant, tenantEpoch, loading: tenantLoading, error: tenantError, hasPermission } = useTenant()
    const { connectionState } = useSocket()
    const [incidents, setIncidents] = useState<IncidentItem[]>([])
    const [events, setEvents] = useState<EventItem[]>([])
    const [soarCount, setSoarCount] = useState<number>(0)
    const [audits, setAudits] = useState<AuditItem[]>([])
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const requestSeqRef = useRef(0)

    const loadWorkspaceData = async (tenantId: string) => {
        const seq = ++requestSeqRef.current
        setLoading(true)
        setError(null)
        try {
            const [incRes, evRes, soarRes] = await Promise.all([
                api.getTenantIncidents(tenantId, { page: 1, page_size: 20 }) as Promise<{ items?: IncidentItem[] }>,
                api.getTenantEvents(tenantId, 20, 0) as Promise<{ items?: EventItem[] }>,
                api.getTenantSOARActions(tenantId, 20) as Promise<{ items?: unknown[] }>,
            ])
            if (seq !== requestSeqRef.current) return
            setIncidents(incRes?.items || [])
            setEvents(evRes?.items || [])
            setSoarCount((soarRes?.items || []).length)

            if (hasPermission('export_reports')) {
                const auditRes = await api.getTenantAuditLogs(tenantId, 20) as { items?: AuditItem[] }
                if (seq !== requestSeqRef.current) return
                setAudits(auditRes?.items || [])
            } else {
                setAudits([])
            }
        } catch (err: any) {
            if (seq !== requestSeqRef.current) return
            setError(err?.message || 'Failed to load workspace telemetry.')
            setIncidents([])
            setEvents([])
            setSoarCount(0)
            setAudits([])
        } finally {
            if (seq === requestSeqRef.current) setLoading(false)
        }
    }

    useEffect(() => {
        // Invalidate in-flight requests and clear previous tenant state immediately on switch
        requestSeqRef.current += 1
        setIncidents([])
        setEvents([])
        setSoarCount(0)
        setAudits([])
        setError(null)

        if (activeTenant?.tenant_id) {
            loadWorkspaceData(activeTenant.tenant_id)
        }
        return () => {
            requestSeqRef.current += 1
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeTenant?.tenant_id, tenantEpoch])

    if (tenantLoading) {
        return (
            <div className="flex items-center gap-3 text-ink-500 py-10">
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span className="text-[13px] font-mono">Loading tenant workspace…</span>
            </div>
        )
    }

    if (!activeTenant) {
        return (
            <div className="panel p-12 text-center max-w-lg mx-auto">
                <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-white/[0.03] border border-line flex items-center justify-center">
                    <Building2 className="w-7 h-7 text-ink-600" />
                </div>
                <h1 className="text-[16px] font-semibold text-ink-100">No active tenant workspace</h1>
                <p className="text-[13px] text-ink-500 mt-2 leading-relaxed">
                    {tenantError || 'Sign in with a user assigned to an active workspace to view tenant-scoped security data.'}
                </p>
            </div>
        )
    }

    const stats: { label: string; value: React.ReactNode; icon: LucideIcon; chip: string }[] = [
        { label: 'Scoped incidents', value: incidents.length, icon: ShieldAlert, chip: 'border-amber-400/20 bg-amber-400/[0.06] text-amber-300' },
        { label: 'Threat events', value: events.length, icon: Activity, chip: 'border-accent/20 bg-accent/[0.06] text-accent' },
        { label: 'SOAR actions', value: soarCount, icon: Zap, chip: 'border-violet/20 bg-violet/[0.06] text-violet' },
        { label: 'Audit records', value: hasPermission('export_reports') ? audits.length : 'Restricted', icon: FileCheck2, chip: 'border-emerald-400/20 bg-emerald-400/[0.06] text-emerald-300' },
    ]

    return (
        <div className="space-y-5 pb-8">
            {/* Header */}
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <p className="eyebrow mb-2">Tenant workspace</p>
                    <h1 className="text-[24px] font-bold text-white tracking-tight flex items-center gap-3">
                        <span className="w-10 h-10 rounded-xl bg-accent/[0.08] border border-accent/20 flex items-center justify-center">
                            <Building2 className="w-5 h-5 text-accent" strokeWidth={1.8} />
                        </span>
                        {activeTenant.name}
                    </h1>
                    <p className="text-[11px] font-mono text-ink-500 mt-2 uppercase tracking-wider">
                        {activeTenant.tenant_id} · {activeTenant.role} · stream {connectionState}
                    </p>
                </div>
                <button
                    type="button"
                    onClick={() => loadWorkspaceData(activeTenant.tenant_id)}
                    disabled={loading}
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-accent/10 border border-accent/25 text-accent text-[12px] font-semibold hover:bg-accent/15 transition-all disabled:opacity-50"
                >
                    <RefreshCw className={cn('w-3.5 h-3.5', loading && 'animate-spin')} />
                    Refresh
                </button>
            </div>

            {error && (
                <div role="alert" className="rounded-xl border border-red-400/25 bg-red-400/[0.06] p-4 text-[13px] text-red-300">
                    {error}
                </div>
            )}

            {/* KPI cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {stats.map((s) => (
                    <div key={s.label} className="panel px-4 py-4 flex items-center gap-3.5">
                        <div className={cn('w-10 h-10 rounded-lg border flex items-center justify-center shrink-0', s.chip)}>
                            <s.icon className="w-5 h-5" strokeWidth={1.8} />
                        </div>
                        <div className="min-w-0">
                            <div className="kpi-value text-[22px] font-bold text-white leading-none">{s.value}</div>
                            <div className="eyebrow mt-1.5 truncate">{s.label}</div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Lists */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <section className="panel p-5">
                    <h2 className="text-[14px] font-semibold text-white mb-3">Tenant incidents</h2>
                    {incidents.length === 0 ? (
                        <p className="text-[12px] text-ink-600 py-4">No incidents recorded for this workspace.</p>
                    ) : (
                        <ul className="divide-y divide-line-subtle">
                            {incidents.map((inc) => (
                                <li key={inc.incident_id} className="py-2.5 flex items-center justify-between gap-2 text-[12px]">
                                    <Link
                                        href={`/dashboard/incidents/${encodeURIComponent(inc.incident_id)}`}
                                        className="font-mono text-accent font-semibold hover:text-accent-strong transition-colors"
                                    >
                                        {inc.incident_id}
                                    </Link>
                                    <span className="text-ink-500">{inc.primary_threat_type || 'UNKNOWN'}</span>
                                    <span className={cn('px-2 py-0.5 rounded border text-[10px] font-mono font-bold uppercase tracking-wider', severityChip(inc.severity))}>
                                        {inc.severity}
                                    </span>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>

                <section className="panel p-5">
                    <h2 className="text-[14px] font-semibold text-white mb-3">Tenant audit trail</h2>
                    {!hasPermission('export_reports') ? (
                        <p className="text-[12px] text-ink-600 py-4">Audit log access requires Analyst, Admin, or Owner role.</p>
                    ) : audits.length === 0 ? (
                        <p className="text-[12px] text-ink-600 py-4">No audit entries recorded for this workspace.</p>
                    ) : (
                        <ul className="divide-y divide-line-subtle">
                            {audits.map((a) => (
                                <li key={a.id} className="py-2.5 flex items-center justify-between gap-2 text-[12px]">
                                    <span className="font-mono text-ink-200 truncate">{a.action}</span>
                                    <span className={cn('font-mono font-bold text-[10px] uppercase tracking-wider', a.success ? 'text-emerald-300' : 'text-red-300')}>
                                        {a.success ? 'Success' : 'Denied'}
                                    </span>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>
            </div>
        </div>
    )
}
