"use client"
import React from 'react'
import { Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  icon?: React.ReactNode
  children: React.ReactNode
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  children,
  className = '',
  disabled,
  ...props
}: ButtonProps) {
  const baseStyles =
    "inline-flex items-center justify-center gap-2 rounded-lg font-semibold tracking-tight transition-all duration-200 select-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50 disabled:opacity-45 disabled:cursor-not-allowed active:scale-[0.98]"

  const variants = {
    primary:
      "bg-accent text-void hover:bg-accent-strong shadow-[0_0_20px_rgba(34,211,238,0.18)] hover:shadow-[0_0_28px_rgba(34,211,238,0.3)]",
    secondary:
      "bg-violet text-void hover:brightness-110 shadow-[0_0_20px_rgba(129,140,248,0.18)]",
    ghost:
      "bg-white/[0.04] text-ink-200 border border-line hover:bg-white/[0.08] hover:text-white hover:border-line-strong",
    danger:
      "bg-red-500/15 text-red-300 border border-red-500/30 hover:bg-red-500/25 hover:text-red-200",
    outline:
      "border border-line-strong text-ink-200 hover:bg-white/[0.05] hover:border-accent/40 hover:text-white",
  }

  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2.5 text-sm",
    lg: "px-6 py-3 text-sm",
  }

  return (
    <button
      className={cn(baseStyles, variants[variant], sizes[size], className)}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? (
        <>
          <Loader2 className="animate-spin h-4 w-4" />
          <span>Processing…</span>
        </>
      ) : (
        <>
          {icon && <span className="shrink-0">{icon}</span>}
          {children}
        </>
      )}
    </button>
  )
}
