'use client'

import React from 'react'
import { Incident } from '@/lib/types/api'

interface DecisionExplanationProps {
  incident: Incident
}

export const DecisionExplanation: React.FC<DecisionExplanationProps> = ({ incident }) => {
  const scorePercent = Math.min(100, Math.max(0, Math.round((incident.aggregate_score || 0) * 100)))

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-red-400 bg-red-500/10 border-red-500/20 shadow-red-950/50'
    if (score >= 60) return 'text-amber-400 bg-amber-500/10 border-amber-500/20 shadow-amber-950/50'
    if (score >= 30) return 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20'
    return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20'
  }

  const getBarColor = (score: number) => {
    if (score >= 80) return 'bg-red-500'
    if (score >= 60) return 'bg-amber-500'
    if (score >= 30) return 'bg-yellow-500'
    return 'bg-emerald-500'
  }

  return (
    <div className="bg-slate-800/50 border border-slate-700/60 rounded-xl p-6">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-700/50 mb-6">
        <div>
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <svg className="w-5 h-5 text-cyan-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            XAI Threat Decision Rationale
          </h3>
          <p className="text-slate-400 text-xs mt-1">
            Explainable AI decision synthesis provided by CyberAI core backend intelligence.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className={`px-3.5 py-1.5 rounded-lg border text-sm font-bold flex items-center gap-2 shadow-sm ${getScoreColor(scorePercent)}`}>
            <span>Aggregate Threat Score:</span>
            <span className="font-mono text-base">{scorePercent}%</span>
          </div>
          {incident.confidence !== undefined && (
            <div className="bg-slate-900/80 border border-slate-700/70 text-cyan-400 px-3.5 py-1.5 rounded-lg text-sm font-semibold">
              Confidence: {(incident.confidence * 100).toFixed(0)}%
            </div>
          )}
        </div>
      </div>

      {/* Summary Narrative */}
      <div className="mb-6">
        <h4 className="text-xs uppercase font-semibold tracking-wider text-slate-400 mb-2">Executive Summary</h4>
        <div className="bg-slate-900/80 border border-slate-700/60 rounded-lg p-4 text-slate-200 text-sm leading-relaxed">
          {incident.comprehensive_summary || incident.summary || 'No summary generated for this incident.'}
        </div>
      </div>

      {/* Correlation Rationale & Primary Vectors */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Correlation Reason */}
        <div className="bg-slate-900/60 border border-slate-700/60 rounded-lg p-4">
          <h4 className="text-xs uppercase font-semibold tracking-wider text-slate-400 mb-2">Correlation Vector</h4>
          <div className="flex items-center gap-2 text-slate-200 text-sm font-medium">
            <span className="w-2 h-2 rounded-full bg-cyan-400" />
            {incident.correlation_reason || 'Multi-vector behavioral alert clustering'}
          </div>
          <div className="mt-3 text-xs text-slate-400">
            Primary Threat Classification: <span className="text-amber-300 font-semibold">{incident.primary_threat_type}</span>
          </div>
        </div>

        {/* Bounded Score Meter */}
        <div className="bg-slate-900/60 border border-slate-700/60 rounded-lg p-4">
          <h4 className="text-xs uppercase font-semibold tracking-wider text-slate-400 mb-2">Threat Magnitude Meter</h4>
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span>0.0 (Benign)</span>
            <span className="font-mono text-white font-bold">{incident.aggregate_score.toFixed(3)} / 1.0</span>
            <span>1.0 (Critical)</span>
          </div>
          <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden border border-slate-700">
            <div
              className={`h-full transition-all duration-500 rounded-full ${getBarColor(scorePercent)}`}
              style={{ width: `${scorePercent}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  )
}

export default DecisionExplanation
