'use client'

import React, { useState } from 'react'
import { PlaybookSummary } from '@/lib/types/api'
import { FlaskConical, Zap } from 'lucide-react'
import { cn } from '@/lib/utils'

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
        return 'bg-red-400/10 text-red-300 border-red-400/30'
      case 'HIGH':
        return 'bg-orange-400/10 text-orange-300 border-orange-400/30'
      case 'MEDIUM':
        return 'bg-amber-400/10 text-amber-300 border-amber-400/30'
      default:
        return 'bg-blue-400/10 text-blue-300 border-blue-400/30'
    }
  }

  return (
    <div className="panel p-5 hover:border-line-strong transition-all duration-200 flex flex-col justify-between gap-4">
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <h4 className="font-semibold text-ink-100 text-[14px]">{playbook.name}</h4>
          <span className={cn('text-[10px] font-mono px-2 py-0.5 rounded-md border font-bold uppercase tracking-wider', getRiskBadge(playbook.risk_level))}>
            {playbook.risk_level}
          </span>
        </div>

        <p className="text-[12px] text-ink-500 leading-relaxed">{playbook.description}</p>

        {playbook.target_reference ? (
          <div className="mt-2 text-[11px] bg-void/70 p-2.5 rounded-lg border border-line-subtle font-mono flex items-center justify-between gap-2 text-ink-300">
            <span className="text-ink-600">Target ({playbook.target_type}):</span>
            <span className="text-accent font-medium truncate max-w-[180px]">{playbook.target_reference}</span>
          </div>
        ) : (
          <div className="mt-2 text-[11px] bg-amber-400/[0.06] border border-amber-400/20 p-2.5 rounded-lg text-amber-300 font-mono">
            No target available for this incident
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-line-subtle flex items-center justify-between gap-3">
        <label className="flex items-center gap-2 text-[11px] font-mono text-ink-500 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={dryRun}
            onChange={(e) => setDryRun(e.target.checked)}
            disabled={disabled || !playbook.target_reference}
            className="accent-cyan-400 w-3.5 h-3.5"
          />
          <span className="flex items-center gap-1.5">
            <FlaskConical className="w-3 h-3" /> Dry-run mode
          </span>
        </label>

        <button
          type="button"
          onClick={() => onExecute(playbook, dryRun)}
          disabled={disabled || !playbook.target_reference}
          className={cn(
            'px-3.5 py-1.5 text-[11px] font-bold rounded-lg transition-all flex items-center gap-1.5 disabled:opacity-40 disabled:cursor-not-allowed',
            dryRun
              ? 'bg-accent/15 text-accent border border-accent/30 hover:bg-accent/25'
              : 'bg-red-400/90 text-void hover:bg-red-300 shadow-[0_0_14px_rgba(248,113,113,0.2)]'
          )}
        >
          <Zap className="w-3 h-3" />
          {dryRun ? 'Simulate dry-run' : 'Execute action'}
        </button>
      </div>
    </div>
  )
}
