'use client'

import { useState, useEffect, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import { Incident, IncidentListResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { useAuth } from '@/contexts/AuthContext'
import { useTenant } from '@/contexts/TenantContext'
import { useSocket } from '@/contexts/SocketContext'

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
  }, [activeTenant?.tenant_id, page, statusFilter, severityFilter])

  useEffect(() => {
    setMounted(true)
    setIncidents([])
    setError(null)
    fetchIncidents()
  }, [fetchIncidents, tenantEpoch])
  
  // Listen for real-time WebSocket incident updates
  useEffect(() => {
    const handleIncidentEvent = (event: any) => {
      // Refresh incidents list when any incident creation/update broadcast arrives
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

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">SOC Incident Command</h1>
          <p className="text-slate-400 text-sm mt-1">Real-time correlated multi-vector security incident intelligence</p>
        </div>
        <div className="bg-slate-800/80 border border-slate-700/70 rounded-lg px-4 py-2 text-xs font-mono text-slate-300">
          Total Tracked Incidents: <span className="text-cyan-400 font-bold">{total}</span>
        </div>
      </div>

      {/* Backend Filters Bar */}
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4 flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-[140px]">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1) }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
          >
            <option value="">All Statuses</option>
            <option value="OPEN">Open</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="CONTAINED">Contained</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
        </div>

        <div className="flex-1 min-w-[140px]">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">Severity</label>
          <select
            value={severityFilter}
            onChange={(e) => { setSeverityFilter(e.target.value); setPage(1) }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
          >
            <option value="">All Severities</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>
        </div>

        <div className="flex-1 min-w-[160px]">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">Threat Type</label>
          <select
            value={threatTypeFilter}
            onChange={(e) => { setThreatTypeFilter(e.target.value); setPage(1) }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
          >
            <option value="">All Vectors</option>
            <option value="NETWORK">Network Anomaly</option>
            <option value="MALWARE">Malware</option>
            <option value="PHISHING">Phishing</option>
            <option value="AUTH">Authentication</option>
            <option value="HTTP">HTTP Exploit</option>
            <option value="PORT_SCAN">Port Scan</option>
            <option value="ZERO_DAY">Zero Day</option>
          </select>
        </div>

        <div className="flex-1 min-w-[160px]">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">Assigned To</label>
          <select
            value={assignedFilter}
            onChange={(e) => { setAssignedFilter(e.target.value); setPage(1) }}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
          >
            <option value="">All Analysts</option>
            <option value={user?.email || ''}>Assigned to Me</option>
            <option value="UNASSIGNED">Unassigned</option>
          </select>
        </div>

        {(statusFilter || severityFilter || assignedFilter || threatTypeFilter) && (
          <button
            onClick={() => {
              setStatusFilter('')
              setSeverityFilter('')
              setAssignedFilter('')
              setThreatTypeFilter('')
              setPage(1)
            }}
            className="px-3 py-2 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
          >
            Clear Filters
          </button>
        )}
      </div>

      {/* Error State */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-4 text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && (
        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-12 text-center text-slate-400">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-cyan-400 mb-3" />
          <p className="text-sm font-medium">Querying backend SOC incident intelligence...</p>
        </div>
      )}

      {/* Empty State */}
      {!loading && incidents.length === 0 && (
        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-12 text-center text-slate-400">
          <svg className="w-12 h-12 text-slate-600 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h3 className="text-lg font-medium text-slate-300">No Incidents Found</h3>
          <p className="text-slate-500 text-sm mt-1">No security incidents match the selected backend filters.</p>
        </div>
      )}

      {/* Incidents Table */}
      {!loading && incidents.length > 0 && (
        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl overflow-hidden shadow-lg">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-900/90 text-xs font-semibold uppercase tracking-wider text-slate-400 border-b border-slate-700">
                  <th className="px-4 py-3.5">Incident ID</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5">Severity</th>
                  <th className="px-4 py-3.5">Threat Type</th>
                  <th className="px-4 py-3.5">Host / User Target</th>
                  <th className="px-4 py-3.5 text-center">Score</th>
                  <th className="px-4 py-3.5 text-center">Events</th>
                  <th className="px-4 py-3.5">Assigned Analyst</th>
                  <th className="px-4 py-3.5">Last Seen</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/50 text-sm">
                {incidents.map((incident) => {
                  const scorePct = Math.round((incident.aggregate_score || 0) * 100)
                  return (
                    <tr
                      key={incident.incident_id}
                      onClick={() => handleIncidentClick(incident.incident_id)}
                      className="hover:bg-slate-700/40 cursor-pointer transition-colors duration-150"
                    >
                      <td className="px-4 py-3.5 font-mono text-cyan-400 font-bold whitespace-nowrap">
                        {incident.incident_id}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <span className={`inline-flex items-center px-2.5 py-1 rounded-md text-xs font-semibold ${
                          incident.status === 'OPEN' ? 'bg-blue-500/15 text-blue-400 border border-blue-500/30' :
                          incident.status === 'INVESTIGATING' ? 'bg-purple-500/15 text-purple-400 border border-purple-500/30' :
                          incident.status === 'CONTAINED' ? 'bg-amber-500/15 text-amber-400 border border-amber-500/30' :
                          incident.status === 'RESOLVED' ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' :
                          'bg-slate-500/15 text-slate-400 border border-slate-500/30'
                        }`}>
                          {incident.status}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <SeverityBadge severity={incident.severity as any} />
                      </td>
                      <td className="px-4 py-3.5 text-slate-200 font-medium whitespace-nowrap">
                        {incident.primary_threat_type}
                      </td>
                      <td className="px-4 py-3.5 font-mono text-slate-300 whitespace-nowrap text-xs">
                        {incident.source_ip || incident.user_id || 'N/A'}
                      </td>
                      <td className="px-4 py-3.5 text-center whitespace-nowrap">
                        <span className={`px-2.5 py-1 rounded text-xs font-mono font-bold ${
                          scorePct >= 80 ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                          scorePct >= 60 ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                          'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                        }`}>
                          {scorePct}%
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-center font-mono text-slate-300 whitespace-nowrap">
                        {incident.event_count}
                      </td>
                      <td className="px-4 py-3.5 text-slate-300 whitespace-nowrap">
                        {incident.assigned_to ? (
                          <span className="font-medium text-purple-300">{incident.assigned_to}</span>
                        ) : (
                          <span className="text-slate-500 italic">Unassigned</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-slate-400 text-xs font-mono whitespace-nowrap">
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

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between pt-4 text-xs">
          <span className="text-slate-400">
            Showing Page <span className="text-white font-semibold">{page}</span> of{' '}
            <span className="text-white font-semibold">{totalPages}</span> ({total} items)
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3.5 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-medium disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-700 transition-colors"
            >
              Previous
            </button>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="px-3.5 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white font-medium disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-700 transition-colors"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
