'use client'

import React, { useState } from 'react'
import { SOARAction } from '@/lib/types/api'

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
      return 'bg-cyan-500/20 text-cyan-400 border-cyan-500/40'
    }
    switch (status) {
      case 'SUCCEEDED':
      case 'SIMULATED':
        return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40'
      case 'NOT_CONNECTED':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40'
      case 'RUNNING':
      case 'CONFIRMED':
        return 'bg-blue-500/20 text-blue-400 border-blue-500/40'
      case 'REQUESTED':
        return 'bg-purple-500/20 text-purple-400 border-purple-500/40'
      case 'FAILED':
        return 'bg-red-500/20 text-red-400 border-red-500/40'
      case 'CANCELLED':
        return 'bg-slate-500/20 text-slate-400 border-slate-500/40'
      default:
        return 'bg-slate-800 text-slate-300 border-slate-700'
    }
  }

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-slate-100 text-base flex items-center space-x-2">
          <span>Containment Action Audit Trail</span>
          <span className="bg-slate-800 text-slate-300 text-xs px-2 py-0.5 rounded-full font-mono">
            {actions.length}
          </span>
        </h3>

        <div className="flex items-center space-x-2 text-xs">
          <span className="text-slate-400">Filter:</span>
          <select
            value={playbookFilter}
            onChange={(e) => setPlaybookFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-slate-300 focus:ring-cyan-500/40 focus:border-cyan-500"
          >
            <option value="ALL">All Playbooks</option>
            {playbooks.map((pb) => (
              <option key={pb} value={pb}>{pb}</option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-slate-300 focus:ring-cyan-500/40 focus:border-cyan-500"
          >
            <option value="ALL">All Statuses</option>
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
        <div className="text-center py-8 text-slate-500 text-xs border border-dashed border-slate-800 rounded-lg">
          No containment actions recorded.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-mono border-b border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Action ID</th>
                <th className="py-2.5 px-3">Playbook</th>
                <th className="py-2.5 px-3">Target</th>
                <th className="py-2.5 px-3">Analyst</th>
                <th className="py-2.5 px-3">Requested At</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono">
              {filteredActions.map((act) => (
                <tr key={act.action_id} className="hover:bg-slate-800/40 transition">
                  <td className="py-2.5 px-3 font-semibold text-cyan-400">{act.action_id}</td>
                  <td className="py-2.5 px-3 font-sans text-slate-200 font-medium">{act.playbook_id}</td>
                  <td className="py-2.5 px-3 text-amber-400">{act.target_reference || '-'}</td>
                  <td className="py-2.5 px-3 text-slate-400 font-sans">{act.requested_by}</td>
                  <td className="py-2.5 px-3 text-slate-400">
                    {new Date(act.requested_at).toLocaleTimeString()}
                  </td>
                  <td className="py-2.5 px-3">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded border text-[10px] font-semibold ${getStatusBadge(act.status, act.dry_run)}`}>
                      {act.dry_run ? 'DRY_RUN' : act.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    {act.status === 'REQUESTED' && (
                      <button
                        type="button"
                        onClick={() => onCancelAction(act.action_id)}
                        disabled={isSubmitting}
                        className="text-red-400 hover:text-red-300 font-sans hover:underline text-[11px] disabled:opacity-50"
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
