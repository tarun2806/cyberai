'use client'

import React from 'react'
import { AttackTechniquesData } from '@/lib/types/api'

interface MitreTechniquePanelProps {
  attackTechniques?: AttackTechniquesData | null
}

export function MitreTechniquePanel({ attackTechniques }: MitreTechniquePanelProps) {
  const tactics = attackTechniques?.tactics || []
  const techniques = attackTechniques?.techniques || []

  if (!techniques || techniques.length === 0) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 backdrop-blur-md">
        <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-2">
          MITRE ATT&CK® Intelligence
        </h3>
        <p className="text-xs text-slate-500 italic">
          No ATT&CK technique established for current incident telemetry.
        </p>
      </div>
    )
  }

  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 backdrop-blur-md space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
            MITRE ATT&CK® Intelligence
          </h3>
          <p className="text-xs text-slate-400">
            Mapped Adversary Tactics & Techniques (v14)
          </p>
        </div>
        <span className="text-xs px-2.5 py-1 rounded-full bg-cyan-950/80 text-cyan-400 border border-cyan-800/50 font-mono font-medium">
          {techniques.length} {techniques.length === 1 ? 'Technique' : 'Techniques'}
        </span>
      </div>

      {/* Tactics Badges */}
      {tactics.length > 0 && (
        <div className="flex flex-wrap gap-1.5 items-center">
          <span className="text-xs text-slate-500 font-medium mr-1">Tactics:</span>
          {tactics.map((tactic) => (
            <span
              key={tactic}
              className="text-xs px-2 py-0.5 rounded bg-indigo-950/70 text-indigo-300 border border-indigo-800/40 font-medium"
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
              className="p-3.5 rounded-lg bg-slate-950/70 border border-slate-800/80 flex flex-col md:flex-row md:items-center justify-between gap-3"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-red-950/80 text-red-400 border border-red-800/50">
                    {displayId}
                  </span>
                  <span className="text-sm font-semibold text-slate-100">
                    {displayName}
                  </span>
                </div>
                <p className="text-xs text-slate-400">
                  {tech.reason}
                </p>
              </div>

              <div className="flex items-center gap-3 self-end md:self-auto shrink-0">
                <span className="text-xs px-2 py-1 rounded bg-slate-900 text-slate-400 border border-slate-800 font-mono">
                  {tech.source_vector}
                </span>
                <div className="text-right">
                  <div className="text-[10px] text-slate-500 font-medium">Confidence</div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold">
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
