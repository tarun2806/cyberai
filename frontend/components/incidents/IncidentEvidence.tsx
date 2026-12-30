'use client'

import React, { useState, useEffect } from 'react'
import { api } from '@/lib/api'
import { IncidentEvent, IncidentEventsResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { useTenant } from '@/contexts/TenantContext'
import { Database, FileSearch, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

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
  COMPLETE: 'bg-emerald-400/10 text-emerald-300 border-emerald-400/30',
  PARTIAL_ANALYSIS: 'bg-amber-400/10 text-amber-300 border-amber-400/30',
  INSUFFICIENT_EVIDENCE: 'bg-white/[0.06] text-ink-300 border-line',
  INVALID_INPUT: 'bg-orange-400/10 text-orange-300 border-orange-400/30',
  DEGRADED: 'bg-red-400/10 text-red-300 border-red-400/30',
  FAIL_SUSPICIOUS: 'bg-red-400/10 text-red-300 border-red-400/30',
  INFERENCE_FAILED: 'bg-red-400/10 text-red-300 border-red-400/30',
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
      <div className="panel p-6 text-center text-ink-500 text-[13px]">
        <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2 text-accent" />
        Loading evidence logs…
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

  const selectedEvent = events.find((e) => e.id === selectedEventId) || events[0]

  return (
    <div className="space-y-5">
      {/* Phase 7.3 — Persisted Canonical Evidence Panel */}
      <div className="panel p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-4 border-b border-line-subtle">
          <div>
            <h3 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2.5">
              <Database className="w-4.5 h-4.5 w-5 h-5 text-accent" strokeWidth={1.8} />
              Canonical detection evidence
            </h3>
            <p className="text-ink-500 text-[12px] mt-1">
              Validated, tenant-scoped model evidence records with provenance.
            </p>
          </div>
          <span className="text-[10px] font-mono text-accent bg-accent/[0.08] border border-accent/25 px-3 py-1 rounded-full">
            {canonicalEvidence.length} canonical {canonicalEvidence.length === 1 ? 'record' : 'records'}
          </span>
        </div>

        {canonicalLoading && (
          <div className="text-[11px] text-ink-500 font-mono py-3 flex items-center gap-2">
            <Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading canonical evidence…
          </div>
        )}

        {!canonicalLoading && canonicalError && (
          <div className="bg-red-400/10 border border-red-400/25 text-red-300 p-3 rounded-lg text-[12px]">
            {canonicalError}
          </div>
        )}

        {!canonicalLoading && !canonicalError && canonicalEvidence.length === 0 && (
          <div className="text-[12px] text-ink-500 py-3">
            No persisted canonical evidence records linked to this incident.
          </div>
        )}

        {!canonicalLoading && !canonicalError && canonicalEvidence.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {canonicalEvidence.map((item) => {
              const badgeStyle =
                STATUS_BADGE_STYLES[item.analysis_status] ||
                'bg-white/[0.05] text-ink-200 border-line'
              return (
                <div
                  key={item.id}
                  className="bg-void/60 border border-line-subtle rounded-lg p-4 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-mono uppercase font-bold text-accent">
                      {item.source_module}
                    </span>
                    <span className={cn('text-[10px] font-mono px-2 py-0.5 rounded border', badgeStyle)}>
                      {item.analysis_status}
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-ink-500 truncate">
                    ID: {item.id}
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[12px] pt-1">
                    <div>
                      <span className="text-ink-600 block text-[10px] uppercase tracking-wider">Verdict</span>
                      <span className="text-ink-200 font-mono">{item.verdict || 'N/A'}</span>
                    </div>
                    <div>
                      <span className="text-ink-600 block text-[10px] uppercase tracking-wider">Confidence</span>
                      <span className="text-amber-300 font-mono">
                        {typeof item.confidence === 'number'
                          ? `${(item.confidence * 100).toFixed(1)}%`
                          : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-ink-600 block text-[10px] uppercase tracking-wider">Model</span>
                      <span className="text-ink-300 font-mono truncate block">
                        {item.model_name || item.model_version || 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-ink-600 block text-[10px] uppercase tracking-wider">Observed</span>
                      <span className="text-ink-300 font-mono">
                        {item.observed_at ? new Date(item.observed_at).toLocaleString() : 'N/A'}
                      </span>
                    </div>
                  </div>
                  {item.explanation && (
                    <div className="text-[11px] text-ink-400 border-t border-line-subtle pt-2">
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
        <div className="panel p-6 text-center text-ink-500 text-[13px]">
          No evidence events linked to this incident.
        </div>
      ) : (
        <div className="panel p-6">
          <div className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-6 border-b border-line-subtle">
            <div>
              <h3 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2.5">
                <FileSearch className="w-4.5 h-4.5 w-5 h-5 text-violet" strokeWidth={1.8} />
                Forensic threat evidence
              </h3>
              <p className="text-ink-500 text-[12px] mt-1">
                Raw threat event telemetry and multi-vector score decomposition.
              </p>
            </div>
            <span className="text-[10px] font-mono text-accent bg-accent/[0.08] border border-accent/25 px-3 py-1 rounded-full">
              {events.length} correlated {events.length === 1 ? 'event' : 'events'}
            </span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="space-y-2 lg:col-span-1 max-h-[480px] overflow-y-auto pr-1">
              {events.map((event) => (
                <button
                  key={event.id}
                  onClick={() => setSelectedEventId(event.id)}
                  className={cn(
                    'w-full text-left p-3 rounded-lg border transition-all duration-150',
                    selectedEventId === event.id
                      ? 'bg-void/80 border-accent/60 shadow-[0_0_12px_rgba(34,211,238,0.12)]'
                      : 'bg-void/40 border-line-subtle hover:border-line-strong'
                  )}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-[11px] font-mono font-semibold text-ink-100">Event #{event.id}</span>
                    <SeverityBadge severity={event.severity as any} />
                  </div>
                  <div className="text-[12px] font-medium text-ink-300 truncate mb-1">
                    {event.threat_type}
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-ink-500 font-mono">
                    <span>Score: {event.threat_score}</span>
                    <span>{event.timestamp ? new Date(event.timestamp).toLocaleTimeString() : 'N/A'}</span>
                  </div>
                </button>
              ))}
            </div>

            <div className="lg:col-span-2 bg-void/60 border border-line-subtle rounded-lg p-5">
              {selectedEvent && (
                <div className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-line-subtle">
                    <div>
                      <h4 className="text-[15px] font-bold text-ink-100 flex items-center gap-2">
                        <span>{selectedEvent.threat_type}</span>
                        <span className="text-[11px] font-mono text-ink-500 font-normal">#{selectedEvent.id}</span>
                      </h4>
                      <div className="text-[11px] text-ink-500 font-mono mt-1">
                        {selectedEvent.timestamp ? new Date(selectedEvent.timestamp).toLocaleString() : 'N/A'}
                      </div>
                    </div>
                    <div className="flex items-center gap-2.5">
                      <SeverityBadge severity={selectedEvent.severity as any} />
                      <div className="bg-void px-3 py-1 rounded-md text-[11px] font-mono font-semibold text-amber-300 border border-line">
                        Score {selectedEvent.threat_score}
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4 bg-white/[0.02] p-3 rounded-lg border border-line-subtle">
                    <div>
                      <div className="text-[10px] text-ink-600 font-medium mb-1 uppercase tracking-wider">Source IP / host</div>
                      <div className="text-[11px] font-mono text-accent font-semibold">{selectedEvent.source_ip || 'N/A'}</div>
                    </div>
                    <div>
                      <div className="text-[10px] text-ink-600 font-medium mb-1 uppercase tracking-wider">Destination IP / target</div>
                      <div className="text-[11px] font-mono text-ink-100">{selectedEvent.destination_ip || 'N/A'}</div>
                    </div>
                  </div>

                  {selectedEvent.individual_scores && Object.keys(selectedEvent.individual_scores).length > 0 && (
                    <div>
                      <h5 className="eyebrow mb-2">Multi-vector score breakdown</h5>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                        {Object.entries(selectedEvent.individual_scores).map(([vector, val]) => (
                          <div key={vector} className="bg-void/60 p-2.5 rounded-lg border border-line-subtle">
                            <div className="text-[10px] text-ink-600 truncate uppercase font-mono tracking-wider">
                              {vector.replace(/_score$/, '')}
                            </div>
                            <div className="text-[13px] font-mono font-bold text-amber-300 mt-0.5">
                              {typeof val === 'number' ? val.toFixed(2) : String(val)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {selectedEvent.explanation && (
                    <div>
                      <h5 className="eyebrow mb-2">Detector explanation</h5>
                      <div className="bg-void/60 p-3 rounded-lg border border-line-subtle text-ink-300 text-[11px] leading-relaxed font-mono">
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
