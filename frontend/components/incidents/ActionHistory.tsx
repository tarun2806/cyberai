'use client'

import React, { useState } from 'react'
import { SOARAction } from '@/lib/types/api'
import { cn } from '@/lib/utils'

interface ActionHistoryProps {
  actions: SOARAction[]
  onCancelAction: (actionId: string) => void
  isSubmitting?: boolean
}

export const ActionHistory: React.FC<ActionHistoryProps> = ({
  actions,
  onCancelAction,
  isSubmitting = false,
}) => {
  const [statusFilter, setStatusFilter] = useState<string>('ALL')
  const [playbookFilter, setPlaybookFilter] = useState<string>('ALL')

  const playbooks = Array.from(new Set(actions.map((a) => a.playbook_id))).sort()

  const filteredActions = actions.filter((act) => {
    if (statusFilter !== 'ALL' && act.status !== statusFilter) return false
    if (playbookFilter !== 'ALL' && act.playbook_id !== playbookFilter) return false
    return true
  })

  const getStatusBadge = (status: string, dryRun: boolean) => {
    if (dryRun || status === 'DRY_RUN') {
      return 'bg-accent/10 text-accent border-accent/30'
    }
    switch (status) {
      case 'SUCCEEDED':
      case 'SIMULATED':
        return 'bg-emerald-400/10 text-emerald-300 border-emerald-400/30'
      case 'NOT_CONNECTED':
        return 'bg-amber-400/10 text-amber-300 border-amber-400/30'
      case 'RUNNING':
      case 'CONFIRMED':
        return 'bg-blue-400/10 text-blue-300 border-blue-400/30'
      case 'REQUESTED':
        return 'bg-violet/10 text-violet border-violet/30'
      case 'FAILED':
        return 'bg-red-400/10 text-red-300 border-red-400/30'
      case 'CANCELLED':
        return 'bg-white/[0.05] text-ink-500 border-line'
      default:
        return 'bg-white/[0.04] text-ink-300 border-line'
    }
  }

  const selectClass = "bg-void/70 border border-line rounded-lg px-2.5 py-1.5 text-[11px] font-mono text-ink-300 focus:outline-none focus:border-accent/50 cursor-pointer"

  return (
    <div className="panel p-5 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h3 className="text-[14px] font-semibold text-ink-100 flex items-center gap-2.5">
          <span>Containment action audit trail</span>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-white/[0.05] border border-line text-ink-400">
            {actions.length}
          </span>
        </h3>

        <div className="flex items-center gap-2 text-[11px]">
          <span className="eyebrow">Filter</span>
          <select
            value={playbookFilter}
            onChange={(e) => setPlaybookFilter(e.target.value)}
            className={selectClass}
          >
            <option value="ALL">All playbooks</option>
            {playbooks.map((pb) => (
              <option key={pb} value={pb}>{pb}</option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className={selectClass}
          >
            <option value="ALL">All statuses</option>
            <option value="SUCCEEDED">SUCCEEDED</option>
            <option value="NOT_CONNECTED">NOT_CONNECTED</option>
            <option value="DRY_RUN">DRY_RUN</option>
            <option value="REQUESTED">REQUESTED</option>
            <option value="FAILED">FAILED</option>
            <option value="CANCELLED">CANCELLED</option>
          </select>
        </div>
      </div>

      {filteredActions.length === 0 ? (
        <div className="text-center py-8 text-ink-600 text-[12px] border border-dashed border-line rounded-lg">
          No containment actions recorded.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[11px] text-ink-300">
            <thead className="text-ink-500 uppercase font-mono border-b border-line-subtle">
              <tr>
                <th className="py-2.5 px-3 font-medium">Action ID</th>
                <th className="py-2.5 px-3 font-medium">Playbook</th>
                <th className="py-2.5 px-3 font-medium">Target</th>
                <th className="py-2.5 px-3 font-medium">Analyst</th>
                <th className="py-2.5 px-3 font-medium">Requested</th>
                <th className="py-2.5 px-3 font-medium">Status</th>
                <th className="py-2.5 px-3 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line-subtle font-mono">
              {filteredActions.map((act) => (
                <tr key={act.action_id} className="hover:bg-white/[0.02] transition-colors">
                  <td className="py-2.5 px-3 font-semibold text-accent">{act.action_id}</td>
                  <td className="py-2.5 px-3 font-sans text-ink-100 font-medium">{act.playbook_id}</td>
                  <td className="py-2.5 px-3 text-amber-300">{act.target_reference || '-'}</td>
                  <td className="py-2.5 px-3 text-ink-500 font-sans">{act.requested_by}</td>
                  <td className="py-2.5 px-3 text-ink-500">
                    {new Date(act.requested_at).toLocaleTimeString()}
                  </td>
                  <td className="py-2.5 px-3">
                    <span className={cn('inline-flex items-center px-2 py-0.5 rounded-md border text-[10px] font-semibold uppercase tracking-wide', getStatusBadge(act.status, act.dry_run))}>
                      {act.dry_run ? 'DRY_RUN' : act.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    {act.status === 'REQUESTED' && (
                      <button
                        type="button"
                        onClick={() => onCancelAction(act.action_id)}
                        disabled={isSubmitting}
                        className="text-red-300 hover:text-red-200 font-sans hover:underline text-[11px] disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
