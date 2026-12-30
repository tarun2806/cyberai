"use client"
import React from 'react'
import { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
  icon?: LucideIcon
  helperText?: string
}

export function Input({ label, error, icon: Icon, helperText, className = '', ...props }: InputProps) {
  return (
    <div className="w-full">
      {label && (
        <label className="eyebrow block mb-2">{label}</label>
      )}
      <div className="relative">
        {Icon && (
          <div className="absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-500">
            <Icon size={17} />
          </div>
        )}
        <input
          className={cn(
            "w-full rounded-lg border bg-white/[0.03] text-ink-100 placeholder-ink-700",
            "px-4 py-2.5 text-sm transition-all duration-200",
            Icon && "pl-10",
            "focus:bg-white/[0.05] focus:outline-none",
            error
              ? "border-red-500/40 focus:border-red-400/60 focus:ring-2 focus:ring-red-500/20"
              : "border-line hover:border-line-strong focus:border-accent/50 focus:ring-2 focus:ring-accent/15",
            className
          )}
          {...props}
        />
      </div>
      {error && (
        <p className="mt-1.5 text-xs text-red-400">{error}</p>
      )}
      {helperText && !error && (
        <p className="mt-1.5 text-xs text-ink-500">{helperText}</p>
      )}
    </div>
  )
}
