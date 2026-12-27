'use client'

import React, { useState, useEffect } from 'react'
import { api } from '@/lib/api'
import { IncidentTimelineEntry, IncidentTimelineResponse } from '@/lib/types/api'

interface IncidentTimelineProps {
  incidentId: string
}

export const IncidentTimeline: React.FC<IncidentTimelineProps> = ({ incidentId }) => {
  const [timeline, setTimeline] = useState<IncidentTimelineEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (incidentId) {
      fetchTimeline()
    }
  }, [incidentId])

  const fetchTimeline = async () => {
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
  }

  const getTypeBadge = (type: string) => {
    switch (type) {
      case 'incident_created':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/20">Incident Created</span>
      case 'threat_event':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-orange-500/10 text-orange-400 border border-orange-500/20">Threat Alert</span>
      case 'status_changed':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">Status Update</span>
      case 'assignment_changed':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-purple-500/10 text-purple-400 border border-purple-500/20">Assignment</span>
      case 'analyst_note':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Analyst Note</span>
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-500/10 text-slate-400 border border-slate-500/20">{type}</span>
    }
  }

  const renderTimelineContent = (entry: IncidentTimelineEntry) => {
    const data = entry.data || {}
    switch (entry.type) {
      case 'incident_created':
        return (
          <div className="text-sm text-slate-200">
            Created incident <span className="font-mono font-medium text-cyan-400">{data.incident_id}</span> with severity{' '}
            <span className="font-semibold text-amber-400">{data.severity}</span> ({data.primary_threat_type})
          </div>
        )
      case 'threat_event':
        return (
          <div className="text-sm text-slate-200">
            Detected <span className="font-semibold text-orange-300">{data.threat_type || 'Threat Event'}</span> (Score:{' '}
            <span className="font-mono text-amber-400">{data.threat_score}</span>)
            {data.source_ip && <span className="text-slate-400 text-xs ml-2 font-mono">From {data.source_ip}</span>}
            {data.explanation && <p className="text-slate-400 text-xs mt-1 leading-relaxed">{data.explanation}</p>}
          </div>
        )
      case 'status_changed':
        return (
          <div className="text-sm text-slate-200">
            Status updated from <span className="font-mono text-slate-400">{data.old_status}</span> to{' '}
            <span className="font-mono font-semibold text-cyan-400">{data.new_status}</span> by{' '}
            <span className="text-slate-300">{data.updated_by || 'Analyst'}</span>
          </div>
        )
      case 'assignment_changed':
        return (
          <div className="text-sm text-slate-200">
            Incident assigned to <span className="font-semibold text-purple-300">{data.assigned_to || 'Unassigned'}</span> by{' '}
            <span className="text-slate-300">{data.updated_by || 'System'}</span>
          </div>
        )
      case 'analyst_note':
        return (
          <div className="text-sm text-slate-200">
            <span className="font-medium text-emerald-400">{data.author}:</span> "{data.content}"
          </div>
        )
      default:
        return (
          <div className="text-sm text-slate-300">
            {Object.keys(data).length > 0 ? (
              <span className="font-mono text-xs">{JSON.stringify(data)}</span>
            ) : (
              'Activity recorded'
            )}
          </div>
        )
    }
  }

  if (loading) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center text-slate-400 text-sm">
        Loading timeline events...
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

  if (timeline.length === 0) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center text-slate-400 text-sm">
        No timeline events recorded.
      </div>
    )
  }

  return (
    <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
      <div className="flex items-center justify-between pb-4 mb-6 border-b border-slate-700/50">
        <h3 className="text-lg font-semibold text-white">Chronological Timeline</h3>
        <span className="text-xs text-slate-400 font-mono">{timeline.length} timeline entries</span>
      </div>

      <div className="relative pl-6 space-y-6 before:absolute before:left-[15px] before:top-2.5 before:bottom-2.5 before:w-0.5 before:bg-slate-700/80">
        {timeline.map((entry, idx) => (
          <div key={idx} className="relative flex items-start group">
            {/* Timeline Dot */}
            <div className="absolute -left-[30px] top-1.5 w-4 h-4 rounded-full bg-slate-900 border-2 border-cyan-400" />

            {/* Entry Content */}
            <div className="flex-1 bg-slate-900/60 border border-slate-700/60 rounded-lg p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                {getTypeBadge(entry.type)}
                <span className="text-xs font-mono text-slate-400">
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
