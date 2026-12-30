'use client'

import React, { useState, useEffect, useCallback } from 'react'
import { PlaybookSummary, SOARAction } from '@/lib/types/api'
import { PlaybookActionCard } from './PlaybookActionCard'
import { ActionHistory } from './ActionHistory'
import { ConfirmContainmentDialog } from './ConfirmContainmentDialog'
import api from '@/lib/api'
import { Loader2, X, ShieldCheck } from 'lucide-react'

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
      <div className="panel p-6 text-center text-ink-500 text-[12px]">
        <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2 text-accent" />
        Loading SOAR containment playbooks…
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between border-b border-line-subtle pb-3 gap-3 flex-wrap">
        <div>
          <h2 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2.5">
            <ShieldCheck className="w-4.5 h-4.5 w-5 h-5 text-accent" />
            Response &amp; containment
            <span className="text-[9px] font-mono font-bold text-accent bg-accent/[0.08] border border-accent/25 px-2 py-0.5 rounded uppercase tracking-wider">
              SOAR active
            </span>
          </h2>
          <p className="text-[11px] text-ink-500 mt-1">
            Analyst-authorized deterministic playbooks, explicit confirmation, and audit logs.
          </p>
        </div>

        {isViewer && (
          <div className="bg-amber-400/10 border border-amber-400/25 text-amber-300 text-[11px] px-2.5 py-1 rounded-md font-mono font-semibold">
            VIEWER MODE · READ-ONLY
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="bg-red-400/10 border border-red-400/25 text-red-300 text-[12px] px-3.5 py-2.5 rounded-lg flex items-center justify-between gap-3">
          <span>{errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-ink-500 hover:text-white transition-colors shrink-0" aria-label="Dismiss error">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {successMsg && (
        <div className="bg-emerald-400/10 border border-emerald-400/25 text-emerald-300 text-[12px] px-3.5 py-2.5 rounded-lg flex items-center justify-between gap-3">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-ink-500 hover:text-white transition-colors shrink-0" aria-label="Dismiss success">
            <X className="w-3.5 h-3.5" />
          </button>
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
