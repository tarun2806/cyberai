'use client'

import React, { useState } from 'react'
import { PlaybookSummary } from '@/lib/types/api'

interface PlaybookActionCardProps {
  playbook: PlaybookSummary
  onExecute: (playbook: PlaybookSummary, dryRun: boolean) => void
  disabled?: boolean
}

export const PlaybookActionCard: React.FC<PlaybookActionCardProps> = ({
  playbook,
  onExecute,
  disabled = false,
}) => {
  const [dryRun, setDryRun] = useState<boolean>(false)

  const getRiskBadge = (risk: string) => {
    switch (risk) {
      case 'CRITICAL':
        return 'bg-red-500/20 text-red-400 border-red-500/40'
      case 'HIGH':
        return 'bg-orange-500/20 text-orange-400 border-orange-500/40'
      case 'MEDIUM':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40'
      default:
        return 'bg-blue-500/20 text-blue-400 border-blue-500/40'
    }
  }

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition flex flex-col justify-between space-y-4 shadow-lg">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h4 className="font-semibold text-slate-100 text-base">{playbook.name}</h4>
          <span className={`text-xs px-2.5 py-0.5 rounded-full border font-semibold ${getRiskBadge(playbook.risk_level)}`}>
            {playbook.risk_level}
          </span>
        </div>

        <p className="text-xs text-slate-400 leading-relaxed">{playbook.description}</p>

        {playbook.target_reference ? (
          <div className="mt-2 text-xs bg-slate-950 p-2 rounded border border-slate-800/80 font-mono flex items-center justify-between text-slate-300">
            <span className="text-slate-500">Target ({playbook.target_type}):</span>
            <span className="text-cyan-400 font-medium truncate max-w-[180px]">{playbook.target_reference}</span>
          </div>
        ) : (
          <div className="mt-2 text-xs bg-amber-500/10 border border-amber-500/20 p-2 rounded text-amber-400">
            No target available for this incident
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between">
        <label className="flex items-center space-x-2 text-xs text-slate-400 cursor-pointer">
          <input
            type="checkbox"
            checked={dryRun}
            onChange={(e) => setDryRun(e.target.checked)}
            disabled={disabled || !playbook.target_reference}
            className="rounded border-slate-700 bg-slate-950 text-cyan-500 focus:ring-cyan-500/40"
          />
          <span>Dry-Run Mode</span>
        </label>

        <button
          type="button"
          onClick={() => onExecute(playbook, dryRun)}
          disabled={disabled || !playbook.target_reference}
          className={`px-3.5 py-1.5 text-xs font-semibold rounded-lg transition shadow-md flex items-center space-x-1.5 ${
            dryRun
              ? 'bg-cyan-600 hover:bg-cyan-500 text-white shadow-cyan-600/20'
              : 'bg-red-600 hover:bg-red-500 text-white shadow-red-600/20'
          } disabled:opacity-40 disabled:cursor-not-allowed`}
        >
          <span>{dryRun ? 'Simulate Dry-Run' : 'Execute Action'}</span>
        </button>
      </div>
    </div>
  )
}
