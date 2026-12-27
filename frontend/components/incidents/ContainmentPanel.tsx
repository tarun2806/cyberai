'use client'

import React, { useState, useEffect, useCallback } from 'react'
import { PlaybookSummary, SOARAction } from '@/lib/types/api'
import { PlaybookActionCard } from './PlaybookActionCard'
import { ActionHistory } from './ActionHistory'
import { ConfirmContainmentDialog } from './ConfirmContainmentDialog'
import api from '@/lib/api'

interface ContainmentPanelProps {
  incidentId: string
  userRole?: string
}

export const ContainmentPanel: React.FC<ContainmentPanelProps> = ({
  incidentId,
  userRole = 'analyst',
}) => {
  const [playbooks, setPlaybooks] = useState<PlaybookSummary[]>([])
  const [actions, setActions] = useState<SOARAction[]>([])
  const [isLoading, setIsLoading] = useState<boolean>(true)
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false)
  const [selectedPlaybook, setSelectedPlaybook] = useState<PlaybookSummary | null>(null)
  const [isConfirmOpen, setIsConfirmOpen] = useState<boolean>(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  const isViewer = userRole.toLowerCase() === 'viewer'

  const fetchData = useCallback(async () => {
    setIsLoading(true)
    try {
      const [pbData, actData] = await Promise.all([
        api.getIncidentPlaybooks(incidentId),
        api.getSOARActionHistory(incidentId),
      ])
      setPlaybooks(pbData || [])
      setActions(actData || [])
    } catch (err: unknown) {
      console.error('Failed to load SOAR data:', err)
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load playbooks')
    } finally {
      setIsLoading(false)
    }
  }, [incidentId])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleExecuteRequest = async (playbook: PlaybookSummary, dryRun: boolean) => {
    setErrorMsg(null)
    setSuccessMsg(null)

    if (isViewer) {
      setErrorMsg('Access denied. Viewers cannot execute SOAR containment playbooks.')
      return
    }

    if (playbook.requires_confirmation && !dryRun) {
      setSelectedPlaybook(playbook)
      setIsConfirmOpen(true)
      return
    }

    // Direct execution for dry-run or low-impact playbook
    try {
      setIsSubmitting(true)
      const res = await api.createSOARAction(incidentId, {
        playbook_id: playbook.id,
        dry_run: dryRun,
      })
      setSuccessMsg(`Action ${res.action_id} created in state ${res.status}.`)
      fetchData()
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to execute SOAR action')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleConfirmAction = async () => {
    if (!selectedPlaybook) return

    try {
      setIsSubmitting(true)
      // Step 1: Create request to generate confirmation requirement / token
      const reqRes = await api.createSOARAction(incidentId, {
        playbook_id: selectedPlaybook.id,
        dry_run: false,
      })

      if (reqRes.status === 'REQUESTED' && reqRes.confirmation_token) {
        // Step 2: Confirm immediately with generated token
        const confirmRes = await api.confirmSOARAction(
          incidentId,
          reqRes.action_id,
          reqRes.confirmation_token
        )
        setSuccessMsg(`Containment action ${confirmRes.action_id} confirmed and executed (${confirmRes.status}).`)
      } else {
        setSuccessMsg(`Containment action ${reqRes.action_id} executed (${reqRes.status}).`)
      }

      setIsConfirmOpen(false)
      setSelectedPlaybook(null)
      fetchData()
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to confirm containment action')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleCancelAction = async (actionId: string) => {
    try {
      setIsSubmitting(true)
      await api.cancelSOARAction(incidentId, actionId)
      setSuccessMsg(`Action ${actionId} cancelled.`)
      fetchData()
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to cancel action')
    } finally {
      setIsSubmitting(false)
    }
  }

  if (isLoading) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-6 text-center text-slate-400 text-xs">
        Loading SOAR containment playbooks...
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div>
          <h2 className="text-lg font-bold text-slate-100 flex items-center space-x-2">
            <span>Response & Containment (SOAR)</span>
            <span className="text-xs font-mono font-normal text-cyan-400 bg-cyan-950/60 border border-cyan-800/60 px-2 py-0.5 rounded">
              Phase 5.3 Active
            </span>
          </h2>
          <p className="text-xs text-slate-400">
            Analyst-authorized deterministic playbooks, explicit confirmation, and audit logs.
          </p>
        </div>

        {isViewer && (
          <div className="bg-amber-500/10 border border-amber-500/20 text-amber-400 text-xs px-3 py-1 rounded font-medium">
            Viewer Mode (Read-Only)
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 text-xs p-3 rounded-lg flex items-center justify-between">
          <span>{errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-slate-400 hover:text-white font-bold ml-2">✕</button>
        </div>
      )}

      {successMsg && (
        <div className="bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs p-3 rounded-lg flex items-center justify-between">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-slate-400 hover:text-white font-bold ml-2">✕</button>
        </div>
      )}

      {/* Playbook Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {playbooks.map((pb) => (
          <PlaybookActionCard
            key={pb.id}
            playbook={pb}
            onExecute={handleExecuteRequest}
            disabled={isViewer || isSubmitting}
          />
        ))}
      </div>

      {/* Action Audit Trail */}
      <ActionHistory
        actions={actions}
        onCancelAction={handleCancelAction}
        isSubmitting={isSubmitting}
      />

      {/* Confirmation Dialog */}
      <ConfirmContainmentDialog
        isOpen={isConfirmOpen}
        playbook={selectedPlaybook}
        onConfirm={handleConfirmAction}
        onCancel={() => {
          setIsConfirmOpen(false)
          setSelectedPlaybook(null)
        }}
        isSubmitting={isSubmitting}
      />
    </div>
  )
}
