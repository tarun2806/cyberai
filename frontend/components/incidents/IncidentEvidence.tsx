'use client'

import React, { useState, useEffect } from 'react'
import { api } from '@/lib/api'
import { IncidentEvent, IncidentEventsResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { useTenant } from '@/contexts/TenantContext'

export interface CanonicalEvidenceItem {
  id: string
  schema_version: string
  tenant_id: string
  incident_id: string | null
  source_module: string
  source_type: string
  analysis_status: string
  verdict: string | null
  severity: string | null
  confidence: number | null
  risk_score: number | null
  model_name: string | null
  model_version: string | null
  feature_contract_version: string | null
  explanation: string | null
  observed_at: string | null
}

interface IncidentEvidenceProps {
  incidentId: string
}

const STATUS_BADGE_STYLES: Record<string, string> = {
  COMPLETE: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  PARTIAL_ANALYSIS: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  INSUFFICIENT_EVIDENCE: 'bg-slate-600/30 text-slate-300 border-slate-500/40',
  INVALID_INPUT: 'bg-orange-500/15 text-orange-300 border-orange-500/30',
  DEGRADED: 'bg-red-500/15 text-red-300 border-red-500/30',
  FAIL_SUSPICIOUS: 'bg-red-500/15 text-red-300 border-red-500/30',
  INFERENCE_FAILED: 'bg-red-500/15 text-red-300 border-red-500/30',
}

export const IncidentEvidence: React.FC<IncidentEvidenceProps> = ({ incidentId }) => {
  const { activeTenant } = useTenant()
  const activeTenantId = activeTenant?.tenant_id || null
  const [events, setEvents] = useState<IncidentEvent[]>([])
  const [canonicalEvidence, setCanonicalEvidence] = useState<CanonicalEvidenceItem[]>([])
  const [canonicalError, setCanonicalError] = useState<string | null>(null)
  const [canonicalLoading, setCanonicalLoading] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedEventId, setSelectedEventId] = useState<number | null>(null)

  useEffect(() => {
    if (!incidentId) return
    let active = true

    const fetchEvents = async () => {
      try {
        setLoading(true)
        const res = (await api.getIncidentEvents(incidentId)) as IncidentEventsResponse
        if (!active) return
        setEvents(res.events || [])
        if (res.events && res.events.length > 0) {
          setSelectedEventId(res.events[0].id)
        }
        setError(null)
      } catch (err: any) {
        if (!active) return
        console.error('Failed to fetch incident events:', err)
        setError(err.message || 'Failed to load incident events')
      } finally {
        if (active) setLoading(false)
      }
    }

    fetchEvents()
    return () => {
      active = false
    }
  }, [incidentId])

  useEffect(() => {
    if (!incidentId || !activeTenantId) {
      setCanonicalEvidence([])
      return
    }
    let active = true
    const fetchCanonical = async () => {
      try {
        setCanonicalLoading(true)
        setCanonicalError(null)
        const res = (await api.getIncidentCanonicalEvidence(activeTenantId, incidentId)) as {
          evidence?: CanonicalEvidenceItem[]
        }
        if (!active) return
        setCanonicalEvidence(Array.isArray(res?.evidence) ? res.evidence : [])
      } catch (err: any) {
        if (!active) return
        setCanonicalError(err?.message || 'Unable to load canonical evidence.')
      } finally {
        if (active) setCanonicalLoading(false)
      }
    }
    fetchCanonical()
    return () => {
      active = false
    }
  }, [incidentId, activeTenantId])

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

  const selectedEvent = events.find((e) => e.id === selectedEventId) || events[0]

  return (
    <div className="space-y-6">
      {/* Phase 7.3 — Persisted Canonical Evidence Panel */}
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-4 border-b border-slate-700/50">
          <div>
            <h3 className="text-lg font-semibold text-white">Canonical Detection Evidence</h3>
            <p className="text-slate-400 text-xs mt-1">
              Validated, tenant-scoped model evidence records with provenance.
            </p>
          </div>
          <span className="text-xs font-mono text-cyan-400 bg-cyan-950/40 border border-cyan-800/40 px-3 py-1 rounded-full">
            {canonicalEvidence.length} Canonical {canonicalEvidence.length === 1 ? 'Record' : 'Records'}
          </span>
        </div>

        {canonicalLoading && (
          <div className="text-xs text-slate-400 font-mono py-3">Loading canonical evidence...</div>
        )}

        {!canonicalLoading && canonicalError && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-300 p-3 rounded-lg text-xs">
            {canonicalError}
          </div>
        )}

        {!canonicalLoading && !canonicalError && canonicalEvidence.length === 0 && (
          <div className="text-xs text-slate-400 py-3">
            No persisted canonical evidence records linked to this incident.
          </div>
        )}

        {!canonicalLoading && !canonicalError && canonicalEvidence.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {canonicalEvidence.map((item) => {
              const badgeStyle =
                STATUS_BADGE_STYLES[item.analysis_status] ||
                'bg-slate-700/40 text-slate-200 border-slate-600'
              return (
                <div
                  key={item.id}
                  className="bg-slate-900/70 border border-slate-700/70 rounded-lg p-4 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono uppercase font-bold text-cyan-300">
                      {item.source_module}
                    </span>
                    <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${badgeStyle}`}>
                      {item.analysis_status}
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400 truncate">
                    ID: {item.id}
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Verdict</span>
                      <span className="text-slate-200 font-mono">{item.verdict || 'N/A'}</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Confidence</span>
                      <span className="text-amber-300 font-mono">
                        {typeof item.confidence === 'number'
                          ? `${(item.confidence * 100).toFixed(1)}%`
                          : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Model</span>
                      <span className="text-slate-300 font-mono truncate block">
                        {item.model_name || item.model_version || 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Observed</span>
                      <span className="text-slate-300 font-mono">
                        {item.observed_at ? new Date(item.observed_at).toLocaleString() : 'N/A'}
                      </span>
                    </div>
                  </div>
                  {item.explanation && (
                    <div className="text-[11px] text-slate-400 border-t border-slate-800 pt-2">
                      {item.explanation}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Existing Forensic Threat Events Panel */}
      {events.length === 0 ? (
        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center text-slate-400 text-sm">
          No evidence events linked to this incident.
        </div>
      ) : (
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

            <div className="lg:col-span-2 bg-slate-900/80 border border-slate-700/70 rounded-lg p-5">
              {selectedEvent && (
                <div className="space-y-5">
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

                  {selectedEvent.individual_scores && Object.keys(selectedEvent.individual_scores).length > 0 && (
                    <div>
                      <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                        Multi-Vector Score Breakdown
                      </h5>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                        {Object.entries(selectedEvent.individual_scores).map(([vector, val]) => (
                          <div key={vector} className="bg-slate-800/60 p-2.5 rounded border border-slate-700/50">
                            <div className="text-[11px] text-slate-400 truncate uppercase font-medium">
                              {vector.replace(/_score$/, '')}
                            </div>
                            <div className="text-sm font-mono font-bold text-amber-400 mt-0.5">
                              {typeof val === 'number' ? val.toFixed(2) : String(val)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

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
      )}
    </div>
  )
}

export default IncidentEvidence
