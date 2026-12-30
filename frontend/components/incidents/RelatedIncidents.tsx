'use client'

import React, { useState, useEffect, useCallback } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'
import { RelatedIncident, RelatedIncidentListResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { GitBranch, Link2, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface RelatedIncidentsProps {
  incidentId: string
}

export const RelatedIncidents: React.FC<RelatedIncidentsProps> = ({ incidentId }) => {
  const [related, setRelated] = useState<RelatedIncident[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchRelatedIncidents = useCallback(async () => {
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
  }, [incidentId])

  useEffect(() => {
    if (incidentId) {
      fetchRelatedIncidents()
    }
  }, [incidentId, fetchRelatedIncidents])

  if (loading) {
    return (
      <div className="panel p-6 text-center text-ink-500 text-[13px]">
        <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2 text-accent" />
        Loading related incidents…
      </div>
    )
  }

  if (error) {
    return (
      <div className="panel p-6">
        <div className="bg-red-400/10 border border-red-400/25 text-red-300 p-3 rounded-lg text-[13px]">{error}</div>
      </div>
    )
  }

  if (related.length === 0) {
    return (
      <div className="panel p-6 text-center">
        <div className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-white/[0.04] border border-line text-ink-600 mb-2.5">
          <Link2 className="w-5 h-5" strokeWidth={1.8} />
        </div>
        <h4 className="text-ink-300 font-medium text-[13px]">No related incidents found</h4>
        <p className="text-ink-600 text-[11px] mt-1 max-w-sm mx-auto">
          No other active or historic incidents share correlated pivots with this incident.
        </p>
      </div>
    )
  }

  return (
    <div className="panel p-6">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 mb-4 border-b border-line-subtle">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2">
              <GitBranch className="w-4.5 h-4.5 w-5 h-5 text-violet" strokeWidth={1.8} />
              Correlated related incidents
            </h3>
            <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-medium bg-white/[0.05] text-ink-400 border border-line">
              {related.length}
            </span>
          </div>
          <p className="text-ink-500 text-[11px] mt-1">
            Distinct incident lifecycles sharing evidence vectors or host pivots. <span className="text-amber-300/90 font-medium">(Not merged)</span>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {related.map((item) => (
          <Link
            key={item.incident_id}
            href={`/dashboard/incidents/${item.incident_id}`}
            className="block bg-void/50 border border-line-subtle rounded-lg p-4 hover:border-accent/50 hover:bg-void/80 transition-all duration-200 group"
          >
            <div className="flex items-center justify-between gap-2 mb-2">
              <span className="font-mono text-accent font-semibold group-hover:underline text-[13px]">
                {item.incident_id}
              </span>
              <div className="flex items-center gap-1.5">
                <span className={cn(
                  'px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider border',
                  item.status === 'OPEN' ? 'bg-blue-400/10 text-blue-300 border-blue-400/25' :
                  item.status === 'INVESTIGATING' ? 'bg-violet/10 text-violet border-violet/25' :
                  item.status === 'CONTAINED' ? 'bg-amber-400/10 text-amber-300 border-amber-400/25' :
                  item.status === 'RESOLVED' ? 'bg-emerald-400/10 text-emerald-300 border-emerald-400/25' :
                  'bg-white/[0.05] text-ink-500 border-line'
                )}>
                  {item.status}
                </span>
                <SeverityBadge severity={item.severity as any} />
              </div>
            </div>

            <div className="text-[13px] font-medium text-ink-100 mb-2">
              {item.primary_threat_type}
            </div>

            <div className="bg-void/70 rounded-md px-2.5 py-1.5 border border-line-subtle text-[11px] mb-3">
              <span className="text-ink-600">Relationship: </span>
              <span className="text-amber-300 font-medium">{item.relationship_reason}</span>
            </div>

            <div className="flex items-center justify-between text-[11px] text-ink-500 pt-2 border-t border-line-subtle font-mono">
              <div>
                Score: <span className="text-ink-100 font-medium">{(item.aggregate_score * 100).toFixed(0)}%</span>
              </div>
              <div>
                Pivot: <span className="text-ink-300">{item.source_ip || item.user_id || 'N/A'}</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}

export default RelatedIncidents
