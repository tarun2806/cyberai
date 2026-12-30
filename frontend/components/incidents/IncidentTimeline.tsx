'use client'

import React, { useState, useEffect, useCallback } from 'react'
import { api } from '@/lib/api'
import { IncidentTimelineEntry, IncidentTimelineResponse } from '@/lib/types/api'
import { History, Loader2 } from 'lucide-react'

interface IncidentTimelineProps {
  incidentId: string
}

export const IncidentTimeline: React.FC<IncidentTimelineProps> = ({ incidentId }) => {
  const [timeline, setTimeline] = useState<IncidentTimelineEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchTimeline = useCallback(async () => {
    try {
      setLoading(true)
      const res = await api.getIncidentTimeline(incidentId) as IncidentTimelineResponse
      setTimeline(res.timeline || [])
      setError(null)
    } catch (err: any) {
      console.error('Failed to fetch incident timeline:', err)
      setError(err.message || 'Failed to load incident timeline')
    } finally {
      setLoading(false)
    }
  }, [incidentId])

  useEffect(() => {
    if (incidentId) {
      fetchTimeline()
    }
  }, [incidentId, fetchTimeline])

  const getTypeBadge = (type: string) => {
    switch (type) {
      case 'incident_created':
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-blue-400/10 text-blue-300 border border-blue-400/25">Incident created</span>
      case 'threat_event':
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-orange-400/10 text-orange-300 border border-orange-400/25">Threat alert</span>
      case 'status_changed':
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-amber-400/10 text-amber-300 border border-amber-400/25">Status update</span>
      case 'assignment_changed':
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-violet/10 text-violet border border-violet/25">Assignment</span>
      case 'analyst_note':
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-emerald-400/10 text-emerald-300 border border-emerald-400/25">Analyst note</span>
      default:
        return <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider bg-white/[0.05] text-ink-400 border border-line">{type}</span>
    }
  }

  const renderTimelineContent = (entry: IncidentTimelineEntry) => {
    const data = entry.data || {}
    switch (entry.type) {
      case 'incident_created':
        return (
          <div className="text-[13px] text-ink-200">
            Created incident <span className="font-mono font-medium text-accent">{data.incident_id}</span> with severity{' '}
            <span className="font-semibold text-amber-300">{data.severity}</span> ({data.primary_threat_type})
          </div>
        )
      case 'threat_event':
        return (
          <div className="text-[13px] text-ink-200">
            Detected <span className="font-semibold text-orange-300">{data.threat_type || 'Threat Event'}</span> (score{' '}
            <span className="font-mono text-amber-300">{data.threat_score}</span>)
            {data.source_ip && <span className="text-ink-500 text-[11px] ml-2 font-mono">From {data.source_ip}</span>}
            {data.explanation && <p className="text-ink-500 text-[11px] mt-1 leading-relaxed">{data.explanation}</p>}
          </div>
        )
      case 'status_changed':
        return (
          <div className="text-[13px] text-ink-200">
            Status updated from <span className="font-mono text-ink-500">{data.old_status}</span> to{' '}
            <span className="font-mono font-semibold text-accent">{data.new_status}</span> by{' '}
            <span className="text-ink-300">{data.updated_by || 'Analyst'}</span>
          </div>
        )
      case 'assignment_changed':
        return (
          <div className="text-[13px] text-ink-200">
            Incident assigned to <span className="font-semibold text-violet">{data.assigned_to || 'Unassigned'}</span> by{' '}
            <span className="text-ink-300">{data.updated_by || 'System'}</span>
          </div>
        )
      case 'analyst_note':
        return (
          <div className="text-[13px] text-ink-200">
            <span className="font-medium text-emerald-300">{data.author}:</span> &ldquo;{data.content}&rdquo;
          </div>
        )
      default:
        return (
          <div className="text-[13px] text-ink-300">
            {Object.keys(data).length > 0 ? (
              <span className="font-mono text-[11px]">{JSON.stringify(data)}</span>
            ) : (
              'Activity recorded'
            )}
          </div>
        )
    }
  }

  if (loading) {
    return (
      <div className="panel p-6 text-center text-ink-500 text-[13px]">
        <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2 text-accent" />
        Loading timeline events…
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

  if (timeline.length === 0) {
    return (
      <div className="panel p-6 text-center text-ink-500 text-[13px]">
        No timeline events recorded.
      </div>
    )
  }

  return (
    <div className="panel p-6">
      <div className="flex items-center justify-between pb-4 mb-6 border-b border-line-subtle">
        <h3 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2.5">
          <History className="w-4.5 h-4.5 w-5 h-5 text-accent" strokeWidth={1.8} />
          Chronological timeline
        </h3>
        <span className="text-[11px] text-ink-500 font-mono">{timeline.length} entries</span>
      </div>

      <div className="relative pl-7 space-y-5 before:absolute before:left-[9px] before:top-2.5 before:bottom-2.5 before:w-px before:bg-gradient-to-b before:from-accent/40 before:via-line before:to-line">
        {timeline.map((entry, idx) => (
          <div key={idx} className="relative flex items-start group">
            {/* Timeline dot */}
            <div className="absolute -left-[31px] top-2 w-3.5 h-3.5 rounded-full bg-panel border-2 border-accent" />

            {/* Entry content */}
            <div className="flex-1 bg-void/50 border border-line-subtle rounded-lg p-4 hover:border-line-strong transition-colors">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                {getTypeBadge(entry.type)}
                <span className="text-[11px] font-mono text-ink-500">
                  {entry.timestamp ? new Date(entry.timestamp).toLocaleString() : 'N/A'}
                </span>
              </div>
              {renderTimelineContent(entry)}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default IncidentTimeline
