import React from 'react'

interface SeverityBadgeProps {
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
  className?: string
}

const severityConfig = {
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
  }
}

export function SeverityBadge({ severity, className = '' }: SeverityBadgeProps) {
  const config = severityConfig[severity] || severityConfig.LOW
  
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${config.color} ${className}`}>
      {config.label}
    </span>
  )
}
