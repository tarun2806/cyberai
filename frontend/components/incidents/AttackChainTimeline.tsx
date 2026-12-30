'use client'

import React from 'react'
import { AttackChain, AttackChainStage } from '@/lib/types/api'
import { Zap } from 'lucide-react'
import { cn } from '@/lib/utils'

interface AttackChainTimelineProps {
  attackChain?: AttackChain | null
}

const STAGE_COLORS: Record<string, string> = {
  INITIAL_ACCESS: 'bg-blue-400/10 text-blue-300 border-blue-400/30',
  EXECUTION: 'bg-amber-400/10 text-amber-300 border-amber-400/30',
  PERSISTENCE: 'bg-violet/10 text-violet border-violet/30',
  COMMAND_AND_CONTROL: 'bg-rose-400/10 text-rose-300 border-rose-400/30',
  LATERAL_MOVEMENT: 'bg-indigo-400/10 text-indigo-300 border-indigo-400/30',
  IMPACT: 'bg-red-400/10 text-red-300 border-red-400/30',
  UNKNOWN: 'bg-white/[0.05] text-ink-400 border-line'
}

const STAGE_LABELS: Record<string, string> = {
  INITIAL_ACCESS: 'Initial Access',
  EXECUTION: 'Execution',
  PERSISTENCE: 'Persistence',
  COMMAND_AND_CONTROL: 'Command & Control',
  LATERAL_MOVEMENT: 'Lateral Movement',
  IMPACT: 'Impact',
  UNKNOWN: 'Unclassified Anomaly'
}

export const AttackChainTimeline: React.FC<AttackChainTimelineProps> = ({ attackChain }) => {
  if (!attackChain || attackChain.status === 'NO_CHAIN' || !attackChain.stages || attackChain.stages.length === 0) {
    return (
      <div className="panel p-6 text-center">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-white/[0.04] border border-line text-ink-600 mb-3">
          <Zap className="w-5 h-5" strokeWidth={1.8} />
        </div>
        <h3 className="text-ink-300 font-medium text-[14px]">No attack chain established</h3>
        <p className="text-ink-600 text-[12px] mt-1.5 max-w-sm mx-auto">
          Single vector or isolated events insufficient to form multi-stage kill-chain.
        </p>
      </div>
    )
  }

  const stages: AttackChainStage[] = attackChain.stages

  return (
    <div className="panel p-6">
      {/* Header Info */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-line-subtle mb-6">
        <div>
          <div className="flex items-center gap-3 flex-wrap">
            <h3 className="text-[16px] font-semibold text-ink-100">ATT&CK kill-chain flow</h3>
            <span className={cn(
              'px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider border',
              attackChain.status === 'SECURE_CHAIN' ? 'bg-emerald-400/10 text-emerald-300 border-emerald-400/25' :
              attackChain.status === 'ADVANCED_KILL_CHAIN' ? 'bg-red-400/10 text-red-300 border-red-400/25' :
              'bg-amber-400/10 text-amber-300 border-amber-400/25'
            )}>
              {attackChain.status.replace(/_/g, ' ')}
            </span>
          </div>
          {attackChain.narrative && (
            <p className="text-ink-400 text-[13px] mt-2 leading-relaxed max-w-2xl">{attackChain.narrative}</p>
          )}
        </div>

        <div className="flex items-center gap-5 rounded-lg px-4 py-2.5 border border-line bg-void/50">
          <div>
            <div className="eyebrow">Confidence</div>
            <div className="text-accent font-bold text-[15px] font-mono">{(attackChain.confidence * 100).toFixed(0)}%</div>
          </div>
          <div className="w-px h-8 bg-line" />
          <div>
            <div className="eyebrow">Correlated events</div>
            <div className="text-ink-100 font-bold text-[15px] font-mono">{attackChain.total_events || stages.length}</div>
          </div>
        </div>
      </div>

      {/* Vertical SOC Timeline */}
      <div className="relative pl-7 space-y-5 before:absolute before:left-[9px] before:top-3 before:bottom-3 before:w-px before:bg-gradient-to-b before:from-accent/40 before:via-line before:to-line">
        {stages.map((stageItem, index) => {
          const stageKey = (stageItem.stage || 'UNKNOWN').toUpperCase()
          const colorClass = STAGE_COLORS[stageKey] || STAGE_COLORS.UNKNOWN
          const label = STAGE_LABELS[stageKey] || stageItem.stage

          return (
            <div key={index} className="relative flex items-start group">
              {/* Timeline dot */}
              <div className="absolute -left-[31px] top-2 w-[21px] h-[21px] rounded-full bg-panel border-2 border-accent flex items-center justify-center shadow-[0_0_10px_rgba(34,211,238,0.25)]">
                <div className="w-2 h-2 rounded-full bg-accent" />
              </div>

              {/* Stage card */}
              <div className="flex-1 bg-void/50 border border-line-subtle rounded-lg p-4 transition-all duration-200 hover:border-line-strong hover:bg-void/70">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2">
                    <span className={cn('px-2.5 py-1 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider border', colorClass)}>
                      {label}
                    </span>
                    {stageItem.severity && (
                      <span className="text-[10px] font-mono text-ink-500 bg-white/[0.04] px-2 py-0.5 rounded border border-line">
                        {stageItem.severity}
                      </span>
                    )}
                  </div>
                  {stageItem.timestamp && (
                    <span className="text-[11px] text-ink-500 font-mono">
                      {new Date(stageItem.timestamp).toLocaleString()}
                    </span>
                  )}
                </div>

                <p className="text-ink-100 text-[13px] font-medium leading-relaxed">
                  {stageItem.reason || 'Event aligned with stage tactics'}
                </p>

                {stageItem.threat_score !== undefined && (
                  <div className="mt-2 text-[11px] text-ink-500 flex items-center gap-2">
                    <span>Threat score:</span>
                    <span className="text-amber-300 font-mono font-medium">{stageItem.threat_score}</span>
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default AttackChainTimeline
