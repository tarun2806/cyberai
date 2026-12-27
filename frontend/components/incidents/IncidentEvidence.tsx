'use client'

import React, { useState, useEffect } from 'react'
import { api } from '@/lib/api'
import { IncidentEvent, IncidentEventsResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'

interface IncidentEvidenceProps {
  incidentId: string
}

export const IncidentEvidence: React.FC<IncidentEvidenceProps> = ({ incidentId }) => {
  const [events, setEvents] = useState<IncidentEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedEventId, setSelectedEventId] = useState<number | null>(null)

  useEffect(() => {
    if (incidentId) {
      fetchEvents()
    }
  }, [incidentId])

  const fetchEvents = async () => {
    try {
      setLoading(true)
      const res = await api.getIncidentEvents(incidentId) as IncidentEventsResponse
      setEvents(res.events || [])
      if (res.events && res.events.length > 0) {
        setSelectedEventId(res.events[0].id)
      }
      setError(null)
    } catch (err: any) {
      console.error('Failed to fetch incident events:', err)
      setError(err.message || 'Failed to load incident events')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center text-slate-400 text-sm">
        Loading evidence logs...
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

  if (events.length === 0) {
    return (
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center text-slate-400 text-sm">
        No evidence events linked to this incident.
      </div>
    )
  }

  const selectedEvent = events.find(e => e.id === selectedEventId) || events[0]

  return (
    <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-6 border-b border-slate-700/50">
        <div>
          <h3 className="text-lg font-semibold text-white">Forensic Threat Evidence</h3>
          <p className="text-slate-400 text-xs mt-1">
            Raw threat event telemetry and multi-vector score decomposition.
          </p>
        </div>
        <span className="text-xs font-mono text-cyan-400 bg-cyan-950/40 border border-cyan-800/40 px-3 py-1 rounded-full">
          {events.length} Correlated Threat {events.length === 1 ? 'Event' : 'Events'}
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Event List Selector */}
        <div className="space-y-2 lg:col-span-1 max-h-[480px] overflow-y-auto pr-1">
          {events.map((event) => (
            <button
              key={event.id}
              onClick={() => setSelectedEventId(event.id)}
              className={`w-full text-left p-3 rounded-lg border transition-all duration-150 ${
                selectedEventId === event.id
                  ? 'bg-slate-900 border-cyan-500/70 shadow-sm shadow-cyan-950'
                  : 'bg-slate-900/50 border-slate-700/60 hover:border-slate-600'
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="text-xs font-mono font-semibold text-white">Event #{event.id}</span>
                <SeverityBadge severity={event.severity as any} />
              </div>
              <div className="text-xs font-medium text-slate-300 truncate mb-1">
                {event.threat_type}
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                <span>Score: {event.threat_score}</span>
                <span>{event.timestamp ? new Date(event.timestamp).toLocaleTimeString() : 'N/A'}</span>
              </div>
            </button>
          ))}
        </div>

        {/* Selected Event Details */}
        <div className="lg:col-span-2 bg-slate-900/80 border border-slate-700/70 rounded-lg p-5">
          {selectedEvent && (
            <div className="space-y-5">
              {/* Event Header */}
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
                <div>
                  <h4 className="text-base font-bold text-white flex items-center gap-2">
                    <span>{selectedEvent.threat_type}</span>
                    <span className="text-xs font-mono text-slate-400 font-normal">#{selectedEvent.id}</span>
                  </h4>
                  <div className="text-xs text-slate-400 font-mono mt-1">
                    {selectedEvent.timestamp ? new Date(selectedEvent.timestamp).toLocaleString() : 'N/A'}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <SeverityBadge severity={selectedEvent.severity as any} />
                  <div className="bg-slate-800 px-3 py-1 rounded text-xs font-mono font-semibold text-amber-400 border border-slate-700">
                    Threat Score: {selectedEvent.threat_score}
                  </div>
                </div>
              </div>

              {/* Host & Target Info */}
              <div className="grid grid-cols-2 gap-4 bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                <div>
                  <div className="text-xs text-slate-400 font-medium mb-1">Source IP / Host</div>
                  <div className="text-xs font-mono text-cyan-300 font-semibold">{selectedEvent.source_ip || 'N/A'}</div>
                </div>
                <div>
                  <div className="text-xs text-slate-400 font-medium mb-1">Destination IP / Target</div>
                  <div className="text-xs font-mono text-slate-200">{selectedEvent.destination_ip || 'N/A'}</div>
                </div>
              </div>

              {/* Individual Vector Score Decomposition */}
              {selectedEvent.individual_scores && Object.keys(selectedEvent.individual_scores).length > 0 && (
                <div>
                  <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                    Multi-Vector Score Breakdown
                  </h5>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {Object.entries(selectedEvent.individual_scores).map(([vector, val]) => (
                      <div key={vector} className="bg-slate-800/60 p-2.5 rounded border border-slate-700/50">
                        <div className="text-[11px] text-slate-400 truncate uppercase font-medium">{vector.replace(/_score$/, '')}</div>
                        <div className="text-sm font-mono font-bold text-amber-400 mt-0.5">
                          {typeof val === 'number' ? val.toFixed(2) : String(val)}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Event Rationale / Explanation */}
              {selectedEvent.explanation && (
                <div>
                  <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                    Detector Explanation
                  </h5>
                  <div className="bg-slate-800/60 p-3 rounded border border-slate-700/50 text-slate-300 text-xs leading-relaxed font-mono">
                    {selectedEvent.explanation}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default IncidentEvidence
