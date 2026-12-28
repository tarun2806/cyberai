"use client"

import React, { useEffect, useState } from 'react'
import { Building2, ShieldAlert, Activity, FileCheck2, Zap, RefreshCw } from 'lucide-react'
import { useTenant } from '@/contexts/TenantContext'
import { useSocket } from '@/contexts/SocketContext'
import { api } from '@/lib/api'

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

export default function TenantWorkspacePage() {
    const { activeTenant, tenantEpoch, loading: tenantLoading, error: tenantError, hasPermission } = useTenant()
    const { connectionState } = useSocket()
    const [incidents, setIncidents] = useState<IncidentItem[]>([])
    const [events, setEvents] = useState<EventItem[]>([])
    const [soarCount, setSoarCount] = useState<number>(0)
    const [audits, setAudits] = useState<AuditItem[]>([])
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    const loadWorkspaceData = async (tenantId: string) => {
        setLoading(true)
        setError(null)
        try {
            const [incRes, evRes, soarRes] = await Promise.all([
                api.getTenantIncidents(tenantId, { page: 1, page_size: 20 }) as Promise<{ items?: IncidentItem[] }>,
                api.getTenantEvents(tenantId, 20, 0) as Promise<{ items?: EventItem[] }>,
                api.getTenantSOARActions(tenantId, 20) as Promise<{ items?: unknown[] }>,
            ])
            setIncidents(incRes?.items || [])
            setEvents(evRes?.items || [])
            setSoarCount((soarRes?.items || []).length)

            if (hasPermission('export_reports')) {
                const auditRes = await api.getTenantAuditLogs(tenantId, 20) as { items?: AuditItem[] }
                setAudits(auditRes?.items || [])
            } else {
                setAudits([])
            }
        } catch (err: any) {
            setError(err?.message || 'Failed to load workspace telemetry.')
            setIncidents([])
            setEvents([])
            setSoarCount(0)
            setAudits([])
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        // Clear previous tenant state immediately on switch
        setIncidents([])
        setEvents([])
        setSoarCount(0)
        setAudits([])
        setError(null)

        if (activeTenant?.tenant_id) {
            loadWorkspaceData(activeTenant.tenant_id)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [activeTenant?.tenant_id, tenantEpoch])

    if (tenantLoading) {
        return <div className="p-8 text-slate-400 text-sm animate-pulse">Loading tenant workspace...</div>
    }

    if (!activeTenant) {
        return (
            <div className="p-8 rounded-2xl bg-slate-900/50 border border-slate-800 text-center space-y-2">
                <Building2 className="w-8 h-8 text-slate-500 mx-auto" />
                <h1 className="text-lg font-bold text-white">No Active Tenant Workspace</h1>
                <p className="text-sm text-slate-400">
                    {tenantError || 'Sign in with a user assigned to an active workspace to view tenant-scoped security data.'}
                </p>
            </div>
        )
    }

    return (
        <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                        <Building2 className="w-6 h-6 text-cyan-400" />
                        <span>{activeTenant.name}</span>
                    </h1>
                    <p className="text-xs font-mono text-slate-400 mt-1">
                        TENANT: {activeTenant.tenant_id} · ROLE: {activeTenant.role.toUpperCase()} · STREAM: {connectionState.toUpperCase()}
                    </p>
                </div>
                <button
                    type="button"
                    onClick={() => loadWorkspaceData(activeTenant.tenant_id)}
                    disabled={loading}
                    className="px-4 py-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-xs font-semibold flex items-center gap-2 hover:bg-cyan-500/20 disabled:opacity-50"
                >
                    <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                    Refresh
                </button>
            </div>

            {error && (
                <div role="alert" className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
                    {error}
                </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800">
                    <div className="text-xs text-slate-400 flex items-center gap-2"><ShieldAlert className="w-4 h-4 text-amber-400" /> Scoped Incidents</div>
                    <div className="text-2xl font-bold text-white mt-2">{incidents.length}</div>
                </div>
                <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800">
                    <div className="text-xs text-slate-400 flex items-center gap-2"><Activity className="w-4 h-4 text-cyan-400" /> Threat Events</div>
                    <div className="text-2xl font-bold text-white mt-2">{events.length}</div>
                </div>
                <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800">
                    <div className="text-xs text-slate-400 flex items-center gap-2"><Zap className="w-4 h-4 text-purple-400" /> SOAR Actions</div>
                    <div className="text-2xl font-bold text-white mt-2">{soarCount}</div>
                </div>
                <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800">
                    <div className="text-xs text-slate-400 flex items-center gap-2"><FileCheck2 className="w-4 h-4 text-emerald-400" /> Audit Records</div>
                    <div className="text-2xl font-bold text-white mt-2">{hasPermission('export_reports') ? audits.length : 'Restricted'}</div>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <section className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
                    <h2 className="text-sm font-bold text-white">Tenant Incidents</h2>
                    {incidents.length === 0 ? (
                        <p className="text-xs text-slate-500">No incidents recorded for this workspace.</p>
                    ) : (
                        <ul className="divide-y divide-slate-800/80 text-xs">
                            {incidents.map((inc) => (
                                <li key={inc.incident_id} className="py-2 flex items-center justify-between gap-2">
                                    <span className="font-mono text-slate-200">{inc.incident_id}</span>
                                    <span className="text-slate-400">{inc.primary_threat_type || 'UNKNOWN'}</span>
                                    <span className="font-semibold text-amber-300">{inc.severity}</span>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>

                <section className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
                    <h2 className="text-sm font-bold text-white">Tenant Audit Trail</h2>
                    {!hasPermission('export_reports') ? (
                        <p className="text-xs text-slate-500">Audit log access requires Analyst, Admin, or Owner role.</p>
                    ) : audits.length === 0 ? (
                        <p className="text-xs text-slate-500">No audit entries recorded for this workspace.</p>
                    ) : (
                        <ul className="divide-y divide-slate-800/80 text-xs">
                            {audits.map((a) => (
                                <li key={a.id} className="py-2 flex items-center justify-between gap-2">
                                    <span className="font-mono text-slate-200 truncate">{a.action}</span>
                                    <span className={a.success ? 'text-emerald-400' : 'text-red-400'}>
                                        {a.success ? 'SUCCESS' : 'DENIED'}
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
