'use client'

import { useState, useEffect, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import { Incident } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { useAuth } from '@/contexts/AuthContext'
import { useTenant } from '@/contexts/TenantContext'
import { useSocket } from '@/contexts/SocketContext'
import { ShieldCheck, ChevronLeft, ChevronRight, SlidersHorizontal } from 'lucide-react'
import { cn } from '@/lib/utils'

const selectClass = "w-full bg-white/[0.03] border border-line rounded-lg px-3 py-2 text-[13px] text-ink-100 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"

const statusStyle = (status: string) => {
  switch (status) {
    case 'OPEN': return 'text-accent border-accent/25 bg-accent/[0.07]'
    case 'INVESTIGATING': return 'text-violet border-violet/25 bg-violet/[0.07]'
    case 'CONTAINED': return 'text-amber-300 border-amber-400/25 bg-amber-400/[0.07]'
    case 'RESOLVED': return 'text-emerald-300 border-emerald-400/25 bg-emerald-400/[0.07]'
    default: return 'text-ink-400 border-ink-500/30 bg-ink-500/[0.07]'
  }
}

const scoreStyle = (pct: number) => {
  if (pct >= 80) return 'text-red-300 border-red-400/25 bg-red-400/[0.08]'
  if (pct >= 60) return 'text-amber-300 border-amber-400/25 bg-amber-400/[0.08]'
  return 'text-yellow-300 border-yellow-400/25 bg-yellow-400/[0.08]'
}

export default function IncidentsPage() {
  const [mounted, setMounted] = useState(false)
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)

  // Backend-supported Filters
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [severityFilter, setSeverityFilter] = useState<string>('')
  const [assignedFilter, setAssignedFilter] = useState<string>('')
  const [threatTypeFilter, setThreatTypeFilter] = useState<string>('')

  const { user } = useAuth()
  const { activeTenant, tenantEpoch } = useTenant()
  const router = useRouter()
  const { onIncidentEvent, removeIncidentEventListener } = useSocket()

  const fetchIncidents = useCallback(async () => {
    const requestTenantId = activeTenant?.tenant_id
    if (!requestTenantId) {
      setIncidents([])
      setTotal(0)
      setTotalPages(1)
      setLoading(false)
      return
    }
    try {
      setLoading(true)
      const params: Record<string, string | number | undefined> = {
        page,
        page_size: 50,
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
        primary_threat_type: threatTypeFilter || undefined,
        assigned_to: assignedFilter || undefined,
      }
      const response = await api.getTenantIncidents(requestTenantId, params) as {
        items?: Incident[]
        total_pages?: number
        total?: number
      }
      setIncidents(response.items || [])
      setTotalPages(response.total_pages || 1)
      setTotal(response.total || 0)
      setError(null)
    } catch (err: any) {
      console.error('Failed to fetch tenant incidents:', err)
      setIncidents([])
      setError(err.message || 'Failed to load incidents')
    } finally {
      setLoading(false)
    }
  }, [activeTenant?.tenant_id, page, statusFilter, severityFilter, threatTypeFilter, assignedFilter])

  useEffect(() => {
    setMounted(true)
    setIncidents([])
    setError(null)
    fetchIncidents()
  }, [fetchIncidents, tenantEpoch])

  // Listen for real-time WebSocket incident updates
  useEffect(() => {
    const handleIncidentEvent = () => {
      fetchIncidents()
    }

    onIncidentEvent(handleIncidentEvent)

    return () => {
      removeIncidentEventListener(handleIncidentEvent)
    }
  }, [onIncidentEvent, removeIncidentEventListener, fetchIncidents])

  const handleIncidentClick = (incidentId: string) => {
    router.push(`/dashboard/incidents/${incidentId}`)
  }

  if (!mounted) return null

  const hasFilters = statusFilter || severityFilter || assignedFilter || threatTypeFilter

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="eyebrow mb-2">SOC operations</p>
          <h1 className="text-[26px] font-bold text-white tracking-tight leading-none">Incident Command</h1>
          <p className="text-[13px] text-ink-500 mt-2">Correlated multi-vector security incident intelligence</p>
        </div>
        <div className="flex items-center gap-2 px-3.5 py-2 rounded-lg border border-line bg-white/[0.03] font-mono text-[11px] text-ink-400">
          <span className="text-ink-600 uppercase tracking-wider">Tracked</span>
          <span className="kpi-value text-accent font-bold text-sm">{total}</span>
        </div>
      </div>

      {/* Filters */}
      <div className="panel p-4">
        <div className="flex items-center gap-2 mb-3.5">
          <SlidersHorizontal className="w-3.5 h-3.5 text-ink-500" />
          <span className="eyebrow">Filters</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
          <div>
            <label className="eyebrow block mb-1.5">Status</label>
            <select value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }} className={selectClass}>
              <option value="">All statuses</option>
              <option value="OPEN">Open</option>
              <option value="INVESTIGATING">Investigating</option>
              <option value="CONTAINED">Contained</option>
              <option value="RESOLVED">Resolved</option>
              <option value="CLOSED">Closed</option>
            </select>
          </div>
          <div>
            <label className="eyebrow block mb-1.5">Severity</label>
            <select value={severityFilter} onChange={(e) => { setSeverityFilter(e.target.value); setPage(1) }} className={selectClass}>
              <option value="">All severities</option>
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
              <option value="CRITICAL">Critical</option>
            </select>
          </div>
          <div>
            <label className="eyebrow block mb-1.5">Threat vector</label>
            <select value={threatTypeFilter} onChange={(e) => { setThreatTypeFilter(e.target.value); setPage(1) }} className={selectClass}>
              <option value="">All vectors</option>
              <option value="NETWORK">Network Anomaly</option>
              <option value="MALWARE">Malware</option>
              <option value="PHISHING">Phishing</option>
              <option value="AUTH">Authentication</option>
              <option value="HTTP">HTTP Exploit</option>
              <option value="PORT_SCAN">Port Scan</option>
              <option value="ZERO_DAY">Zero Day</option>
            </select>
          </div>
          <div>
            <label className="eyebrow block mb-1.5">Assigned to</label>
            <select value={assignedFilter} onChange={(e) => { setAssignedFilter(e.target.value); setPage(1) }} className={selectClass}>
              <option value="">All analysts</option>
              <option value={user?.email || ''}>Assigned to me</option>
              <option value="UNASSIGNED">Unassigned</option>
            </select>
          </div>
        </div>
        {hasFilters && (
          <button
            onClick={() => {
              setStatusFilter('')
              setSeverityFilter('')
              setAssignedFilter('')
              setThreatTypeFilter('')
              setPage(1)
            }}
            className="mt-3 text-[11px] font-mono font-semibold uppercase tracking-wider text-ink-500 hover:text-accent transition-colors"
          >
            Clear filters ×
          </button>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-xl border border-red-400/25 bg-red-400/[0.06] p-4 text-[13px] text-red-300">
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="panel p-12 text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-2 border-accent/20 border-t-accent mb-4" />
          <p className="text-[13px] font-mono text-ink-400">Querying incident intelligence…</p>
        </div>
      )}

      {/* Empty */}
      {!loading && incidents.length === 0 && (
        <div className="panel p-14 text-center">
          <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-emerald-400/10 border border-emerald-400/20 flex items-center justify-center">
            <ShieldCheck className="w-7 h-7 text-emerald-300" />
          </div>
          <h3 className="text-[15px] font-semibold text-ink-100">No incidents found</h3>
          <p className="text-[13px] text-ink-500 mt-1.5">No security incidents match the selected filters.</p>
        </div>
      )}

      {/* Table */}
      {!loading && incidents.length > 0 && (
        <div className="panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-line-subtle">
                  {['Incident ID', 'Status', 'Severity', 'Vector', 'Target', 'Score', 'Events', 'Analyst', 'Last seen'].map(h => (
                    <th key={h} className="px-4 py-3 eyebrow whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle text-[13px]">
                {incidents.map((incident) => {
                  const scorePct = Math.round((incident.aggregate_score || 0) * 100)
                  return (
                    <tr
                      key={incident.incident_id}
                      onClick={() => handleIncidentClick(incident.incident_id)}
                      className="hover:bg-white/[0.025] cursor-pointer transition-colors"
                    >
                      <td className="px-4 py-3.5 font-mono text-accent font-semibold whitespace-nowrap">
                        {incident.incident_id}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <span className={cn('inline-flex items-center px-2 py-0.5 rounded border text-[10px] font-mono font-semibold uppercase tracking-wider', statusStyle(incident.status))}>
                          {incident.status}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <SeverityBadge severity={incident.severity as any} />
                      </td>
                      <td className="px-4 py-3.5 text-ink-200 font-medium whitespace-nowrap">
                        {incident.primary_threat_type}
                      </td>
                      <td className="px-4 py-3.5 font-mono text-ink-300 whitespace-nowrap text-xs">
                        {incident.source_ip || incident.user_id || 'N/A'}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <span className={cn('inline-flex items-center px-2 py-0.5 rounded border kpi-value text-[11px] font-bold', scoreStyle(scorePct))}>
                          {scorePct}%
                        </span>
                      </td>
                      <td className="px-4 py-3.5 kpi-value text-ink-300 whitespace-nowrap">
                        {incident.event_count}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        {incident.assigned_to ? (
                          <span className="text-violet font-medium text-[12px]">{incident.assigned_to}</span>
                        ) : (
                          <span className="text-ink-600 italic text-[12px]">Unassigned</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-ink-500 text-[11px] font-mono whitespace-nowrap">
                        {incident.last_seen ? new Date(incident.last_seen).toLocaleString() : 'N/A'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <span className="text-[12px] font-mono text-ink-500">
            Page <span className="text-ink-200 font-semibold">{page}</span> / <span className="text-ink-200 font-semibold">{totalPages}</span> · {total} records
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-line bg-white/[0.03] text-[12px] font-medium text-ink-200 hover:bg-white/[0.06] hover:border-line-strong transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Previous
            </button>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-line bg-white/[0.03] text-[12px] font-medium text-ink-200 hover:bg-white/[0.06] hover:border-line-strong transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            >
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
