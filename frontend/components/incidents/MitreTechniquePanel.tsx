'use client'

import React from 'react'
import { AttackTechniquesData } from '@/lib/types/api'
import { Target } from 'lucide-react'

interface MitreTechniquePanelProps {
  attackTechniques?: AttackTechniquesData | null
}

export function MitreTechniquePanel({ attackTechniques }: MitreTechniquePanelProps) {
  const tactics = attackTechniques?.tactics || []
  const techniques = attackTechniques?.techniques || []

  if (!techniques || techniques.length === 0) {
    return (
      <div className="panel p-5">
        <h3 className="eyebrow mb-2">
          MITRE ATT&CK® intelligence
        </h3>
        <p className="text-[11px] text-ink-600 italic">
          No ATT&CK technique established for current incident telemetry.
        </p>
      </div>
    )
  }

  return (
    <div className="panel p-5 space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="text-[13px] font-semibold text-ink-200 uppercase tracking-wider flex items-center gap-2">
            <Target className="w-4 h-4 text-red-300" />
            MITRE ATT&CK® intelligence
          </h3>
          <p className="text-[11px] text-ink-500 mt-0.5">
            Mapped adversary tactics &amp; techniques (v14)
          </p>
        </div>
        <span className="text-[10px] font-mono px-2.5 py-1 rounded-full bg-accent/[0.08] text-accent border border-accent/25">
          {techniques.length} {techniques.length === 1 ? 'technique' : 'techniques'}
        </span>
      </div>

      {/* Tactics Badges */}
      {tactics.length > 0 && (
        <div className="flex flex-wrap gap-1.5 items-center">
          <span className="text-[10px] text-ink-600 font-mono uppercase tracking-wider mr-1">Tactics</span>
          {tactics.map((tactic) => (
            <span
              key={tactic}
              className="text-[11px] px-2 py-0.5 rounded-md bg-violet/[0.08] text-violet border border-violet/25 font-mono"
            >
              {tactic}
            </span>
          ))}
        </div>
      )}

      {/* Techniques Table / List */}
      <div className="space-y-2.5 pt-1">
        {techniques.map((tech) => {
          const displayId = tech.subtechnique_id || tech.technique_id
          const displayName = tech.subtechnique_name
            ? `${tech.technique_name} — ${tech.subtechnique_name}`
            : tech.technique_name

          return (
            <div
              key={`${tech.technique_id}:${tech.subtechnique_id}:${tech.source_vector}`}
              className="p-3.5 rounded-lg bg-void/60 border border-line-subtle flex flex-col md:flex-row md:items-center justify-between gap-3"
            >
              <div className="space-y-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-red-400/10 text-red-300 border border-red-400/25">
                    {displayId}
                  </span>
                  <span className="text-[13px] font-semibold text-ink-100">
                    {displayName}
                  </span>
                </div>
                <p className="text-[11px] text-ink-500 leading-relaxed">
                  {tech.reason}
                </p>
              </div>

              <div className="flex items-center gap-3 self-end md:self-auto shrink-0">
                <span className="text-[10px] px-2 py-1 rounded bg-void text-ink-500 border border-line font-mono uppercase tracking-wider">
                  {tech.source_vector}
                </span>
                <div className="text-right">
                  <div className="text-[9px] text-ink-600 font-mono uppercase tracking-wider">Confidence</div>
                  <div className="text-[11px] font-mono text-accent font-semibold">
                    {Math.round(tech.confidence * 100)}%
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default MitreTechniquePanel
