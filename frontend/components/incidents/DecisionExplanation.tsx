'use client'

import React from 'react'
import { Incident } from '@/lib/types/api'
import { Info } from 'lucide-react'
import { cn } from '@/lib/utils'

interface DecisionExplanationProps {
  incident: Incident
}

export const DecisionExplanation: React.FC<DecisionExplanationProps> = ({ incident }) => {
  const scorePercent = Math.min(100, Math.max(0, Math.round((incident.aggregate_score || 0) * 100)))

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-red-300 bg-red-400/10 border-red-400/25'
    if (score >= 60) return 'text-amber-300 bg-amber-400/10 border-amber-400/25'
    if (score >= 30) return 'text-yellow-300 bg-yellow-400/10 border-yellow-400/25'
    return 'text-emerald-300 bg-emerald-400/10 border-emerald-400/25'
  }

  const getBarColor = (score: number) => {
    if (score >= 80) return 'bg-gradient-to-r from-red-500/60 to-red-400'
    if (score >= 60) return 'bg-gradient-to-r from-amber-500/60 to-amber-300'
    if (score >= 30) return 'bg-gradient-to-r from-yellow-500/60 to-yellow-300'
    return 'bg-gradient-to-r from-emerald-500/60 to-emerald-300'
  }

  return (
    <div className="panel p-6">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-line-subtle mb-6">
        <div>
          <h3 className="text-[16px] font-semibold text-ink-100 flex items-center gap-2.5">
            <Info className="w-4.5 h-4.5 w-5 h-5 text-accent" strokeWidth={1.8} />
            XAI threat decision rationale
          </h3>
          <p className="text-ink-500 text-[12px] mt-1">
            Explainable-AI decision synthesis provided by CyberAI core backend intelligence.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <div className={cn('px-3.5 py-1.5 rounded-lg border text-[12px] font-bold flex items-center gap-2 font-mono', getScoreColor(scorePercent))}>
            <span className="font-sans">Aggregate score</span>
            <span className="text-[14px]">{scorePercent}%</span>
          </div>
          {incident.confidence !== undefined && (
            <div className="bg-void/60 border border-line text-accent px-3.5 py-1.5 rounded-lg text-[12px] font-semibold font-mono">
              Confidence {(incident.confidence * 100).toFixed(0)}%
            </div>
          )}
        </div>
      </div>

      {/* Summary Narrative */}
      <div className="mb-6">
        <h4 className="eyebrow mb-2">Executive summary</h4>
        <div className="bg-void/60 border border-line-subtle rounded-lg p-4 text-ink-200 text-[13px] leading-relaxed">
          {incident.comprehensive_summary || incident.summary || 'No summary generated for this incident.'}
        </div>
      </div>

      {/* Correlation Rationale & Primary Vectors */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Correlation Reason */}
        <div className="bg-void/60 border border-line-subtle rounded-lg p-4">
          <h4 className="eyebrow mb-2">Correlation vector</h4>
          <div className="flex items-center gap-2 text-ink-100 text-[13px] font-medium">
            <span className="w-2 h-2 rounded-full bg-accent shrink-0" />
            {incident.correlation_reason || 'Multi-vector behavioral alert clustering'}
          </div>
          <div className="mt-3 text-[11px] text-ink-500">
            Primary threat classification: <span className="text-amber-300 font-semibold">{incident.primary_threat_type}</span>
          </div>
        </div>

        {/* Bounded Score Meter */}
        <div className="bg-void/60 border border-line-subtle rounded-lg p-4">
          <h4 className="eyebrow mb-2">Threat magnitude meter</h4>
          <div className="flex items-center justify-between text-[11px] text-ink-500 mb-1.5 font-mono">
            <span>0.0 benign</span>
            <span className="text-ink-100 font-bold">{incident.aggregate_score.toFixed(3)} / 1.0</span>
            <span>1.0 critical</span>
          </div>
          <div className="w-full h-2.5 bg-white/[0.05] rounded-full overflow-hidden border border-line-subtle">
            <div
              className={cn('h-full transition-all duration-500 rounded-full', getBarColor(scorePercent))}
              style={{ width: `${scorePercent}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  )
}

export default DecisionExplanation
