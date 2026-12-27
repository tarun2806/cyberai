'use client'

import React from 'react'
import { AttackChain, AttackChainStage } from '@/lib/types/api'

interface AttackChainTimelineProps {
  attackChain?: AttackChain | null
}

const STAGE_COLORS: Record<string, string> = {
  INITIAL_ACCESS: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  EXECUTION: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
  PERSISTENCE: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
  COMMAND_AND_CONTROL: 'bg-rose-500/20 text-rose-400 border-rose-500/30',
  LATERAL_MOVEMENT: 'bg-indigo-500/20 text-indigo-400 border-indigo-500/30',
  IMPACT: 'bg-red-500/20 text-red-400 border-red-500/30',
  UNKNOWN: 'bg-slate-500/20 text-slate-400 border-slate-500/30'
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
      <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6 text-center">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-slate-800 text-slate-500 mb-3">
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
        </div>
        <h3 className="text-slate-300 font-medium">No attack chain established</h3>
        <p className="text-slate-500 text-sm mt-1">Single vector or isolated events insufficient to form multi-stage kill-chain.</p>
      </div>
    )
  }

  const stages: AttackChainStage[] = attackChain.stages

  return (
    <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
      {/* Header Info */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-700/50 mb-6">
        <div>
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-semibold text-white">ATT&CK Kill-Chain Flow</h3>
            <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wider border ${
              attackChain.status === 'SECURE_CHAIN' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
              attackChain.status === 'ADVANCED_KILL_CHAIN' ? 'bg-red-500/10 text-red-400 border-red-500/20' :
              'bg-amber-500/10 text-amber-400 border-amber-500/20'
            }`}>
              {attackChain.status.replace(/_/g, ' ')}
            </span>
          </div>
          {attackChain.narrative && (
            <p className="text-slate-300 text-sm mt-2 leading-relaxed">{attackChain.narrative}</p>
          )}
        </div>

        <div className="flex items-center gap-6 bg-slate-900/60 rounded-lg px-4 py-2.5 border border-slate-800">
          <div>
            <div className="text-xs text-slate-400 uppercase font-medium tracking-wider">Confidence</div>
            <div className="text-cyan-400 font-bold text-base">{(attackChain.confidence * 100).toFixed(0)}%</div>
          </div>
          <div className="w-px h-8 bg-slate-800" />
          <div>
            <div className="text-xs text-slate-400 uppercase font-medium tracking-wider">Correlated Events</div>
            <div className="text-white font-bold text-base">{attackChain.total_events || stages.length}</div>
          </div>
        </div>
      </div>

      {/* Vertical SOC Timeline */}
      <div className="relative pl-6 space-y-6 before:absolute before:left-[15px] before:top-3 before:bottom-3 before:w-0.5 before:bg-slate-700/80">
        {stages.map((stageItem, index) => {
          const stageKey = (stageItem.stage || 'UNKNOWN').toUpperCase()
          const colorClass = STAGE_COLORS[stageKey] || STAGE_COLORS.UNKNOWN
          const label = STAGE_LABELS[stageKey] || stageItem.stage

          return (
            <div key={index} className="relative flex items-start group">
              {/* Timeline Indicator Dot */}
              <div className="absolute -left-[30px] top-1.5 w-[21px] h-[21px] rounded-full bg-slate-900 border-2 border-cyan-400 flex items-center justify-center shadow-md shadow-cyan-950">
                <div className="w-2 h-2 rounded-full bg-cyan-400" />
              </div>

              {/* Stage Card */}
              <div className="flex-1 bg-slate-900/70 border border-slate-700/60 rounded-lg p-4 transition-all duration-200 hover:border-slate-600">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2">
                    <span className={`px-2.5 py-1 rounded text-xs font-semibold border ${colorClass}`}>
                      {label}
                    </span>
                    {stageItem.severity && (
                      <span className="text-xs font-mono text-slate-400 bg-slate-800 px-2 py-0.5 rounded border border-slate-700">
                        {stageItem.severity}
                      </span>
                    )}
                  </div>
                  {stageItem.timestamp && (
                    <span className="text-xs text-slate-400 font-mono">
                      {new Date(stageItem.timestamp).toLocaleString()}
                    </span>
                  )}
                </div>

                <p className="text-slate-200 text-sm font-medium leading-relaxed">
                  {stageItem.reason || 'Event aligned with stage tactics'}
                </p>

                {stageItem.threat_score !== undefined && (
                  <div className="mt-2 text-xs text-slate-400 flex items-center gap-2">
                    <span>Threat Score:</span>
                    <span className="text-amber-400 font-mono font-medium">{stageItem.threat_score}</span>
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
