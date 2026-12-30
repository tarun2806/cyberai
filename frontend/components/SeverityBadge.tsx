import React from 'react'
import { cn } from '@/lib/utils'

interface SeverityBadgeProps {
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'INSUFFICIENT_EVIDENCE' | 'PARTIAL_ANALYSIS' | 'INVALID_INPUT' | string
  className?: string
}

const severityConfig: Record<string, { dot: string; text: string; border: string; label: string }> = {
  LOW: {
    dot: 'bg-emerald-400',
    text: 'text-emerald-300',
    border: 'border-emerald-400/20 bg-emerald-400/[0.07]',
    label: 'Low'
  },
  MEDIUM: {
    dot: 'bg-amber-400',
    text: 'text-amber-300',
    border: 'border-amber-400/20 bg-amber-400/[0.07]',
    label: 'Medium'
  },
  HIGH: {
    dot: 'bg-orange-400',
    text: 'text-orange-300',
    border: 'border-orange-400/20 bg-orange-400/[0.07]',
    label: 'High'
  },
  CRITICAL: {
    dot: 'bg-red-400',
    text: 'text-red-300',
    border: 'border-red-400/25 bg-red-400/[0.08]',
    label: 'Critical'
  },
  INSUFFICIENT_EVIDENCE: {
    dot: 'bg-ink-500',
    text: 'text-ink-400',
    border: 'border-ink-500/30 bg-ink-500/[0.08]',
    label: 'Insufficient Evidence'
  },
  PARTIAL_ANALYSIS: {
    dot: 'bg-amber-400',
    text: 'text-amber-300',
    border: 'border-amber-400/25 bg-amber-400/[0.08]',
    label: 'Partial Analysis'
  },
  INVALID_INPUT: {
    dot: 'bg-rose-400',
    text: 'text-rose-300',
    border: 'border-rose-400/25 bg-rose-400/[0.08]',
    label: 'Invalid Telemetry'
  }
}

export function SeverityBadge({ severity, className = '' }: SeverityBadgeProps) {
  // Never silently render unknown/unavailable severities as green LOW
  const config = severityConfig[severity] || severityConfig.INSUFFICIENT_EVIDENCE

  return (
    <span className={cn(
      'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-semibold uppercase tracking-wide border font-mono',
      config.border,
      config.text,
      className
    )}>
      <span className={cn('w-1.5 h-1.5 rounded-full', config.dot)} />
      {config.label}
    </span>
  )
}
