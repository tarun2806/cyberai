import React from 'react'

interface SeverityBadgeProps {
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'INSUFFICIENT_EVIDENCE' | 'PARTIAL_ANALYSIS' | 'INVALID_INPUT' | string
  className?: string
}

const severityConfig: Record<string, { color: string; label: string }> = {
  LOW: {
    color: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20',
    label: 'Low'
  },
  MEDIUM: {
    color: 'bg-amber-500/10 text-amber-500 border-amber-500/20',
    label: 'Medium'
  },
  HIGH: {
    color: 'bg-orange-500/10 text-orange-500 border-orange-500/20',
    label: 'High'
  },
  CRITICAL: {
    color: 'bg-red-500/10 text-red-500 border-red-500/20',
    label: 'Critical'
  },
  INSUFFICIENT_EVIDENCE: {
    color: 'bg-slate-500/10 text-slate-400 border-slate-500/30',
    label: 'Insufficient Evidence'
  },
  PARTIAL_ANALYSIS: {
    color: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    label: 'Partial Analysis'
  },
  INVALID_INPUT: {
    color: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
    label: 'Invalid Telemetry'
  }
}

export function SeverityBadge({ severity, className = '' }: SeverityBadgeProps) {
  // Never silently render unknown/unavailable severities as green LOW
  const config = severityConfig[severity] || severityConfig.INSUFFICIENT_EVIDENCE
  
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${config.color} ${className}`}>
      {config.label}
    </span>
  )
}
