'use client'

import { useState, useEffect, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import { api } from '@/lib/api'
import { Incident, IncidentNote, IncidentNotesResponse } from '@/lib/types/api'
import { SeverityBadge } from '@/components/SeverityBadge'
import { MitreTechniquePanel } from '@/components/incidents/MitreTechniquePanel'
import { AttackChainTimeline } from '@/components/incidents/AttackChainTimeline'
import { RelatedIncidents } from '@/components/incidents/RelatedIncidents'
import { DecisionExplanation } from '@/components/incidents/DecisionExplanation'
import { IncidentTimeline } from '@/components/incidents/IncidentTimeline'
import { IncidentEvidence } from '@/components/incidents/IncidentEvidence'
import { ContainmentPanel } from '@/components/incidents/ContainmentPanel'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/contexts/ToastContext'
import { useSocket } from '@/contexts/SocketContext'
import { ArrowLeft, Loader2, UserPlus } from 'lucide-react'
import { cn } from '@/lib/utils'

const inputClass = "w-full bg-white/[0.03] border border-line rounded-lg px-3 py-2 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all"
const selectClass = "bg-white/[0.03] border border-line rounded-lg px-3 py-1.5 text-[13px] font-semibold text-ink-100 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 transition-all disabled:opacity-50"

export default function IncidentDetailPage() {
  const params = useParams()
  const router = useRouter()
  const { profile } = useAuth()
  const { success, error: showError } = useToast()
  const { onIncidentEvent, removeIncidentEventListener } = useSocket()

  const incidentId = params.incidentId as string

  const [incident, setIncident] = useState<Incident | null>(null)
  const [notes, setNotes] = useState<IncidentNote[]>([])
  const [loading, setLoading] = useState(true)
  const [fetchError, setFetchError] = useState<string | null>(null)

  const [newNote, setNewNote] = useState('')
  const [addingNote, setAddingNote] = useState(false)

  const [updatingStatus, setUpdatingStatus] = useState(false)

  const [assignedToInput, setAssignedToInput] = useState('')
  const [updatingAssignment, setUpdatingAssignment] = useState(false)

  const fetchIncidentData = useCallback(async () => {
    if (!incidentId) return
    try {
      setLoading(true)
      const [incidentData, notesData] = await Promise.all([
        api.getIncident(incidentId),
        api.getIncidentNotes(incidentId)
      ])

      const inc = incidentData as Incident
      setIncident(inc)
      setNotes((notesData as IncidentNotesResponse).notes || [])
      setAssignedToInput(inc.assigned_to || '')
      setFetchError(null)
    } catch (err: any) {
      console.error('Failed to fetch incident detail:', err)
      setFetchError(err.message || 'Failed to load incident details')
    } finally {
      setLoading(false)
    }
  }, [incidentId])

  useEffect(() => {
    fetchIncidentData()
  }, [fetchIncidentData])

  // Real-time WebSocket incident updates for targeted incident
  useEffect(() => {
    const handleIncidentEvent = (event: any) => {
      if (event.incident_id === incidentId || (event.data && event.data.incident_id === incidentId)) {
        fetchIncidentData()
      }
    }

    onIncidentEvent(handleIncidentEvent)
    return () => {
      removeIncidentEventListener(handleIncidentEvent)
    }
  }, [incidentId, onIncidentEvent, removeIncidentEventListener, fetchIncidentData])

  const handleStatusChange = async (newStatus: string) => {
    try {
      setUpdatingStatus(true)
      await api.updateIncidentStatus(incidentId, newStatus)
      success(`Incident status updated to ${newStatus}`)
      fetchIncidentData()
    } catch (err: any) {
      showError(err.message || 'Failed to update incident status')
    } finally {
      setUpdatingStatus(false)
    }
  }

  const handleAssignmentChange = async () => {
    try {
      setUpdatingAssignment(true)
      await api.assignIncident(incidentId, assignedToInput.trim() || null)
      success('Incident assignment updated')
      fetchIncidentData()
    } catch (err: any) {
      showError(err.message || 'Failed to update assignment')
    } finally {
      setUpdatingAssignment(false)
    }
  }

  const handleAddNote = async () => {
    if (!newNote.trim()) return

    try {
      setAddingNote(true)
      await api.addIncidentNote(incidentId, newNote.trim())
      success('Analyst note saved')
      setNewNote('')
      fetchIncidentData()
    } catch (err: any) {
      showError(err.message || 'Failed to add note')
    } finally {
      setAddingNote(false)
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center">
        <div className="w-12 h-12 rounded-xl border border-accent/25 bg-accent/[0.06] flex items-center justify-center mb-5">
          <Loader2 className="w-5 h-5 text-accent animate-spin" />
        </div>
        <h2 className="text-[15px] font-semibold text-ink-100">Loading incident intelligence</h2>
        <p className="text-[13px] text-ink-500 mt-1.5 font-mono">Retrieving evidence chains and correlation graph…</p>
      </div>
    )
  }

  if (fetchError || !incident) {
    return (
      <div className="space-y-4">
        <Link href="/dashboard/incidents" className="text-[13px] text-ink-400 hover:text-accent transition-colors inline-flex items-center gap-1.5">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to incidents
        </Link>
        <div className="rounded-xl border border-red-400/25 bg-red-400/[0.06] p-6">
          <h3 className="font-semibold text-red-200">Error loading incident</h3>
          <p className="text-[13px] text-red-300/80 mt-1.5">{fetchError || 'Incident requested does not exist or access was denied.'}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <button
            onClick={() => router.push('/dashboard/incidents')}
            className="text-[13px] text-ink-400 hover:text-accent transition-colors inline-flex items-center gap-1.5 mb-3"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Incident command
          </button>
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-[24px] font-bold text-white font-mono tracking-tight">{incident.incident_id}</h1>
            <SeverityBadge severity={incident.severity as any} />
          </div>
        </div>

        {/* Status control */}
        <div className="flex items-center gap-3 px-4 py-2.5 rounded-xl border border-line bg-white/[0.03]">
          <span className="eyebrow">Lifecycle</span>
          <select
            value={incident.status}
            onChange={(e) => handleStatusChange(e.target.value)}
            disabled={updatingStatus}
            className={selectClass}
          >
            <option value="OPEN">Open</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="CONTAINED">Contained</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          {updatingStatus && <Loader2 className="w-3.5 h-3.5 text-accent animate-spin" />}
        </div>
      </div>

      {/* KPI strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: 'Primary vector', value: incident.primary_threat_type, mono: false, accent: false },
          { label: 'Aggregate score', value: `${(incident.aggregate_score * 100).toFixed(0)}%`, mono: true, accent: true },
          { label: 'Threat events', value: String(incident.event_count), mono: true, accent: false },
          { label: 'Target IP / user', value: incident.source_ip || incident.user_id || 'N/A', mono: true, accent: false },
          { label: 'First seen', value: incident.first_seen ? new Date(incident.first_seen).toLocaleString() : 'N/A', mono: true, accent: false },
          { label: 'Assigned analyst', value: incident.assigned_to || 'Unassigned', mono: false, accent: false },
        ].map((item) => (
          <div key={item.label} className="panel px-4 py-3">
            <div className="eyebrow mb-1.5">{item.label}</div>
            <div className={cn(
              'text-[13px] font-semibold truncate',
              item.mono && 'font-mono',
              item.accent ? 'text-amber-300' : 'text-ink-100'
            )}>
              {item.value}
            </div>
          </div>
        ))}
      </div>

      {/* Assignment */}
      <div className="panel p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-violet/[0.08] border border-violet/20 flex items-center justify-center">
            <UserPlus className="w-4 h-4 text-violet" />
          </div>
          <div>
            <div className="text-[13px] font-semibold text-ink-100">Analyst assignment</div>
            <p className="text-[11px] text-ink-500 mt-0.5">Route this incident to a responsible SOC engineer</p>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-1 max-w-md">
          <input
            type="text"
            value={assignedToInput}
            onChange={(e) => setAssignedToInput(e.target.value)}
            placeholder="analyst@organization.com"
            className={inputClass}
          />
          <button
            onClick={handleAssignmentChange}
            disabled={updatingAssignment}
            className="px-4 py-2 bg-accent hover:bg-accent-strong text-void rounded-lg text-[12px] font-bold whitespace-nowrap disabled:opacity-50 transition-colors shadow-[0_0_16px_rgba(34,211,238,0.15)]"
          >
            {updatingAssignment ? 'Saving…' : 'Assign'}
          </button>
        </div>
      </div>

      {/* Investigation sections */}
      <section><DecisionExplanation incident={incident} /></section>
      <section><MitreTechniquePanel attackTechniques={incident.attack_techniques} /></section>
      <section><AttackChainTimeline attackChain={incident.attack_chain} /></section>
      <section><IncidentEvidence incidentId={incidentId} /></section>
      <section><RelatedIncidents incidentId={incidentId} /></section>
      <section><IncidentTimeline incidentId={incidentId} /></section>
      <ContainmentPanel incidentId={incidentId} userRole={profile?.role || 'analyst'} />

      {/* Analyst notes */}
      <section className="panel p-6 space-y-5">
        <div className="flex items-center justify-between pb-4 border-b border-line-subtle">
          <div>
            <h3 className="text-[15px] font-semibold text-white">Analyst notes & audit log</h3>
            <p className="text-[12px] text-ink-500 mt-1">Append-only investigation record for SOC compliance</p>
          </div>
          <span className="text-[10px] font-mono font-semibold text-ink-400 bg-white/[0.04] border border-line px-2.5 py-1 rounded-md uppercase tracking-wider">
            {notes.length} notes
          </span>
        </div>

        <div className="rounded-xl border border-line bg-void/50 p-4 space-y-3">
          <textarea
            value={newNote}
            onChange={(e) => setNewNote(e.target.value)}
            placeholder="Record findings, containment steps, or forensic observations…"
            className="w-full bg-transparent border border-line rounded-lg p-3 text-[13px] text-ink-100 placeholder:text-ink-700 focus:outline-none focus:border-accent/50 focus:ring-2 focus:ring-accent/15 min-h-[90px] transition-all"
          />
          <div className="flex justify-end">
            <button
              onClick={handleAddNote}
              disabled={addingNote || !newNote.trim()}
              className="px-4 py-2 bg-emerald-400/15 hover:bg-emerald-400/25 text-emerald-300 border border-emerald-400/25 rounded-lg text-[12px] font-bold disabled:opacity-40 transition-colors"
            >
              {addingNote ? 'Saving…' : 'Add note'}
            </button>
          </div>
        </div>

        {notes.length === 0 ? (
          <div className="text-center py-8 text-[13px] text-ink-600">
            No analyst notes recorded for this incident yet.
          </div>
        ) : (
          <div className="space-y-3">
            {notes.map((note) => (
              <div key={note.id} className="rounded-xl border border-line-subtle bg-white/[0.02] p-4">
                <div className="flex items-center justify-between gap-2 mb-2.5 pb-2.5 border-b border-line-subtle">
                  <span className="text-[12px] font-semibold text-emerald-300 font-mono">{note.author}</span>
                  <span className="text-[11px] font-mono text-ink-500">
                    {note.created_at ? new Date(note.created_at).toLocaleString() : 'N/A'}
                  </span>
                </div>
                {/* Safe plain text rendering - React auto-escapes string content */}
                <p className="text-[13px] text-ink-200 whitespace-pre-wrap leading-relaxed">
                  {note.content}
                </p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
