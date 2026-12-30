"use client"
import React from 'react'
import { cn } from '@/lib/utils'

interface ToggleProps {
    checked: boolean
    onChange: (checked: boolean) => void
    disabled?: boolean
    label?: string
    className?: string
}

export function Toggle({ checked, onChange, disabled = false, label, className }: ToggleProps) {
    return (
        <button
            type="button"
            role="switch"
            aria-checked={checked}
            aria-label={label}
            disabled={disabled}
            onClick={() => onChange(!checked)}
            className={cn(
                'relative w-11 h-6 rounded-full border transition-colors duration-200 shrink-0 disabled:opacity-40 disabled:cursor-not-allowed',
                checked
                    ? 'bg-accent/80 border-accent/60'
                    : 'bg-white/[0.06] border-line-strong',
                className
            )}
        >
            <span
                className={cn(
                    'absolute top-[3px] w-4 h-4 rounded-full bg-white shadow transition-all duration-200',
                    checked ? 'left-[22px]' : 'left-[3px]'
                )}
            />
        </button>
    )
}
