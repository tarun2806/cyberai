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
  
  // Note creation
  const [newNote, setNewNote] = useState('')
  const [addingNote, setAddingNote] = useState(false)
  
  // Status update
  const [updatingStatus, setUpdatingStatus] = useState(false)
  
  // Assignment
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
      // Refresh detail if event is for this incident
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
      <div className="p-6 max-w-7xl mx-auto text-center py-20">
        <div className="inline-block animate-spin rounded-full h-10 w-10 border-b-2 border-cyan-400 mb-4" />
        <h2 className="text-xl font-bold text-white">Loading Analyst Intelligence</h2>
        <p className="text-slate-400 text-sm mt-1">Retrieving evidence chains and correlation graph...</p>
      </div>
    )
  }

  if (fetchError || !incident) {
    return (
      <div className="p-6 max-w-7xl mx-auto space-y-4">
        <Link href="/dashboard/incidents" className="text-slate-400 hover:text-white text-sm flex items-center gap-1">
          ← Back to Incidents
        </Link>
        <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-6 text-red-400">
          <h3 className="font-bold text-lg">Error Loading Incident</h3>
          <p className="text-sm mt-1">{fetchError || 'Incident requested does not exist or access was denied.'}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-8">
      {/* Top Breadcrumb & Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <button
            onClick={() => router.push('/dashboard/incidents')}
            className="text-slate-400 hover:text-cyan-400 text-sm font-medium inline-flex items-center gap-1.5 transition-colors mb-2"
          >
            ← Return to Incident List
          </button>
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-extrabold text-white font-mono">{incident.incident_id}</h1>
            <SeverityBadge severity={incident.severity as any} />
          </div>
        </div>

        {/* Quick Analyst Status Dropdown */}
        <div className="bg-slate-800/80 border border-slate-700/70 rounded-xl p-3 flex items-center gap-3 shadow-md">
          <span className="text-xs uppercase font-semibold tracking-wider text-slate-400">Lifecycle Status:</span>
          <select
            value={incident.status}
            onChange={(e) => handleStatusChange(e.target.value)}
            disabled={updatingStatus}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white font-semibold focus:outline-none focus:border-cyan-500 disabled:opacity-50"
          >
            <option value="OPEN">Open</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="CONTAINED">Contained</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          {updatingStatus && <span className="text-xs text-cyan-400 animate-pulse font-mono">Updating...</span>}
        </div>
      </div>

      {/* Overview Cards Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Primary Vector</div>
          <div className="text-white font-semibold text-sm mt-1 truncate">{incident.primary_threat_type}</div>
        </div>

        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Aggregate Score</div>
          <div className="text-amber-400 font-mono font-bold text-base mt-1">
            {(incident.aggregate_score * 100).toFixed(0)}%
          </div>
        </div>

        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Threat Events</div>
          <div className="text-white font-mono font-bold text-base mt-1">{incident.event_count}</div>
        </div>

        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Target IP / User</div>
          <div className="text-cyan-300 font-mono text-xs mt-1 truncate">
            {incident.source_ip || incident.user_id || 'N/A'}
          </div>
        </div>

        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">First Seen</div>
          <div className="text-slate-300 text-xs mt-1 truncate font-mono">
            {incident.first_seen ? new Date(incident.first_seen).toLocaleString() : 'N/A'}
          </div>
        </div>

        <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Assigned Analyst</div>
          <div className="text-purple-300 text-xs font-medium mt-1 truncate">
            {incident.assigned_to || 'Unassigned'}
          </div>
        </div>
      </div>

      {/* Assignment Control Box */}
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">SOC Analyst Assignment</div>
          <p className="text-slate-400 text-xs mt-0.5">Assign responsible SOC engineer for incident containment</p>
        </div>
        <div className="flex items-center gap-2 flex-1 max-w-md">
          <input
            type="text"
            value={assignedToInput}
            onChange={(e) => setAssignedToInput(e.target.value)}
            placeholder="Enter analyst email (e.g. analyst@cyberai.internal)"
            className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500"
          />
          <button
            onClick={handleAssignmentChange}
            disabled={updatingAssignment}
            className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-semibold whitespace-nowrap disabled:opacity-50 transition-colors"
          >
            {updatingAssignment ? 'Saving...' : 'Update Analyst'}
          </button>
        </div>
      </div>

      {/* SECTION 1: XAI Decision Explanation */}
      <section>
        <DecisionExplanation incident={incident} />
      </section>

      {/* SECTION 1.5: MITRE ATT&CK Intelligence Mapping */}
      <section>
        <MitreTechniquePanel attackTechniques={incident.attack_techniques} />
      </section>

      {/* SECTION 2: ATT&CK Kill-Chain Visualization */}
      <section>
        <AttackChainTimeline attackChain={incident.attack_chain} />
      </section>

      {/* SECTION 3: Forensic Threat Evidence */}
      <section>
        <IncidentEvidence incidentId={incidentId} />
      </section>

      {/* SECTION 4: Correlated Related Incidents */}
      <section>
        <RelatedIncidents incidentId={incidentId} />
      </section>

      {/* SECTION 5: Chronological Incident Timeline */}
      <section>
        <IncidentTimeline incidentId={incidentId} />
      </section>

      {/* SECTION 5.5: Response & Containment (SOAR Phase 5.3) */}
      <ContainmentPanel incidentId={incidentId} userRole={profile?.role || 'analyst'} />

      {/* SECTION 6: Analyst Notes (Safe Text Rendering) */}
      <section className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 space-y-6">
        <div className="flex items-center justify-between pb-4 border-b border-slate-700/50">
          <div>
            <h3 className="text-lg font-semibold text-white">Analyst Notes & Audit Log</h3>
            <p className="text-slate-400 text-xs mt-1">Append-only investigation log for SOC audit compliance.</p>
          </div>
          <span className="text-xs font-mono text-slate-400 bg-slate-800 px-3 py-1 rounded-full border border-slate-700">
            {notes.length} Notes Recorded
          </span>
        </div>

        {/* Add Note Form */}
        <div className="bg-slate-900/80 border border-slate-700/60 rounded-lg p-4 space-y-3">
          <textarea
            value={newNote}
            onChange={(e) => setNewNote(e.target.value)}
            placeholder="Add investigation findings, containment steps, or forensic notes..."
            className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-sm text-slate-200 focus:outline-none focus:border-cyan-500 min-h-[90px]"
          />
          <div className="flex justify-end">
            <button
              onClick={handleAddNote}
              disabled={addingNote || !newNote.trim()}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-semibold disabled:opacity-40 transition-colors"
            >
              {addingNote ? 'Saving Note...' : 'Add Analyst Note'}
            </button>
          </div>
        </div>

        {/* Notes List (Plain Text Escaped) */}
        {notes.length === 0 ? (
          <div className="text-center py-6 text-slate-500 text-sm">
            No analyst notes recorded for this incident yet.
          </div>
        ) : (
          <div className="space-y-4">
            {notes.map((note) => (
              <div key={note.id} className="bg-slate-900/60 border border-slate-700/50 rounded-lg p-4">
                <div className="flex items-center justify-between gap-2 mb-2 pb-2 border-b border-slate-800">
                  <span className="text-xs font-bold text-emerald-400">{note.author}</span>
                  <span className="text-xs font-mono text-slate-400">
                    {note.created_at ? new Date(note.created_at).toLocaleString() : 'N/A'}
                  </span>
                </div>
                {/* Safe plain text rendering - React auto-escapes string content */}
                <p className="text-slate-200 text-sm whitespace-pre-wrap leading-relaxed">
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
