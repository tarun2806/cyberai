'use client'

import React, { useState, useEffect } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'
import { RelatedIncident, RelatedIncidentListResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'

interface RelatedIncidentsProps {
  incidentId: string
}

export const RelatedIncidents: React.FC<RelatedIncidentsProps> = ({ incidentId }) => {
  const [related, setRelated] = useState<RelatedIncident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (incidentId) {
      fetchRelatedIncidents()
    }
  }, [incidentId])

  const fetchRelatedIncidents = async () => {
    try {
      setLoading(true)
      const res = await api.getRelatedIncidents(incidentId) as RelatedIncidentListResponse
      setRelated(res.related_incidents || [])
      setError(null)
    } catch (err: any) {
      console.error('Failed to fetch related incidents:', err)
      setError(err.message || 'Failed to load related incidents')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
        <div className="text-slate-400 text-sm text-center py-4">Loading related incidents...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-3 rounded-lg text-sm">{error}</div>
      </div>
    )
  }

  if (related.length === 0) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center">
        <div className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-slate-800 text-slate-500 mb-2">
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
          </svg>
        </div>
        <h4 className="text-slate-300 font-medium text-sm">No related incidents found</h4>
        <p className="text-slate-500 text-xs mt-1">No other active or historic incidents share correlated pivots with this incident.</p>
      </div>
    )
  }

  return (
    <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 mb-4 border-b border-slate-700/50">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-lg font-semibold text-white">Correlated Related Incidents</h3>
            <span className="px-2 py-0.5 rounded text-xs font-mono font-medium bg-slate-800 text-slate-400 border border-slate-700">
              {related.length}
            </span>
          </div>
          <p className="text-slate-400 text-xs mt-1">
            Distinct incident lifecycles sharing evidence vectors or host pivots. <span className="text-amber-400/90 font-medium">(Not merged)</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {related.map((item) => (
          <Link
            key={item.incident_id}
            href={`/dashboard/incidents/${item.incident_id}`}
            className="block bg-slate-900/70 border border-slate-700/70 rounded-lg p-4 hover:border-cyan-500/50 hover:bg-slate-900 transition-all duration-200 group"
          >
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="font-mono text-cyan-400 font-semibold group-hover:underline text-sm">
                {item.incident_id}
              </span>
              <div className="flex items-center gap-2">
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                  item.status === 'OPEN' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                  item.status === 'INVESTIGATING' ? 'bg-purple-500/10 text-purple-400 border border-purple-500/20' :
                  item.status === 'CONTAINED' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                  item.status === 'RESOLVED' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                  'bg-slate-500/10 text-slate-400 border border-slate-500/20'
                }`}>
                  {item.status}
                </span>
                <SeverityBadge severity={item.severity as any} />
              </div>
            </div>

            <div className="text-sm font-medium text-slate-200 mb-2">
              {item.primary_threat_type}
            </div>

            <div className="bg-slate-800/80 rounded px-2.5 py-1.5 border border-slate-700/50 text-xs mb-3">
              <span className="text-slate-400">Relationship: </span>
              <span className="text-amber-300 font-medium">{item.relationship_reason}</span>
            </div>

            <div className="flex items-center justify-between text-xs text-slate-400 pt-2 border-t border-slate-800">
              <div>
                Score: <span className="text-white font-mono font-medium">{(item.aggregate_score * 100).toFixed(0)}%</span>
              </div>
              <div>
                Pivot: <span className="text-slate-300 font-mono">{item.source_ip || item.user_id || 'N/A'}</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}

export default RelatedIncidents
